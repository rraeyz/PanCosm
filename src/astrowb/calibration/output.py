"""What a calibration run writes and how much disk it needs (plans/calibration.md CAL-14).

need = estimate(frames)           bytes: every light as float32 or int16 (each colour half the size for a split mosaic),
                                  one master per group of calibration frames, FITS headers and blocks
check_space(folder, need)         ValueError naming both numbers when the disk cannot hold it (with 10 % spare)
"""

import shutil
from pathlib import Path

from ..core.errors import AppError

BLOCK = 2880  # FITS writes in blocks of this many bytes
HEADER = 2 * BLOCK  # a calibrated frame's header with its history and provenance (measured)


def _fits_bytes(ny, nx, bytes_per_pixel=4):
    data = ny * nx * bytes_per_pixel
    return HEADER + -(-data // BLOCK) * BLOCK


def estimate(frames, split_colour=False, planes=False, data_type="float32"):
    """Bytes the run will write: frames are scan records (dicts with kind, shape). planes: a light also carries
    its variance (float32) and DQ (uint8) extensions (an overestimate when there is no gain: no variance then).
    data_type "int16": plain lights take 2 bytes a pixel; "float32_rice" is counted as float32 (an upper bound)."""
    bpp = 2 if data_type == "int16" and (split_colour or not planes) else 4  # planes files stay float32
    total = 0
    groups = set()
    for f in frames:
        ny, nx = f.get("shape") or (0, 0)
        if f.get("kind") in ("light", "arc"):
            total += 4 * _fits_bytes(ny // 2, nx // 2, bpp) if split_colour else _fits_bytes(ny, nx, bpp)
            if planes:
                total += _fits_bytes(ny, nx) + _fits_bytes(ny, nx, 1)
        elif f.get("kind") in ("bias", "dark", "flat"):
            groups.add((f["kind"], tuple(f.get("shape") or ()), f.get("exptime"), f.get("filter")))
    for _kind, shape, *_ in groups:
        if len(shape) == 2:
            total += _fits_bytes(*shape)  # its master
    return total


def count_files(frames, split_colour=False):
    """How many files the run writes: a light (four colours when split) and one master per group."""
    lights = [f for f in frames if f.get("kind") in ("light", "arc")]
    groups = {(f["kind"], tuple(f.get("shape") or ()), f.get("exptime"), f.get("filter")) for f in frames
              if f.get("kind") in ("bias", "dark", "flat") and len(f.get("shape") or ()) == 2}  # fmt: skip
    return len(lights) * (4 if split_colour else 1) + len(groups)


def free_bytes(folder):
    """Free bytes on the disk that holds folder (its nearest existing parent when it is not made yet)."""
    probe = Path(folder)
    while not probe.exists() and probe.parent != probe:
        probe = probe.parent
    return shutil.disk_usage(probe).free


def check_space(folder, need, spare=0.1):
    """Raise AppError when folder's disk has less free space than need (+ spare); the free bytes otherwise."""
    free = free_bytes(folder)
    if free < need * (1 + spare):
        raise AppError(
            "the calibrated frames need {a} GB and the disk has {b} GB free",
            a=f"{need / 1e9:.1f}",
            b=f"{free / 1e9:.1f}",
        )
    return free
