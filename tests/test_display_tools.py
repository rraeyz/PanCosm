"""Display levels, colour maps, picture export, header editing and blinking."""

import numpy as np
import pytest
from astropy.io import fits

from astrowb import display
from astrowb.io import fits as fitsio
from astrowb.settings import Settings


def test_levels_colours_and_inversion():
    a = np.linspace(0, 100, 101, dtype=np.float32).reshape(1, 101)
    pic = display.render(a, limits=(20, 80))
    assert pic[0, 10] == 0 and pic[0, 90] == 255 and pic[0, 50] == pytest.approx(128, abs=2)
    assert display.render(a, limits=(20, 80), invert=True)[0, 10] == 255
    rgb = display.render(a, limits=(20, 80), cmap="heat")
    assert rgb.shape == (1, 101, 3) and tuple(rgb[0, 0]) == (0, 0, 0)
    for name in display.COLOUR_MAPS:
        t = display.colour_table(name, invert=True)
        assert t is None or t.shape == (256, 3)
    b = np.arange(6.0).reshape(2, 3)
    pic = display.render(b, interval="minmax")  # the last FITS row is the top row on screen
    assert pic[0, 2] == 255 and pic[1, 0] == 0


def test_save_picture(tmp_path):
    from PIL import Image

    a = np.random.default_rng(0).random((20, 30)).astype(np.float32)
    for name in ("p.png", "p.jpg"):
        display.save_picture(tmp_path / name, a, cmap="viridis")
        assert Image.open(tmp_path / name).size == (30, 20)
    import tifffile

    display.save_picture(tmp_path / "d.tif", a)
    assert np.array_equal(tifffile.imread(tmp_path / "d.tif"), np.flipud(a))  # the data, image orientation


def test_header_changes_are_written_to_a_copy(fits_file, tmp_path):
    assert fitsio.parse_value("T") is True and fitsio.parse_value("12") == 12 and fitsio.parse_value("1.5") == 1.5
    assert fitsio.parse_value("M 42") == "M 42"
    out = fitsio.save_as(fits_file, tmp_path / "c.fits", set_cards={"filter": ["V", "Johnson V"]}, delete=["OBJECT"])
    h = fits.getheader(out)
    assert h["FILTER"] == "V" and h.comments["FILTER"] == "Johnson V" and "OBJECT" not in h
    assert fits.getheader(fits_file)["OBJECT"] == "TEST"  # the original is never changed
    assert np.array_equal(fits.getdata(out), fits.getdata(fits_file))
    with pytest.raises(ValueError, match="ASCII"):
        fitsio.save_as(fits_file, tmp_path / "e.fits", set_cards={"SITE": ["Güneş", ""]})
    with pytest.raises(ValueError, match="NAXIS1"):
        fitsio.save_as(fits_file, tmp_path / "d.fits", set_cards={"NAXIS1": [3, ""]})


def test_header_tab_and_menus(qtbot, tmp_path, fits_file):
    from astrowb.ui.main_window import MainWindow

    win = MainWindow(Settings(tmp_path / "s"))
    qtbot.addWidget(win)
    try:
        win.open_fits(fits_file)
        page = win.image_page
        assert page.set_keyword("observer", "A. Gozlemci", "who") and not page.set_keyword("BITPIX", 8)
        assert not page.set_keyword("SITE", "Antalya Güneş")  # FITS headers are ASCII
        page.delete_keyword("OBJECT")
        assert page.header_save.isEnabled()
        keys = [page.header_table.item(i, 0).text() for i in range(page.header_table.rowCount())]
        assert "OBSERVER" in keys and "OBJECT" not in keys
        task = win.save_header_changes(dict(page.header_set), list(page.header_delete), tmp_path / "h.fits")
        task.result(60)
        qtbot.waitUntil(lambda: win.current_path == tmp_path / "h.fits", timeout=10000)
        assert fits.getheader(tmp_path / "h.fits")["OBSERVER"] == "A. Gozlemci"
        assert not page.header_save.isEnabled()  # the new file is open, nothing pending
        dlg = win.levels_dialog()
        dlg.black.setValue(990.0)
        dlg.white.setValue(1100.0)
        dlg.cmap.setCurrentIndex(dlg.cmap.findData("heat"))
        assert win.viewer.limits == (990.0, 1100.0) and win.viewer.cmap == "heat"
        white = next(e for e in dlg.plot.items if e["spec"].kind == "vline" and e["spec"].x[0] == 1100.0)
        assert (
            white["lines"][0].value() == 1100.0
            and dlg.plot.failed is None
            and dlg.plot.figure.panels[0].y.scale == "log"
        )  # the line followed
        dlg.automatic()
        assert win.viewer.limits is None
        assert win.save_picture_dialog(tmp_path / "shown.png").exists()
    finally:
        win.engine.shutdown()


def test_blink_aligns_the_frames(qtbot, tmp_path):
    from astrowb.ui.blink_dialog import BlinkDialog

    yy, xx = np.mgrid[:100, :120]
    paths = []
    for i, (dx, dy) in enumerate(((0, 0), (5, -3), (-4, 6))):
        img = 100 + sum(
            3000 * np.exp(-((xx - x - dx) ** 2 + (yy - y - dy) ** 2) / 4.0)
            for x, y in ((30, 40), (80, 25), (60, 70), (95, 85))
        )
        h = fits.Header({"DATE-OBS": f"2026-11-15T20:0{i}:00"})
        fits.PrimaryHDU(img.astype(np.float32), h).writeto(tmp_path / f"b{i}.fits")
        paths.append(tmp_path / f"b{i}.fits")
    dlg = BlinkDialog()
    qtbot.addWidget(dlg)
    dlg.set_images([str(p) for p in paths])
    for i in (1, 2):
        dlg.show_frame(i)
        assert np.unravel_index(np.argmax(dlg.viewer.data[30:50, 20:40]), (20, 20)) == (10, 10)  # star back at 30, 40
    dlg.play.setChecked(True)
    assert dlg.timer.isActive() and dlg.label.text().startswith("3 / 3")
    dlg.close()
    assert not dlg.timer.isActive()


def test_blink_from_the_menu_starts_with_the_open_images(qtbot, tmp_path):
    from astrowb.ui.main_window import MainWindow

    paths = []
    for i in range(2):
        fits.PrimaryHDU(np.full((20, 30), 100.0 + i, np.float32)).writeto(tmp_path / f"o{i}.fits")
        paths.append(str(tmp_path / f"o{i}.fits"))
    win = MainWindow(Settings(tmp_path / "s"))
    qtbot.addWidget(win)
    try:
        win.open_many(paths)
        dlg = win.blink_dialog()
        assert len(dlg.paths) == 2 and dlg.viewer.data is not None
        dlg.close()
    finally:
        win.engine.shutdown()


def test_marked_stars_stay_visible_on_a_zoomed_out_frame(qtbot):
    """On a large frame fitted to the window a 4-pixel aperture is a dot: a cross of fixed screen size shows each
    marked star while the real rings are too small to see; the rings themselves are in image pixels and grow with the
    zoom (a fixed-size ring was taken for the aperture by the owner: "the rings cover the same area when I zoom")."""
    import numpy as np
    from PySide6.QtWidgets import QGraphicsEllipseItem

    from astrowb.ui.viewer import TINY, ImageViewer

    v = ImageViewer()
    qtbot.addWidget(v)
    v.resize(400, 400)
    v.show()
    v.set_image(np.random.default_rng(1).normal(100, 5, (2048, 2048)).astype(np.float32))
    v.fit()
    v.set_markers([(1000.0, 900.0, 4.0, "lime", "T1"), (1000.0, 900.0, 10.0, "lime", "", "dash")])
    reticles = [m for m in v._markers if m.data(0) is not None]
    assert len(reticles) == 1 and reticles[0].isVisible()  # 4 px of 2048 shown in 400: under one screen pixel
    assert not isinstance(reticles[0], QGraphicsEllipseItem)  # a cross, not a ring
    ring = next(m for m in v._markers if isinstance(m, QGraphicsEllipseItem))
    before = v.transform().mapRect(ring.sceneBoundingRect()).width()
    v.zoom(1.5 * TINY / (10 * abs(v.transform().m11())))  # the outer ring now 1.5 x TINY screen pixels
    assert not reticles[0].isVisible()
    assert v.transform().mapRect(ring.sceneBoundingRect()).width() > 3 * before  # grows with the zoom


def test_eight_bit_pictures_are_not_shown_black_and_white():
    """A night picture from a phone: the sky noise is below one 8-bit level, zscale alone gave a range one level
    wide (two grey levels on screen). Now it shows the sky and the stars; 16-bit frames keep zscale exactly."""
    import numpy as np

    from astrowb import display

    rng = np.random.default_rng(2)
    yy, xx = np.mgrid[:300, :400]
    sky = 300 + 20000 * np.exp(-((xx - 200) ** 2 + (yy - 150) ** 2) / 8) + rng.normal(0, 10, yy.shape)
    eight = np.clip(sky / 80, 0, 255).astype(np.uint8).astype(np.float32)  # the sky is one level: 3
    shown = display.to_display(eight)
    assert len(np.unique(shown)) >= 8  # the star's levels, not two greys
    assert int(shown[150, 200]) - int(np.median(shown)) > 150 and 10 < np.median(shown) < 60  # white star, dark sky
    assert display.display_limits(eight) == (1.0, 19.0)  # the same with every astropy version (zscale is not)
    luminance = (0.299 * eight + 0.587 * eight + 0.114 * eight).astype(np.float32)  # a colour PNG: not quite integers
    assert np.allclose(display.display_limits(luminance), (1.0, 19.0), atol=1e-4)
    sixteen = np.clip(sky, 0, 65535).astype(np.uint16).astype(np.float32)
    from astropy.visualization import ZScaleInterval

    assert display.display_limits(sixteen) == tuple(
        float(v) for v in ZScaleInterval().get_limits(display._sample(sixteen))
    )


def test_thumbnail_of_a_gzipped_file_is_quick(tmp_path):
    import time

    import numpy as np
    from astropy.io import fits

    from astrowb.io.fits import thumbnail

    img = np.random.default_rng(3).normal(300, 10, (1200, 1600)).astype(np.float32)
    fits.PrimaryHDU(img).writeto(tmp_path / "a.fits")
    fits.PrimaryHDU(img).writeto(tmp_path / "a.fits.gz")
    t = time.perf_counter()
    small = thumbnail(tmp_path / "a.fits.gz")
    assert time.perf_counter() - t < 3  # row by row it took minutes
    assert np.array_equal(small, thumbnail(tmp_path / "a.fits"))


def test_hover_rings_follow_size_and_zoom_without_moving_the_mouse(qtbot):
    """The owner: after Shift + wheel (ring size) or a zoom the rings vanished until the mouse moved, so the aperture
    could not be seen growing or shrinking. They are drawn again at once under the mouse."""
    import numpy as np
    from PySide6.QtCore import QPoint
    from PySide6.QtGui import QCursor

    from astrowb.ui.viewer import ImageViewer

    viewer = ImageViewer()
    qtbot.addWidget(viewer)
    viewer.resize(400, 300)
    viewer.show()
    viewer.set_image(np.random.default_rng(0).normal(100, 5, (200, 300)).astype(np.float32))
    spot = QPoint(150, 120)
    QCursor.setPos(viewer.viewport().mapToGlobal(spot))
    if viewer.viewport().mapFromGlobal(QCursor.pos()) != spot:
        import pytest

        pytest.skip("this platform does not move the mouse pointer")

    def ring_radius():
        rings = [i for i in viewer._hover_items if hasattr(i, "rect")]
        return rings[0].rect().width() / 2 if rings else None

    viewer.set_pick(True, [(5.0, False)])
    assert ring_radius() == 5.0
    viewer.set_pick(True, [(5.5, False)])  # Shift + wheel: one step larger
    assert ring_radius() == 5.5
    viewer.zoom(1.25)
    under = viewer.mapToScene(spot)
    assert abs(viewer._hover_items[0].pos().x() - under.x()) < 1e-6  # still centred under the mouse
