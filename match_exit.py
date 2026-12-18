"""Locate in-match controls on a fresh BGR frame. All positions are in ADB pixels."""
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np

from screen_markers import MARKERS


@lru_cache(maxsize=3)
def _template(name):
    return cv2.imread(str(Path(__file__).with_name(name + ".png")), cv2.IMREAD_GRAYSCALE)


def _matches(gray, template, scale, ratios):
    if template is None:
        return
    seen = set()
    for ratio in ratios:
        w, h = (round(n * scale * ratio) for n in template.shape[::-1])
        if (w, h) in seen or min(w, h) < 8 or w > gray.shape[1] or h > gray.shape[0]:
            continue
        seen.add((w, h))
        interp = cv2.INTER_AREA if w < template.shape[1] else cv2.INTER_LINEAR
        tile = cv2.resize(template, (w, h), interpolation=interp)
        scores = cv2.matchTemplate(gray, tile, cv2.TM_CCOEFF_NORMED)
        _, score, _, (x, y) = cv2.minMaxLoc(scores)
        yield score, x, y, w, h, tile


def settings_target(frame):
    """Use the full cog or the left-hand crop, which ends at the cog's centre."""
    height, width = frame.shape[:2]
    left = round(.68 * width)
    region = frame[:round(.20 * height), left:]
    gray = cv2.cvtColor(region, cv2.COLOR_BGR2GRAY)
    hsv = cv2.cvtColor(region, cv2.COLOR_BGR2HSV)
    gold = cv2.inRange(hsv, (9, 30, 103), (41, 218, 255))
    best = 0.
    target = None
    ratios = (1., .94, 1.06, .86, 1.14, .78, 1.24, 1.34)
    for template, reference, partial in ((MARKERS["lobby_gear"], 540, False),
                                         (_template("caidat"), 720, True)):
        for score, x, y, w, h, _ in _matches(gray, template, height/reference, ratios):
            best = max(score, best)
            if score < (.74 if partial else .72):
                continue
            cx = x + (w-1 if partial else w//2)
            cy = y + (round(.43*h) if partial else h//2)
            # A gold rim around a dark hole distinguishes the cog from a coin or a face.
            r = round(.41*h)
            if cx-r < 0 or cy-r < 0 or cx+r >= gray.shape[1] or cy+r >= gray.shape[0]:
                continue
            patch = gold[cy-r:cy+r+1, cx-r:cx+r+1]
            yy, xx = np.ogrid[-r:r+1, -r:r+1]
            radius2 = (xx*xx + yy*yy) / (r*r)
            if patch[radius2 < .07].mean() > 70 or patch[(radius2 > .29) & (radius2 < .72)].mean() < 105:
                continue
            if target is None or score > target[0]:
                target = score, (left+cx, cy)
    return (target[1], target[0]) if target else (None, best)


def shop_target(frame):
    """Only close an open shop with five card slots AND a round gold toggle."""
    height, width = frame.shape[:2]
    if abs(width/height - 16/9) > .05:
        return None
    # Look for vertical separators between the five equally spaced shop cards.
    cards = frame[round(.075*height):round(.34*height)]
    dark = cv2.cvtColor(cards, cv2.COLOR_BGR2GRAY) < 65
    separators = 0
    for centre in (.212, .368, .525, .682, .838, .995):
        strip = dark[:, round((centre-.014)*width):round((centre+.014)*width)]
        if strip.size and strip.mean(axis=0).max() > .83:
            separators += 1
    if separators < 4:
        return None
    left, top = round(.84*width), round(.78*height)
    corner = frame[top:, left:]
    gray = cv2.GaussianBlur(cv2.cvtColor(corner, cv2.COLOR_BGR2GRAY), (5, 5), 1)
    circles = cv2.HoughCircles(gray, cv2.HOUGH_GRADIENT, 1.2, .07*height,
                               param1=90, param2=22, minRadius=round(.062*height),
                               maxRadius=round(.098*height))
    if circles is None:
        return None
    gold = cv2.inRange(cv2.cvtColor(corner, cv2.COLOR_BGR2HSV), (9, 66, 72), (35, 255, 255))
    for x, y, radius in np.rint(circles[0]).astype(int):
        if not (.912 < (left+x)/width < .97 and .86 < (top+y)/height < .934):
            continue
        r = radius//2
        if gold[y-r:y+r, x-r:x+r].mean() > 120:
            return int(left+x), int(top+y)
    return None


def dialog_button(frame, name):
    """Check the text/tick inside a button so its rectangular border alone cannot win."""
    height, width = frame.shape[:2]
    confirm = name == "xacnhan"
    left, top = (int(.20*width), int(.24*height)) if confirm else (0, 0)
    right, bottom = (int(.90*width), int(.96*height)) if confirm else (width, height)
    # Bound the search cost on high-resolution emulators.
    scale = min(1., 540/height)
    gray = cv2.cvtColor(frame[top:bottom, left:right], cv2.COLOR_BGR2GRAY)
    if scale < 1:
        gray = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    best = None
    ratios = (1., .94, 1.06, .88, 1.12, .81, 1.2, 1.3)
    for score, x, y, w, h, tile in _matches(gray, _template(name), height*scale/720, ratios):
        if score < (.78 if confirm else .65):
            continue
        i, j = round(.16*h), round((.39 if confirm else .18)*w)
        crop = np.s_[i:h-i, j:w-j]
        glyph = gray[y:y+h, x:x+w][crop]
        detail = cv2.matchTemplate(glyph, tile[crop], cv2.TM_CCOEFF_NORMED)[0, 0]
        if detail < (.78 if confirm else .60):
            continue
        cx, cy = left+round((x+w/2)/scale), top+round((y+h/2)/scale)
        if confirm and not (.3*width < cx < .8*width and .3*height < cy < .9*height):
            continue
        if best is None or score > best[0]:
            best = score, (cx, cy), round(w/scale), round(h/scale)
        if score > .92:
            break
    return best
