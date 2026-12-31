import base64
import io

from flask import Flask, jsonify, render_template, request
from PIL import Image, ImageOps

from detector import detect
from output import draw, save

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


@app.post("/analyse")
def analyse():
    file = request.files.get("image")
    if file is None:
        return jsonify(error="bad_file"), 400
    try:
        img = load_image(file.read())
    except TypeError:
        return jsonify(error="bad_type"), 400
    except Exception:
        return jsonify(error="bad_file"), 400

    lang = "ta" if request.form.get("lang") == "ta" else "si"
    try:
        report = detect(img, lang)
    except Exception:
        app.logger.exception("detection failed")
        return jsonify(error="server"), 500

    report.update(warnings=[], duplicate_of=None)
    img = draw(img, report["objects"], lang)
    save(img, report)

    out = io.BytesIO()
    img.save(out, "JPEG", quality=90)
    encoded = base64.b64encode(out.getvalue()).decode()
    return jsonify(image="data:image/jpeg;base64," + encoded, **report)


@app.errorhandler(413)
def too_large(_):
    return jsonify(error="too_large"), 413


if __name__ == "__main__":
    app.run(debug=False)
