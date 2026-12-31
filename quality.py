import cv2
import numpy as np
from PIL import Image

DARK, BRIGHT, CLIPPED, BLUR, NOISE = 0.30, 0.80, 0.20, 60, 5.0

WARNINGS = {  # (Sinhala, Tamil)
    "dark": ("අඳුරු ඡායාරූපයකි — ප්‍රතිඵල නිවැරදි නොවිය හැක", "இருண்ட படம் — முடிவுகள் துல்லியமாக இல்லாமல் இருக்கலாம்"),
    "enhanced": ("අඳුරු ඡායාරූපය දීප්තිමත් කරන ලදී", "இருண்ட படம் பிரகாசமாக்கப்பட்டது"),
    "bright": ("ආලෝකය වැඩියි — ප්‍රතිඵල නිවැරදි නොවිය හැක", "அதிக ஒளி — முடிவுகள் துல்லியமாக இல்லாமல் இருக்கலாம்"),
    "blur": ("ඡායාරූපය බොඳ වී ඇත — නැවත ගන්න", "படம் மங்கலாக உள்ளது — மீண்டும் எடுக்கவும்"),
    "noise": ("කැටිති සහිත ඡායාරූපයකි — ඝෝෂාව අඩු කරන ලදී", "புள்ளிகள் நிறைந்த படம் — இரைச்சல் குறைக்கப்பட்டது"),
    "crowded": ("වස්තු බොහොමයක් ඇත — ගණන ආසන්න අගයකි", "பல பொருட்கள் உள்ளன — எண்ணிக்கை தோராயமானது"),
    "duplicate": ("මෙම ඡායාරූපය මීට පෙර විශ්ලේෂණය කර ඇත", "இந்தப் படம் ஏற்கனவே பகுப்பாய்வு செய்யப்பட்டது"),
}


def warning(code, lang):
    return WARNINGS[code][1 if lang == "ta" else 0]


def gray_of(a):
    return cv2.cvtColor(a, cv2.COLOR_RGB2GRAY)


def check(img):
    """Return (improved image, quality numbers, warning codes)."""
    a = np.array(img)
    gray = gray_of(a)
    brightness = float(gray.mean()) / 255
    codes, enhanced = [], False

    kernel = np.array([[1, -2, 1], [-2, 4, -2], [1, -2, 1]], np.float32)
    response = cv2.filter2D(gray.astype(np.float32), -1, kernel)
    if np.median(np.abs(response)) / (0.6745 * 6) > NOISE:
        a = cv2.fastNlMeansDenoisingColored(a, None, 7, 7, 7, 21)
        codes.append("noise")
        enhanced = True

    dark = brightness < DARK
    bright = brightness > BRIGHT or float((gray > 250).mean()) > CLIPPED
    if dark or bright:
        if dark:  # gamma correction lifts the shadows
            table = (255 * (np.arange(256) / 255) ** 0.6).astype(np.uint8)
            a = cv2.LUT(a, table)
        lab = cv2.cvtColor(a, cv2.COLOR_RGB2LAB)
        lab[:, :, 0] = cv2.createCLAHE(2.0, (8, 8)).apply(lab[:, :, 0])
        a = cv2.cvtColor(lab, cv2.COLOR_LAB2RGB)
        enhanced = True
        if bright:
            codes.append("bright")
        else:
            codes.append("dark" if gray_of(a).mean() / 255 < DARK else "enhanced")

    small = gray_of(a)
    small = cv2.resize(small, (640, max(1, 640 * small.shape[0] // small.shape[1])))
    blur = float(cv2.Laplacian(cv2.medianBlur(small, 3), cv2.CV_64F).var())
    if blur < BLUR and gray.std() > 8:  # a plain wall is not blur
        codes.append("blur")

    numbers = {"brightness": round(brightness, 2), "blur_score": round(blur, 1),
               "enhanced": enhanced}
    return Image.fromarray(a), numbers, codes
