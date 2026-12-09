"""planning.visibility.night: the Sun bracketed on a coarse grid gives the 2-minute grid's own answer."""

from astrowb.planning.visibility import Site


def test_night_brackets_on_a_coarse_grid_and_gives_the_fine_grid_answer():
    from astrowb.planning.visibility import TWILIGHT, _crossings, night, night_grid, sun_altitude

    for site in (Site("a", 39.9, 32.8, 900.0), Site("b", 64.0, -21.0, 0.0)):  # Iceland: no dark night in June
        for date in ("2026-12-01", "2026-06-21"):
            for kind in TWILIGHT:
                t = night_grid(site, date, 2.0)
                c = _crossings(t, sun_altitude(t, site), TWILIGHT[kind])
                every = [c[k][0] if c[k] else None for k in ("down", "up")]
                for a, b in zip(every, night(site, date, kind), strict=True):
                    assert (a is None) == (b is None) and (a is None or abs((a - b).sec) < 1e-3)
