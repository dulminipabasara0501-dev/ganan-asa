import hashlib
import json

import cv2
import numpy as np

from output import RESULTS

HISTORY = RESULTS / "history.json"
MAX_DISTANCE = 8  # out of 64 bits


def fingerprint(data, img):
    """Exact hash of the file and perceptual hash (pHash) of the picture."""
    gray = np.array(img.convert("L").resize((32, 32)), np.float32)
    low = cv2.dct(gray)[:8, :8]
    bits = "".join("1" if v else "0" for v in (low > np.median(low)).flatten())
    # a plain wall has no pattern, so its perceptual hash is meaningless
    return hashlib.sha1(data).hexdigest(), bits if gray.std() > 8 else None


def load():
    try:
        return json.loads(HISTORY.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []


def find(sha, phash):
    history = load()
    for item in history:
        if item["sha"] == sha:
            return item
    for item in history:
        if phash and item["phash"]:
            if sum(a != b for a, b in zip(phash, item["phash"])) <= MAX_DISTANCE:
                return item
    return None


def remember(sha, phash, name, lang):
    history = load() + [{"sha": sha, "phash": phash, "name": name, "lang": lang}]
    HISTORY.write_text(json.dumps(history), encoding="utf-8")
