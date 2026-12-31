import json
from datetime import datetime
from pathlib import Path

from PIL import ImageDraw, ImageFont, features

BASE = Path(__file__).parent
RESULTS = BASE / "results"
FONTS = {"si": BASE / "fonts" / "Sinhala.ttf", "ta": BASE / "fonts" / "Tamil.ttf"}

if not features.check("raqm"):
    print("WARNING: libraqm is missing, so letters may not join correctly")


def draw(img, objects, lang):
    img = img.copy()
    pen = ImageDraw.Draw(img)
    size = max(14, max(img.size) // 45)
    font = ImageFont.truetype(str(FONTS[lang]), size)
    for item in objects:
        x1, y1, x2, y2 = item["box"]
        pen.rectangle((x1, y1, x2, y2), outline="#00c2a8", width=3)
        text = f'{item["label"]} {item["index"]}'
        left, top, right, bottom = pen.textbbox((0, 0), text, font=font)
        w, h = right - left + 8, bottom - top + 8
        x = max(0, min(x1, img.width - w))
        y = y1 - h if y1 >= h else y1
        pen.rectangle((x, y, x + w, y + h), fill="#0f5e59")
        pen.text((x + 4 - left, y + 4 - top), text, font=font, fill="white")
    return img


def save(img, report):
    RESULTS.mkdir(exist_ok=True)
    name = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    img.save(RESULTS / f"{name}.jpg", quality=90)
    text = json.dumps(report, ensure_ascii=False, indent=2)
    (RESULTS / f"{name}.json").write_text(text, encoding="utf-8")
    return name
