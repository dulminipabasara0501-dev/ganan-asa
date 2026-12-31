import base64
import io
import json

from flask import Flask, jsonify, render_template, request
from PIL import Image, ImageOps

from detector import detect
from duplicates import find, fingerprint, remember
from output import RESULTS, draw, save
from quality import check, warning

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 20 * 1024 * 1024  # 20 MB
MAX_SIDE = 1280
ALLOWED = {"JPEG", "PNG", "WEBP"}


def load_image(data):
    """Validate the bytes, fix rotation, convert to RGB and resize."""
    img = Image.open(io.BytesIO(data))
    if img.format not in ALLOWED:
        raise TypeError("unsupported format")
    img = ImageOps.exif_transpose(img).convert("RGB")
    img.thumbnail((MAX_SIDE, MAX_SIDE))
    return img


@app.get("/")
def home():
    return render_template("index.html")


def respond(img, report):
    out = io.BytesIO()
    img.save(out, "JPEG", quality=90)
    encoded = base64.b64encode(out.getvalue()).decode()
    return jsonify(image="data:image/jpeg;base64," + encoded, **report)


def process(data, img, lang):
    sha, phash = fingerprint(data, img)
    old = find(sha, phash)
    if old and old["lang"] == lang:
        try:  # show the earlier result again
            report = json.loads((RESULTS / f'{old["name"]}.json').read_text(encoding="utf-8"))
            report["duplicate_of"] = old["name"] + ".jpg"
            report["warnings"].insert(0, warning("duplicate", lang))
            return respond(Image.open(RESULTS / f'{old["name"]}.jpg'), report)
        except (OSError, ValueError):
            pass  # the earlier files were deleted, so analyse again

    improved, numbers, codes = check(img)
    report = detect(improved, lang)
    if report["total_objects"] >= 10:
        codes.append("crowded")
    if old:
        codes.insert(0, "duplicate")
    report.update(image_quality=numbers,
                  warnings=[warning(c, lang) for c in codes],
                  duplicate_of=old["name"] + ".jpg" if old else None)
    labelled = draw(improved, report["objects"], lang)
    name = save(labelled, report)
    if not old:
        remember(sha, phash, name, lang)
    return respond(labelled, report)


@app.post("/analyse")
def analyse():
    file = request.files.get("image")
    if file is None:
        return jsonify(error="bad_file"), 400
    data = file.read()
    try:
        img = load_image(data)
    except TypeError:
        return jsonify(error="bad_type"), 400
    except Exception:
        return jsonify(error="bad_file"), 400
    lang = "ta" if request.form.get("lang") == "ta" else "si"
    try:
        return process(data, img, lang)
    except Exception:
        app.logger.exception("analysis failed")
        return jsonify(error="server"), 500


@app.errorhandler(413)
def too_large(_):
    return jsonify(error="too_large"), 413


if __name__ == "__main__":
    app.run(debug=False)
