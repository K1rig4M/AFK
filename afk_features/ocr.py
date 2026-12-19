import re

from PIL import ImageOps

from .config import REF_W, REF_H

try:
    import pytesseract
except ImportError:
    pytesseract = None


def configure(path):
    if pytesseract and path:
        pytesseract.pytesseract.tesseract_cmd = path


def available():
    if pytesseract is None:
        return False
    try:
        pytesseract.get_tesseract_version()
        return True
    except Exception:
        return False


def _crop(img, box):
    sx, sy = img.width / REF_W, img.height / REF_H
    x0, y0, x1, y1 = box
    c = img.crop((int(x0 * sx), int(y0 * sy), int(x1 * sx), int(y1 * sy))).convert("L")
    c = ImageOps.autocontrast(c)
    return c.resize((c.width * 3, c.height * 3))


def text(img, box, lang="rus+eng", psm=6):
    if not available():
        return ""
    try:
        return pytesseract.image_to_string(_crop(img, box), lang=lang,
                                           config=f"--psm {psm}").strip()
    except Exception:
        return ""


def read_int(img, box):
    if not available():
        return None
    c = _crop(img, box)
    for im in (c, ImageOps.invert(c)):
        try:
            s = pytesseract.image_to_string(
                im, config="--psm 7 -c tessedit_char_whitelist=0123456789/")
        except Exception:
            continue
        m = re.findall(r"\d+", s)
        if m:
            return int(m[0])
    return None
