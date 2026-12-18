"""Read the lower, 20-game mission on a landscape TFT screenshot (BGR)."""
from pathlib import Path
import re

import cv2
import numpy as np
import pytesseract


def icon_position(frame):
    """Find the bright smiling face inside its purple rim above the Play button."""
    h, w = frame.shape[:2]
    left, top = int(.73*w), int(.43*h)
    roi = frame[top:int(.77*h), left:int(.98*w)]
    hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
    purple = cv2.inRange(hsv, (121, 55, 100), (168, 255, 255))
    # The cheeks fade from peach to pink across the hue wrap at red.
    face = (cv2.inRange(hsv, (0, 12, 191), (35, 153, 255)) |
            cv2.inRange(hsv, (160, 12, 191), (179, 153, 255)))
    k = max(3, round(.009*h) | 1)
    face = cv2.morphologyEx(face, cv2.MORPH_CLOSE, np.ones((k,k), np.uint8))
    _, _, boxes, _ = cv2.connectedComponentsWithStats(face)
    candidates = []
    for x, y, width, height, area in boxes[1:]:
        if not (.052*h <= width <= .145*h and .038*h <= height <= .14*h):
            continue
        if area < .0021*h*h or not .75 <= width/height <= 2.1:
            continue
        cx, cy = x + width//2, y + height//2
        radius = round(.080*h)
        if cx < radius or cy < radius or cx+radius > roi.shape[1]:
            continue
        # Both sides and the band above the face must belong to the same rim.
        border = purple[cy-radius:cy+radius//2, cx-radius:cx+radius]
        side = max(1, radius//3)
        score = min(border[:, :side].mean(), border[:, -side:].mean(), border[:side].mean())
        if score > 23:
            candidates.append((score, int(left+cx), int(top+cy)))
    if candidates:
        return max(candidates)[1:]


def play_position(frame):
    """Localize the cyan button under a confirmed mission shortcut."""
    h, w = frame.shape[:2]
    left, top = int(.58*w), int(.74*h)
    hsv = cv2.cvtColor(frame[top:, left:], cv2.COLOR_BGR2HSV)
    blue = cv2.inRange(hsv, (84, 95, 102), (118, 255, 255))
    _, _, boxes, _ = cv2.connectedComponentsWithStats(blue)
    for x, y, width, height, area in boxes[1:]:
        if not (.18*w < width < .34*w and .075*h < height < .20*h and area > .42*width*height):
            continue
        label = hsv[y+height//4:y+3*height//4, x+width//3:x+3*width//4]
        if cv2.inRange(label, (0, 0, 177), (179, 85, 255)).mean() > 9:
            return int(left+x+width//2), int(top+y+height//2)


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
    """Locate the two aligned mission bars. Only the lower row counts."""
    h, w = frame.shape[:2]
    # Keep both rows even when the event panel moves or the image is cropped.
    if h > 900:
        w = round(w*900/h)
        frame = cv2.resize(frame, (w, 900), interpolation=cv2.INTER_AREA)
    img = frame[round(.24*frame.shape[0]):, :round(.72*w)]
    b, g, r = cv2.split(img.astype(np.int16))
    pink = (r > 192) & (b > 174) & (g > 85) & (g < 216) & (r-g > 30)
    violet = (b > 192) & (r > 80) & (r < 191) & (g < 166) & (b-r > 54)
    empty = (g >= 32) & (g <= 95) & (abs(r-g) < 15) & (abs(b-g) < 22)
    mask = (pink | violet | empty).astype(np.uint8)
    # Bridge the short antialiased seam, then remove text and vertical edges.
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((1, max(3, w//280 | 1)), np.uint8))
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((1, max(3, w//10 | 1)), np.uint8))
    _, _, boxes, _ = cv2.connectedComponentsWithStats(mask)
    bars = [(int(x), int(y+height//2), int(width)) for x,y,width,height,area in boxes[1:]
            if .18*w < width < .60*w and .024*width < height < .079*width
            and area > .80*width*height and x > .23*width]
    for x, y, width in bars:
        # The reference has two 407px tracks whose centres are 175px apart.
        if not any(abs(x-u) < .04*width and abs(width-length) < .045*width
                   and .36*width < y-v < .50*width for u,v,length in bars):
            continue
        half = max(1, round(.010*width))
        band = np.s_[y-half:y+half+1, x:x+width]
        margin = round(.046*width)
        rows = slice(y-margin, y+margin+1)
        if violet[band].mean() > .94:
            check = pink[rows, x-round(.20*width):x-round(.07*width)]
            if check.mean() > .032:
                return 20
            continue
        crop = img[rows, x-round(.23*width):x-round(.017*width)]
        if (crop.min(axis=2) > 145).mean() < .016:
            continue
        number = _counter(crop)
        fill = pink[band].mean(axis=0) > .6
        fraction = 20*fill.mean()
        count = round(fraction)
        expected = np.arange(width) < fill.sum()
        if count >= 20 or abs(fraction-count) > .36:
            continue
        if np.count_nonzero(fill != expected) > .015*width or (pink | empty)[band].mean() < .95:
            continue
        if number is None or number == count:
            return count
    return None
