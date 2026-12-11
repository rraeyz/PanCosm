"""Checks of the frames and star positions a photometry step is given, before it measures anything."""


def first_frame(images):
    """The marked (first) frame; none at all is said plainly (an automation whose scan or quality check gave none)."""
    if not images:
        raise ValueError("no frames to measure: none were found in the folder, or the quality check left them all out")
    return images[0]


def check_positions(image, target, comps=()):
    """Stars given outside the frame (a typo, the wrong frame's coordinates) are named, before photometry fails
    with a message about arrays."""
    from ..calibration.masters import load

    ny, nx = load(image)[0].shape[-2:]
    if not (0 <= target[0] < nx and 0 <= target[1] < ny):
        raise ValueError(f"the target position {target[0]:g}, {target[1]:g} is outside the image ({nx} × {ny} px)")
    for i, xy in enumerate(comps or (), 1):
        if not (0 <= xy[0] < nx and 0 <= xy[1] < ny):
            raise ValueError(f"comparison star {i} at {xy[0]:g}, {xy[1]:g} is outside the image ({nx} × {ny} px)")
