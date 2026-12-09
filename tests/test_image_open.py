"""IMG-1: every FITS flavour Astropy reads opens as float32 with its values; a file that cannot be opened is said in
words (its size, what its first bytes are, the bytes a cut-short FITS lacks), never as the reader's exception."""

import bz2

import numpy as np
import pytest
from astropy.io import fits

from astrowb.io.bayer import fits_copy
from astrowb.io.fits import read_image
from astrowb.io.unreadable import kind, reason
from astrowb.ui import i18n
from astrowb.ui.messages import translate


@pytest.fixture
def turkish(qapp):
    translators = i18n.install(qapp, "tr")
    yield
    for t in translators:
        qapp.removeTranslator(t)


def _open(path):
    try:
        return read_image(fits_copy(path))
    except Exception as e:
        return reason(path, e)


def test_fits_flavours_open_with_their_values(tmp_path):
    a = np.arange(40 * 30).reshape(40, 30)
    fits.PrimaryHDU((a + 1000).astype(np.uint16)).writeto(tmp_path / "u16.fits")  # BZERO = 32768
    fits.PrimaryHDU(a.astype(np.int64)).writeto(tmp_path / "i64.fits")
    fits.HDUList([fits.PrimaryHDU(), fits.CompImageHDU(a.astype(np.int32))]).writeto(tmp_path / "tile.fz")
    (tmp_path / "b.fits.bz2").write_bytes(bz2.compress((tmp_path / "i64.fits").read_bytes()))
    for name, want in (("u16.fits", a + 1000), ("i64.fits", a), ("tile.fz", a), ("b.fits.bz2", a)):
        data, _, _ = _open(tmp_path / name)
        assert data.dtype == np.float32 and np.array_equal(data, want), name


def test_cut_short_fits_says_the_missing_bytes(tmp_path):
    fits.PrimaryHDU(np.zeros((100, 100), np.int16)).writeto(tmp_path / "f.fits")
    whole = (tmp_path / "f.fits").read_bytes()
    (tmp_path / "f.fits").write_bytes(whole[:18040])
    # 2880 header bytes + 100 x 100 x 2 data bytes = 22880 needed, 18040 there
    assert _open(tmp_path / "f.fits") == (
        "the file f.fits is cut short by 4840 bytes: still being written, or the copy broke off"
    )
    (tmp_path / "h.fits").write_bytes(whole[:300])
    assert _open(tmp_path / "h.fits") == (
        "the file h.fits (300 bytes) cannot be read: it holds a FITS header without its END card: the file is cut short"
    )


def test_unreadable_files_say_what_they_hold(tmp_path, turkish):
    files = {
        "e.fits": (b"", "nothing: the file is empty"),
        "t.fits": (b"hello\n" * 10, "text"),
        "p.jpg": (b"\x89PNG\r\n\x1a\n" + bytes(range(256)), "a PNG picture"),
        "x.fits": (b"XISF0100" + bytes(range(256)), "a XISF file, which this program does not read yet"),
    }
    for name, (content, words) in files.items():
        (tmp_path / name).write_bytes(content)
        text = _open(tmp_path / name)
        assert text == f"the file {name} ({len(content)} bytes) cannot be read: it holds {words}", name
        assert translate(text) != text and translate(words) != words, name  # Turkish for each part
    assert kind(bytes(range(256))) == "data of an unknown kind"
    assert reason(tmp_path / "none.fits", OSError()) == f"file not found: {tmp_path / 'none.fits'}"
    assert reason(tmp_path / "e.fits", ValueError("no image data in file")) == "no image data in file"
