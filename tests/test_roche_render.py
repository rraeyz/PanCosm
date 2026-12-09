"""models/roche_render (MOD-16): the painter's faces cover exactly the model's own projected area."""

import numpy as np
import pytest

from astrowb.models import roche, roche_lc, roche_render, spots


def _covered(polygons, points):
    """True where points (p, 2) lie inside any convex counter-clockwise quadrilateral (a rasteriser for the test)."""
    hit = np.zeros(len(points), bool)
    lo, hi = polygons.min(axis=1), polygons.max(axis=1)
    for poly, a, b in zip(polygons, lo, hi, strict=True):
        near = np.flatnonzero(np.all((points >= a) & (points <= b), axis=1) & ~hit)
        if not len(near):
            continue
        p = points[near]
        inside = np.ones(len(near), bool)
        for k in range(4):
            e0, e1 = poly[k], poly[(k + 1) % 4]
            inside &= (e1[0] - e0[0]) * (p[:, 1] - e0[1]) - (e1[1] - e0[1]) * (p[:, 0] - e0[0]) >= -1e-12
        hit[near[inside]] = True
    return hit


def _silhouette_area(sc, n=400):
    """The area the painted faces cover: pixel centres on an n × n grid over the picture, each face tested only
    against the pixels of its own bounding box."""
    poly = sc["polygons"]
    p = poly.reshape(-1, 2)
    origin, step = p.min(axis=0), (p.max(axis=0) - p.min(axis=0)).max() / n
    first = np.floor((poly.min(axis=1) - origin) / step).astype(int)
    span = int(np.ceil(((poly.max(axis=1) - poly.min(axis=1)) / step).max())) + 2
    off = np.stack(np.meshgrid(np.arange(span), np.arange(span)), axis=-1).reshape(-1, 2)
    pix = first[:, None, :] + off[None]  # (faces, span², 2)
    pts = origin + (pix + 0.5) * step
    inside = np.ones(pix.shape[:2], bool)
    for k in range(4):
        e0, e1 = poly[:, k, None, :], poly[:, (k + 1) % 4, None, :]
        cross = (e1[..., 0] - e0[..., 0]) * (pts[..., 1] - e0[..., 1]) - (e1[..., 1] - e0[..., 1]) * (
            pts[..., 0] - e0[..., 0]
        )
        inside &= cross >= -1e-12
    ids = pix[inside]
    return len(np.unique(ids[:, 0] * (n + span + 2) + ids[:, 1])) * step * step


def _roche_pair(q, om, n_theta=30):
    flat = ("quadratic", (0.0, 0.0))
    s1 = roche_lc.star(None, 1.0, flat, n_theta, roche_q=q, om=om)
    s2 = roche_lc.star(None, 1.0, flat, n_theta, second=True, roche_q=1 / q, om=om / q + (q - 1) / (2 * q))
    return s1, s2


@pytest.mark.parametrize(
    "kind",
    ["detached", "contact"],
)
def test_silhouette_matches_the_models_projected_area(kind):
    q = 0.6
    om_in, om_out = roche.critical(q)
    om = om_in + 1.5 if kind == "detached" else om_in - 0.5 * (om_in - om_out)
    s1, s2 = _roche_pair(q, om)
    incl = 80.0
    phases = np.linspace(0, 1, 50, endpoint=False)
    model = roche_lc.flux(phases, incl, s1, s2)  # unit intensity, no limb darkening: the visible projected area
    drawn = np.array([_silhouette_area(roche_render.scene(s1, s2, ph, incl)) for ph in phases])
    assert np.max(np.abs(drawn / model - 1)) < 0.01


def test_contact_shows_the_neck_and_detached_a_gap():
    q = 0.6
    om_in, om_out = roche.critical(q)
    l1 = roche.lagrange(q)[0]
    for om, joined in ((om_in - 0.5 * (om_in - om_out), True), (om_in + 1.5, False)):
        s1, s2 = _roche_pair(q, om, n_theta=20)
        sc = roche_render.scene(s1, s2, 0.25, 90.0)  # quadrature, edge-on: the stars side by side
        ex, ey = roche_render._basis(roche_render.observer_direction(0.25, 90.0), None)
        neck = np.array([[np.array([l1, 0, 0]) @ ex, 0.0]])
        assert _covered(sc["polygons"], neck)[0] == joined


def test_spheres_cull_order_and_shading():
    s1 = roche_lc.star(0.2, 1.0, ("linear", (0.6,)), n_theta=20)
    s2 = roche_lc.star(0.1, 0.5, ("linear", (0.6,)), n_theta=20, second=True)
    sc = roche_render.scene(s1, s2, 0.25, 90.0)
    # well apart at quadrature: two discs, π r² each
    assert _silhouette_area(sc) == pytest.approx(np.pi * (0.2**2 + 0.1**2), rel=0.01)
    assert set(sc["star"]) == {0, 1} and not sc["hidden"].any()
    assert sc["shade"][sc["star"] == 0].max() == pytest.approx(1.0, abs=0.01)  # disc centre: I₀ at μ ≈ 1
    assert sc["shade"][sc["star"] == 1].min() >= 0.5 * 0.4 - 1e-9  # the limb: I₀ (1 − 0.6)
    # primary eclipse: star 2 in front hides part of star 1; the top view keeps those faces flagged
    eclipse = roche_render.scene(s1, s2, 0.0, 90.0)
    assert eclipse["hidden"][eclipse["star"] == 0].any() and not eclipse["hidden"][eclipse["star"] == 1].any()
    assert eclipse["star"][-1] == 1  # the nearest face is star 2's
    top = roche_render.scene(s1, s2, 0.0, 90.0, view="top")
    assert top["hidden"].sum() == eclipse["hidden"].sum()
    with pytest.raises(ValueError):
        roche_render.scene(s1, s2, 0.0, 90.0, view="side")


def test_spots_darken_their_faces():
    s1 = roche_lc.star(0.2, 1.0, n_theta=20)
    s2 = roche_lc.star(0.1, 1.0, n_theta=20, second=True)
    cool = spots.spotted(s1, [(90.0, 180.0, 30.0, 0.7)], 1.0)  # on the far side from the companion
    plain = roche_render.scene(s1, s2, 0.5, 90.0)  # star 1 in front, its back (longitude 180°) towards us
    spotted = roche_render.scene(cool, s2, 0.5, 90.0)
    assert spotted["shade"].min() < 0.5 * plain["shade"].min()


def test_models_page_system_view(qtbot, tmp_path):
    from astrowb.ui import models_system
    from astrowb.ui.models_page import ModelsPage

    page = ModelsPage()
    qtbot.addWidget(page)
    assert page.system_panel.isHidden() and page.system.scene is None
    fit = {"derived": {"r1": 0.2, "r2": 0.1}, "params": {"j": 0.5, "incl": 88.0}, "ld1": [0.4, 0.2], "ld2": [0.4, 0.2]}
    models_system.set_result(page.system, fit)
    page.plot.cursor_x = 1.25  # the mouse at phase 0.25 on the light curve
    page.plot.cursor_moved.emit("")
    assert page.system.phase == pytest.approx(0.25) and len(page.system.scene["polygons"]) > 100
    page.system.set_view("top")
    page.system.resize(300, 200)
    assert not page.system.grab().isNull()
    models_system.save_picture(page, str(tmp_path / "system.png"))
    assert (tmp_path / "system.png").stat().st_size > 0
    models_system.set_result(page.system, None)
    assert page.system.scene is None
