import re
from difflib import SequenceMatcher

import pytesseract
from PIL import ImageOps


def norm(s):
    return re.sub(r"[^a-zа-я0-9]", "", s.lower().replace("ё", "е"))


def lines(img, scale=2):
    """Строки текста с координатами слов (обычное и инвертированное изображение)."""
    gray = ImageOps.grayscale(img).resize((img.width * scale, img.height * scale))
    result = []
    for variant in (gray, ImageOps.invert(gray)):
        d = pytesseract.image_to_data(variant, lang="rus+eng", config="--psm 11",
                                      output_type=pytesseract.Output.DICT)
        rows = {}
        for i, word in enumerate(d["text"]):
            if norm(word):
                key = (d["block_num"][i], d["par_num"][i], d["line_num"][i])
                box = [d[k][i] / scale for k in ("left", "top", "width", "height")]
                rows.setdefault(key, []).append((word, *box))
        result += rows.values()
    return result


def find(rows, phrase):
    """Все места на экране, где написана фраза: (x, y, вся строка)."""
    target, n, found = norm(phrase), len(phrase.split()), []
    for row in rows:
        for i in range(len(row) - n + 1):
            part = row[i:i + n]
            text = norm("".join(w[0] for w in part))
            need = 1.0 if len(target) <= 4 else 0.75
            if SequenceMatcher(None, text, target).ratio() >= need:
                left, right = part[0][1], part[-1][1] + part[-1][3]
                y = part[0][2] + part[0][4] / 2
                found.append(((left + right) / 2, y, " ".join(w[0] for w in row)))
    return sorted(found, key=lambda m: m[1])
