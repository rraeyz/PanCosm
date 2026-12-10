"""How a calibrated light is written (plans/calibration.md CAL-14): float32, float32 RICE tile-compressed, or 16-bit
scaled integers for other programs. Masters and SCI / VAR / DQ planes files stay float32.

save(path, data, header, data_type)   the file; "float32" writes exactly what masters.save writes
rounding(paths)                        the largest BSCALE among 16-bit files (ADU a value may be rounded by), or 0
"""

import numpy as np
from astropy.io import fits
from astropy.io.fits.hdu.compressed import DITHER_SEED_CHECKSUM

from ..core.atomic import write_fits
from . import masters

CHOICES = ("float32", "float32_rice", "int16")
QUANTIZE = 16  # RICE quantises floats to σ / 16 of each tile's noise: far below the noise, but not lossless
BLANK = -32768  # 16-bit: the value NaN pixels become; the data use -32767…32767


def save(path, data, header, data_type="float32"):
    if data_type == "float32_rice":
        # dither seed from the data's checksum: the same frame gives the same file
        hdu = fits.CompImageHDU(np.asarray(data, np.float32), header, compression_type="RICE_1",
                                quantize_level=QUANTIZE, dither_seed=DITHER_SEED_CHECKSUM)  # fmt: skip
        hdu.header.add_history(f"written RICE_1 compressed, floats quantised q = {QUANTIZE}")
        write_fits([fits.PrimaryHDU(), hdu], path, output_verify="silentfix")
        return str(path)
    if data_type == "int16":
        write_fits(_int16(data, header), path, output_verify="silentfix")
        return str(path)
    return masters.save(path, data, header)


def _int16(data, header):
    """BITPIX 16 with BZERO / BSCALE spanning the data's finite range; NaNs become BLANK."""
    data = np.asarray(data, np.float64)
    good = np.isfinite(data)
    lo, hi = (float(data[good].min()), float(data[good].max())) if good.any() else (0.0, 0.0)
    bscale = (hi - lo) / 65534 if hi > lo else 1.0
    bzero = (hi + lo) / 2
    stored = np.full(data.shape, BLANK, np.int16)
    stored[good] = np.clip(np.round((data[good] - bzero) / bscale), -32767, 32767)
    hdu = fits.PrimaryHDU(stored, header)  # astropy drops the header's own BZERO / BSCALE: ours are set after
    hdu.header["BSCALE"] = (bscale, "16-bit: physical = BZERO + BSCALE * stored")
    hdu.header["BZERO"] = bzero
    hdu.header["BLANK"] = (BLANK, "NaN pixels")
    hdu.header.add_history(f"16-bit: values rounded to {bscale:.6g} ADU")
    return hdu


def rounding(paths):
    """The largest BSCALE of the 16-bit files among paths (0 when none): what the run's warning says."""
    out = 0.0
    for p in paths:
        with fits.open(p) as hdul:
            h = hdul[0].header
            if h.get("BITPIX") == 16 and "BSCALE" in h:
                out = max(out, float(h["BSCALE"]))
    return out
