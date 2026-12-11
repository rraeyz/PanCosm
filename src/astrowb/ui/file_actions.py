"""Files and projects of the main window (open, close, save) and its plugins: a mixin of MainWindow moved out of
main_window.py (plans/architecture.md ARC-4.4); texts keep the main window's translation context."""

from pathlib import Path

from PySide6.QtCore import QCoreApplication, Qt
from PySide6.QtWidgets import QFileDialog, QMessageBox, QTableWidgetItem

from ..engine.project import EXTENSION, Project
from ..io import fits as fitsio
from .files import FITS_FILTER, images_filter, tables_filter
from .messages import translate as message_text

translate = QCoreApplication.translate  # pyside6-lupdate reads translate("MainWindow", "…") calls


class FileActions:
    """Methods of MainWindow (self is the main window)."""

    def new_project_dialog(self):
        path, _ = QFileDialog.getSaveFileName(self, translate("MainWindow", "New project"), "", f"*{EXTENSION}")
        if path:
            self.open_project(Path(path).with_suffix(EXTENSION))

    def open_project_dialog(self):
        path, _ = QFileDialog.getOpenFileName(self, translate("MainWindow", "Open project"), "", f"*{EXTENSION}")
        if path:
            self.open_project(Path(path))

    def open_project(self, path: Path):
        try:
            project = Project(path)  # first the new one: a file that is not a project must not close the open one
        except Exception as e:  # not a project file, damaged, no permission
            QMessageBox.warning(
                self, translate("MainWindow", "Cannot open project"), f"{path}\n\n{message_text(str(e))}"
            )
            return False
        if self.engine.project:
            self.engine.project.close()
        self.engine.project = project
        if project.meta("profile") is None:  # the site, camera and observer it was made with go with it (ARC-16)
            import json

            from ..core import profiles

            project.set_meta("profile", json.dumps({p: profiles.section(self.settings, p) for p in profiles.DEFAULTS}))
        self.project_page.name_label.setText(f"<b>{path}</b>")
        recent = [str(path)] + [p for p in self.settings.get("recent_projects", []) if p != str(path)]
        self.settings.set("recent_projects", recent[:10])
        self._refresh_files()
        self._update_title()
        return True

    def _refresh_files(self):
        self.files_list.clear()
        self._update_methods(self.engine.project.runs(full=False) if self.engine.project else None)
        if not self.engine.project:
            return
        runs = self.engine.project.runs(full=False)  # results stay in the file until a run is selected
        self.project_page.set_runs(runs)
        for f in self.engine.project.files():
            self.files_list.addItem(f"{Path(f['path']).name}  [{f['kind']}]")
            self.files_list.item(self.files_list.count() - 1).setData(Qt.UserRole, f["path"])

    def _update_methods(self, runs):
        """Methods text… (menu and the Project page's button) works only for a project with done runs."""
        from .methods_dialog import usable

        why = (
            translate("MainWindow", "Open a project first: the methods text is written from its runs")
            if runs is None
            else translate("MainWindow", "No step has finished in this project yet")
        )
        ok = runs is not None and usable(runs)
        tip = translate("MainWindow", "Writes the methods paragraph of the project's done runs, to copy into a paper")
        for w in (self.methods_action, self.project_page.methods_open):
            w.setEnabled(ok)
            w.setToolTip(tip if ok else why)

    def show_methods(self):
        from .methods_dialog import MethodsDialog

        if self.engine.project:
            self.methods_dialog = MethodsDialog(self.engine.project.runs(), self, self.settings)
            self.methods_dialog.show()

    def open_fits_dialog(self):
        paths, _ = QFileDialog.getOpenFileNames(
            self, translate("MainWindow", "Open FITS"), "", images_filter() + tables_filter()
        )
        return self.open_many(paths)

    def open_many(self, paths):
        """Open several files at once (as MaxIm DL opens a window for each): all go into the list of open images,
        the first is shown; the others are read only when chosen."""
        if not paths:
            return False
        self.image_page.add_open(paths)
        return self.open_fits(Path(paths[0]), ask=True)

    def close_image(self, everything=False):
        """Take the shown image (or all) out of the list of open images; the files are not touched."""
        page = self.image_page
        if everything:
            for p in page.open_paths():
                page.remove_open(p)
            following = None
        else:
            following = page.remove_open(self.current_path) if self.current_path else None
        if following:
            return self.open_fits(Path(following))
        self.current_path, self.wcs = None, None
        self.viewer.clear()
        page.set_header(None)
        self.header_table.setRowCount(0)
        for act in (self.save_action, self.picture_action, self.solve_action, self.process_menu):
            act.setEnabled(False)
        if hasattr(self, "split_action"):
            self.split_action.setEnabled(False)
        self._update_title()
        return True

    def open_fits(self, path: Path, extension=None, ask=False):
        """Open an image. ask (the user opens a file): a file with several image extensions asks which one, and the
        chosen one is opened as a file of its own, so every tool works on what is shown. Results the application
        writes (stacks with a coverage map, drizzle with a weight map) open on their first image without asking."""
        try:
            from ..io.bayer import fits_copy

            path = fits_copy(path)  # a camera raw file or a picture (phone, JPEG, TIFF): its FITS copy
            choices = fitsio.image_hdus(path)
            if extension is None and ask and len(choices) > 1:
                from PySide6.QtWidgets import QInputDialog

                labels = [c[1] for c in choices]
                label, ok = QInputDialog.getItem(
                    self,
                    translate("MainWindow", "Image extension"),
                    translate("MainWindow", "This file holds several images:"),
                    labels,
                    0,
                    False,
                )
                if not ok:
                    return False
                extension = choices[labels.index(label)][0]
            if extension is not None and choices and extension != choices[0][0]:
                path = fitsio.extract_extension(path, extension)
            data, header, _ = fitsio.read_image(path)
        except Exception as e:  # unreadable or non-image file: what it holds, in words; the current image stays
            from ..io.unreadable import reason
            from .image_tables import open_table

            if open_table(self, path):  # a table (FITS, ECSV, VOTable, CSV): the Table tab
                return True
            QMessageBox.warning(
                self, translate("MainWindow", "Cannot open file"), f"{path}\n\n{message_text(reason(path, e))}"
            )
            return False
        self.current_path = path
        try:
            from astropy.wcs import WCS

            wcs = WCS(header)
            self.wcs = wcs if wcs.has_celestial else None
        except Exception:
            self.wcs = None
        self.viewer.set_image(data, wcs=self.wcs)
        self.image_page.set_header(header, self.wcs)
        self._show_header(header)
        self.save_action.setEnabled(True)
        self.picture_action.setEnabled(True)
        if getattr(self, "_levels", None) is not None and self._levels.isVisible():
            self._levels.refresh()
        self.solve_action.setEnabled(True)
        self.process_menu.setEnabled(True)
        if hasattr(self, "split_action"):  # a colour camera's raw image (its Bayer pattern in the header)
            from ..io.bayer import pattern_of

            self.split_action.setEnabled(bool(pattern_of(header)))
        self.image_page.add_open([path], current=path)
        if self.engine.project:
            self.engine.project.add_file(path, "image")
            self._refresh_files()
        self._update_title()
        self.show_workspace("image")
        return True

    def _show_header(self, header):
        cards = list(header.cards)
        table = self.header_table
        table.setRowCount(len(cards))
        for row, card in enumerate(cards):
            for col, val in enumerate((card.keyword, str(card.value), card.comment)):
                item = QTableWidgetItem(val)
                item.setToolTip(val if col else "")  # the whole value or comment, however narrow the column
                table.setItem(row, col, item)
        table.resizeColumnsToContents()  # values readable at once; every column can still be dragged wider
        for col, most in ((0, 120), (1, 260)):
            table.setColumnWidth(col, min(table.columnWidth(col), most))

    def save_as_dialog(self):
        path, _ = QFileDialog.getSaveFileName(self, translate("MainWindow", "Save FITS as"), "", FITS_FILTER)
        if path:
            self.save_as(Path(path))

    def save_as(self, destination: Path):
        """Save a copy of the current file through the task queue. Returns the Task."""
        return self.run_step(
            "fits.save_as", {"source": str(self.current_path), "destination": str(destination)}, {"overwrite": True}
        )

    def _fill_plugins_menu(self):
        from ..engine import plugins, steps

        menu = self.plugins_menu
        menu.clear()
        ids = plugins.load_plugins()
        for sid in ids:
            doc = (steps.REGISTRY[sid].func.__doc__ or "").strip().splitlines()
            act = self._action(
                menu, doc[0].rstrip(".") if doc else sid, lambda _=False, i=sid: self.run_plugin(steps.REGISTRY[i])
            )
            act.setToolTip(sid)
        if not ids:
            menu.addAction(translate("MainWindow", "No plugins installed")).setEnabled(False)
        for name, err in plugins.ERRORS.items():
            act = menu.addAction(translate("MainWindow", "Failed to load: {f}").format(f=name))
            act.setToolTip(err)
            act.triggered.connect(
                lambda _=False, e=err: QMessageBox.warning(self, translate("MainWindow", "Plugin error"), e)
            )
        for name, path in list(plugins.WAITING.items()):
            act = menu.addAction(translate("MainWindow", "Allow {f}…").format(f=name))
            act.setToolTip(str(path))
            act.triggered.connect(lambda _=False, p=path: self.allow_plugin(p))
        menu.addSeparator()
        self._action(menu, translate("MainWindow", "Install the example plugins"), self.install_example_plugins)
        self._action(menu, translate("MainWindow", "Open plugins folder"), self.open_plugins_folder)
        self._action(menu, translate("MainWindow", "What are plugins?"), lambda: self.show_workspace("guide"))

    def allow_plugin(self, path, ask=True):
        """A new or changed plugin runs only once allowed (ARC-22): it runs with the user's rights."""
        from ..engine import plugins

        text = translate(
            "MainWindow",
            "{path}\n\nThis plugin is new or has changed. A plugin runs with your rights, like any program: allow it "
            "only if you wrote it or know where it comes from.",
        ).format(path=path)
        buttons = QMessageBox.Yes | QMessageBox.No
        title = translate("MainWindow", "Allow a plugin")
        if ask and QMessageBox.warning(self, title, text, buttons, QMessageBox.No) != QMessageBox.Yes:
            return False
        plugins.allow(path)
        plugins.load_plugins()
        return True

    def install_example_plugins(self):
        """Copy the three example plugins into the plugins folder; they appear in this menu at once."""
        from ..engine import plugins

        copied = plugins.install_examples()
        plugins.load_plugins()
        text = (
            translate("MainWindow", "Installed: {names}. They are now in the Plugins menu.").format(
                names=", ".join(copied)
            )
            if copied
            else translate("MainWindow", "The example plugins are already installed.")
        )
        self.statusBar().showMessage(text, 10000)
        return copied

    def open_plugins_folder(self):
        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QDesktopServices

        from ..engine.plugins import plugin_dir

        plugin_dir().mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(plugin_dir())))

    def run_plugin(self, step, values=None):
        """Ask for the step's inputs and parameters (or use values) and run it as a task."""
        import json

        from .plugin_dialog import PluginDialog

        if values is None:
            dlg = PluginDialog(step, self)
            if not dlg.exec():
                return None
            values = dlg.values()
        inputs, params = values

        def done(out):
            text = json.dumps(out, indent=1, default=str)
            self.plugin_result = out
            QMessageBox.information(self, step.id, text[:4000] + ("…" if len(text) > 4000 else ""))

        from ..engine.steps import MissingInput

        try:
            return self.run_step(step.id, inputs, params, on_done=done)
        except (MissingInput, ValueError) as e:  # an input left empty in the dialog: said, never a crash
            QMessageBox.warning(self, step.id, message_text(str(e)))
            return None
