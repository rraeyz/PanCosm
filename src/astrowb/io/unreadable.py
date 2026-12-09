"""IMG-1 item 5: what a file that cannot be opened holds, in words, instead of the reader's own exception (astropy's
"Empty or corrupt FITS file", Pillow's "cannot identify image file"...)."""

from pathlib import Path

# the files' published signatures (first bytes); XISF and SER are named so the user knows what was found
SIGNATURES = (
    (b"\x89PNG", "a PNG picture"),
    (b"\xff\xd8\xff", "a JPEG picture"),
    (b"II*\x00", "a TIFF picture"),
    (b"MM\x00*", "a TIFF picture"),
    (b"GIF8", "a GIF picture"),
    (b"\x1f\x8b", "gzip-compressed data"),
    (b"BZh", "bzip2-compressed data"),
    (b"PK\x03\x04", "ZIP-compressed data"),
    (b"XISF0100", "a XISF file, which this program does not read yet"),
    (b"LUCAM-RECORDER", "a SER file, which this program does not read yet"),
)


HEAD = 2880 * 200  # bytes read: a FITS header with thousands of cards still shows its END


def kind(head: bytes) -> str:
    """What a file's first bytes (at most HEAD of them) look like."""
    if not head:
        return "nothing: the file is empty"
    if head.startswith(b"SIMPLE  ="):
        # a header ends with an END card on an 80-byte boundary: none in the bytes there means the copy broke off
        cards = [head[i : i + 8] for i in range(0, len(head) - 79, 80)]
        if b"END     " in cards or len(head) >= HEAD:
            return "a FITS file"
        return "a FITS header without its END card: the file is cut short"
    for magic, name in SIGNATURES:
        if head.startswith(magic):
            return name
    if all(32 <= b < 127 or b in b"\t\r\n" for b in head[:512]):
        return "text"
    return "data of an unknown kind"


def reason(path, error) -> str:
    """The message for a file the Images window could not open. A ValueError already speaks to the user (no image
    in the file, cut short by n bytes); anything else is replaced by the file's size and what its first bytes are."""
    if isinstance(error, ValueError):
        return str(error)
    path = Path(path)
    if not path.is_file():
        return f"file not found: {path}"
    try:
        with open(path, "rb") as f:
            head = f.read(HEAD)
    except OSError as e:  # no permission, a disk error
        return f"{path.name}: {e.strerror or e}"
    reasons = kind(head)  # {reasons}: the words are translated on their own (ui/image_messages.py)
    return f"the file {path.name} ({path.stat().st_size} bytes) cannot be read: it holds {reasons}"
