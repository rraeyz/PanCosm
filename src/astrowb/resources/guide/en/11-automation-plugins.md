# Automation and plugins
An **automation** chains steps into your own pipeline — "calibrate the frames in a folder → measure the light curve → time the minimum → O-C" — and runs it in one go. **Plugins** add your own steps. The Automation window opens from its block on the Start page or the Window menu, with its own menus: **File → New automation** and **Save the automation as…**, **Steps** (add, remove, move up or down) and **Run** (run the automation, send its sequence to the Observing window, process after the sequence).

![The Automation window](images/en/window-automation.jpg)

## Ready templates {#automation-plugins-ready-templates}
The **Automation** window lists ready templates (marked "template") and your own automations:

- **Eclipsing binary night** — a dusk-to-dawn sequence, then calibration, comparison stars, light curve, time of minimum (Kwee–van Woerden) and O-C.
- **Exoplanet transit** — the same, with the trapezoid fit for the mid-transit time.
- **End-of-night calibration and stack** — darks and bias at dawn, then masters, calibration and a stacked image.
- **Spectroscopy night → RV → orbit** — every long-slit frame reduced with the arc, radial velocities against a template, and a single-lined orbit.
- **Variable star: light curve → period** — light curve and a Lomb–Scargle period search.

Select one to see its description and its steps.

## Running an automation {#automation-plugins-running-automation}
1. Fill in the **Inputs** on the right (folders and files have a **…** button). Only what no step can produce is asked: for example the raw-frame folder and the target position.
2. Press **Run**. Each step runs as a normal task in the Tasks panel and is recorded in the project; the next starts when the previous one has finished. The line under the button says which step is running.
3. When it is done, the results of the last step (e.g. the time of minimum and O-C) are shown below. If a step fails, the automation stops there and the error is shown.

## The observing part {#automation-plugins-observing-part}
Templates with an observing sequence have **To the Observing window**: it fills in the target, start and end (e.g. dusk and dawn) and the exposure rows. Add the coordinates, check the exposure times and start it there. Tick **Process after the sequence** before sending it: when the sequence ends (also when the weather stops it early, if frames were taken), the automation runs by itself on the sequence's folder. With a remote observatory the frames are first copied to this computer, then processed.

## Building your own {#automation-plugins-building-your-own}
1. **New** starts an empty automation (or start from a template and change it).
2. Choose a step in the list under **Steps, in order** and press **Add step**. **Remove**, **Up** and **Down** change the order.
3. Select a step to see its **settings**:
   - lines starting with **←** are its inputs. By default an input takes the data of the same name produced by an earlier step (or typed in Inputs). Type another name to link it, e.g. the stacking step's `images` ← `calibrated`;
   - `name.field` takes one field of a result, or that field of every row: e.g. the orbit's `time` ← `rvs.bjd`;
   - text with braces builds a file name, e.g. `{output_dir}/{item}_1d.fits`;
   - the other lines are the step's parameters; type numbers, `true`/`false`, `null`, lists like `[1, 2]`, or text.
4. **Save as…** stores it under a name in your settings folder (`automations`), where it appears in the list next time.

The steps show as a chain of cards, each with its title and a one-line summary of its settings; a step can also be dragged from the step library onto the chain, to the place where it is dropped. For the selected step, **On error:** chooses *stop* (a failed step ends the run), *skip* (the step is left out; later steps that need its results fail) or *continue* (the run goes on with the next step, or the next item of a repeated step). Right-click a card for **Run from here**. Before a run, the **Run plan** lists every step's inputs and where each comes from (an earlier step's output, the form, the automation's own value) and what is missing; tick **Don't ask again** to skip the question. **Stop** ends a run. **Schedule…** runs the automation at a local time you choose (today, else tomorrow); **Save as template** keeps it in the list as a template.

Automations are plain JSON files, so they can be shared: copy the file into another user's `automations` folder.

## Scripting and the command line {#automation-plugins-scripting}
Every step of the program can run without the window — for a night processed the same way each time, or for a
larger study.

**Command line.** `astrowb-cli steps` lists every step, `astrowb-cli help photometry.light_curve` shows its inputs,
settings and outputs. In the Photometry window, **File → Export → Recipe for the command line (.json)…** saves the
last measurement; it runs again without the window, also on another night's frames (the stars are found by their
sky position on the first frame when it is plate-solved), and writes the light-curve file:

```
astrowb-cli recipe night.json --set images='["n2/f001.fits", "n2/f002.fits"]' output=n2.lc.ecsv
```

**Python.** Every step is a function of `astrowb.api`, with its help from `help()`; the results can be read as
tables:

```python
from astrowb import api

lc = api.photometry.light_curve(images=frames, target_xy=[512, 300], comps_xy=[[400, 280]])["light_curve"]
out = api.timeseries.period(time=lc["time"], flux=lc["rel_flux"], p_min=0.1, p_max=2.0)
print(out["best"])
periodogram = out.to_table()  # periods and power as an astropy Table
```

## Plugins {#automation-plugins-plugins}
**What they are:** a plugin is a small extra tool you add to the application yourself — for a calculation the application does not have, or one only your group needs. It is one Python file. Once it is in the plugins folder it appears in the **Plugins** menu, opens a small form for its inputs, runs like every built-in step (in the background, with progress and Cancel, recorded in the project) and can be used as a step of an automation.

**You do not need to program to try them.** **Plugins → Install the example plugins** adds three ready ones:
- **plugin.exposure_time** — how many seconds to expose for a wanted signal-to-noise, from the star's magnitude, your zero point, sky, read noise and aperture (the CCD equation). Only numbers, no file.
- **plugin.sky_level** — the sky level and its noise in a FITS image (to compare nights or check flats).
- **plugin.light_curve_summary** — points, time span, scatter in millimagnitudes and the deepest point of a light-curve CSV file.

Choose one in the **Plugins** menu, fill in the form, press OK; the result opens in a window when it is ready. A plugin that has an error is listed as "Failed to load" with the reason; it never stops the application. Plugins run with your rights like any program you install: use only files you trust.

## Writing your own plugin {#automation-plugins-writing-your-own-plugin}
Open **Plugins → Open plugins folder**, copy one of the examples, rename it and change it. This is the whole sky-level example:

```python
from astrowb.engine.steps import step


@step("plugin.sky_level", inputs=("image",), outputs=("sky",), sigma=3.0)
def sky_level(inputs, params, ctx):
    """Median sky level and noise of a FITS image (stars clipped)."""
    from astropy.io import fits
    from astropy.stats import sigma_clipped_stats

    data = fits.getdata(inputs["image"])
    _, median, std = sigma_clipped_stats(data, sigma=params["sigma"])
    return {"sky": {"median": float(median), "noise": float(std)}}
```

- The text in quotes after `@step` is the tool's name; it must start with `plugin.`.
- `inputs` are what the form asks for (file paths or numbers); the words after them (`sigma=3.0`) are settings with their default values.
- The function receives them as `inputs["image"]` and `params["sigma"]` and returns a dictionary of results (numbers, text, lists).
- For long work call `ctx.progress(0.5, "message")` now and then, and `ctx.check()` inside loops so Cancel works.
- numpy, scipy, astropy, photutils and matplotlib are always available. Save the file; the Plugins menu picks it up the next time it opens.
