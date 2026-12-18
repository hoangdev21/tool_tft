"""Read the lower, 20-game mission on a landscape TFT screenshot (BGR)."""
from pathlib import Path
import re

import cv2
import numpy as np
import pytesseract


def icon_position(frame):
    h, w = frame.shape[:2]
    # The smiling purple icon sits immediately above the right end of CHƠI.
    roi = cv2.resize(frame, (1600, 900))[480:620, 1290:1480]
    hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
    purple = cv2.inRange(hsv, (125, 65, 115), (169, 255, 255))
    face = cv2.inRange(hsv, (0, 15, 205), (34, 150, 255))
    if purple.mean() > 35 and face.mean() > 7:
        return round(.875*w), round(.63*h)


def back_position(frame, *, require_title=True):
    h, w = frame.shape[:2]
    hsv = cv2.cvtColor(cv2.resize(frame, (800, 450)), cv2.COLOR_BGR2HSV)
    gold = cv2.inRange(hsv, (12, 38, 145), (36, 210, 255))
    # Require both the gold arrow/label and the white heading below them.
    title = cv2.inRange(hsv[48:85, 38:242], (0, 0, 175), (179, 75, 255))
    if (gold[12:39, 25:65].mean() > 12 and gold[12:39, 65:125].mean() > 10
            and (not require_title or title.mean() > 18)):
        return round(.09*w), round(.055*h)


def _counter(crop):
    if not Path(pytesseract.pytesseract.tesseract_cmd).is_file():
        return None
    gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
    large = cv2.resize(gray, None, fx=4, fy=4, interpolation=cv2.INTER_CUBIC)
    binary = cv2.threshold(large, 133, 255, cv2.THRESH_BINARY_INV)[1]
    try:
        text = pytesseract.image_to_string(
            binary, config="--psm 7 -c tessedit_char_whitelist=0123456789/", timeout=2)
    except (OSError, RuntimeError):
        return None
    match = re.fullmatch(r"(\d{1,2})/20", "".join(text.split()))
    return int(match[1]) if match else None


def read_progress(frame):
    """Return 0..20 or None. Measure the entire track, including the unfilled end."""
    img = cv2.resize(frame, (1600, 900))[710:840, :675]
    b, g, r = cv2.split(img.astype(np.int16))
    pink = (r > 200) & (b > 190) & (g > 95) & (g < 212) & (r-g > 35)
    violet = (b > 205) & (r > 90) & (r < 185) & (g < 155) & (b-r > 58)
    empty = (g >= 38) & (g <= 92) & (abs(r-g) < 13) & (abs(b-g) < 20)
    # Restrict detection to the second row. Its neighbouring reward is outside the ROI.
    mask = (pink | violet | empty)[25:108, 170:].astype(np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((1, 5), np.uint8))
    _, _, boxes, _ = cv2.connectedComponentsWithStats(mask)
    for left, top, width, height, area in boxes[1:]:
        if not (380 <= width <= 430 and 13 <= height <= 27 and area > .87*width*height):
            continue
        x, y = 170 + left, 25 + top + height//2
        if not 190 <= x <= 238:
            continue
        band = np.s_[y-4:y+5, x:x+width]
        if violet[band].mean() > .97:
            check = pink[y-18:y+18, x-78:x-31]
            return 20 if check.sum() > 55 else None
        fill = pink[band].mean(axis=0) > .65
        count = round(20 * fill.mean())
        if count >= 20 or abs(20*fill.mean()-count) > .31:
            return None
        expected = np.arange(width) < fill.sum()
        if np.count_nonzero(fill != expected) > 4 or (pink | empty)[band].mean() < .97:
            return None
        crop = img[y-17:y+18, x-94:x-7]
        if np.count_nonzero(crop.min(axis=2) > 145) < 45:
            return None
        number = _counter(crop)
        if number is None or number == count:
            return count
    return None
