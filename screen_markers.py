"""Read-only detection of public TFT controls on a 960 x 540 reference grid."""
from pathlib import Path

import cv2
import numpy as np


HERE = Path(__file__).resolve().parent
with np.load(HERE / "account_markers.npz", allow_pickle=False) as _file:
    MARKERS = dict(_file)


def loading_screen(frame):
    """The blue rails of the TFT progress bar are visible at all percentages."""
    h, w = frame.shape[:2]
    if abs(w/h - 16/9) > .045:
        return False
    grid = frame if (w, h) == (960, 540) else cv2.resize(frame, (960, 540))
    strip = grid[500:522, 220:645:5].astype(np.int16)
    blue = np.mean(np.all(np.abs(strip - [164, 118, 49]) < 34, axis=2), axis=1) > .88
    dark = np.mean(np.all(np.abs(strip - [41, 28, 22]) < 22, axis=2), axis=1) > .88
    return bool(np.any(blue[:-9] & dark[1:-8] & dark[7:-2] & blue[9:]))


def account_screen(frame):
    """Only compare the public title and sign-in button, never the input fields."""
    h, w = frame.shape[:2]
    if h >= w:
        return None, None
    gray = cv2.resize(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), (960, 540))

    def match(key, region, threshold):
        left, top, right, bottom = region
        source = gray[top:bottom, left:right]
        for scale in (1, 1.015, .98, 1.04, .95):
            tpl = cv2.resize(MARKERS[key], None, fx=scale, fy=scale)
            _, score, _, (x, y) = cv2.minMaxLoc(cv2.matchTemplate(source, tpl, cv2.TM_CCOEFF_NORMED))
            if score >= threshold:
                return (round((left+x+tpl.shape[1]/2)*w/960), round((top+y+tpl.shape[0]/2)*h/540))
        return None

    if match("heading", (0, 65, 366, 181), .76) and match("brand", (0, 0, 280, 108), .75):
        return "form", None
    button = match("entry", (210, 296, 749, 443), .84)
    return ("entry", button) if button else (None, None)


def login_form_error(frame):
    """Detect Riot's purple error banner and tinted inputs on the sign-in form."""
    if frame is None:
        return False
    h, w = frame.shape[:2]
    if h >= w:
        return False
    grid = frame if (w, h) == (960, 540) else cv2.resize(frame, (960, 540))
    b, g, r = [grid[:, :, i].astype(np.int16) for i in range(3)]
    purple = (r - g > 8) & (b - g > 8)
    return bool(purple[170:235, 40:750].mean() > .08 and purple[245:315, 60:460].mean() > .35)


def menu_target(frame):
    """Map the 960×540 reference to the current frame. Only the first row is eligible."""
    h, w = frame.shape[:2]
    if abs(w/h - 16/9) > .045:
        return None, None
    gray = cv2.resize(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), (960, 540))

    def locate(key, x, y, right, bottom, threshold):
        template = MARKERS[key]
        scores = cv2.matchTemplate(gray[y:bottom, x:right], template, cv2.TM_CCOEFF_NORMED)
        _, score, _, (dx, dy) = cv2.minMaxLoc(scores)
        if score >= threshold:
            return (round((x + dx + template.shape[1]/2)*w/960),
                    round((y + dy + template.shape[0]/2)*h/540))

    if locate("settings_title", 65, 40, 228, 113, .82):
        if locate("general", 69, 111, 229, 177, .78):
            pos = locate("logout", 245, 168, 489, 225, .80)
            if pos:
                return "logout", pos
        return "menu_unknown", None
    gear = locate("lobby_gear", 830, 3, 912, 61, .78)
    return ("settings", gear) if gear else (None, None)


def reconnect_target(frame):
    """Require the disconnect heading as well as the button before rejoining."""
    h, w = frame.shape[:2]
    if abs(w/h - 16/9) > .045:
        return None
    gray = cv2.resize(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), (960, 540))
    title = cv2.matchTemplate(gray[128:189, 350:610], MARKERS["disconnected"], cv2.TM_CCOEFF_NORMED)
    if cv2.minMaxLoc(title)[1] < .84:
        return None
    button = MARKERS["reconnect"]
    score = cv2.matchTemplate(gray[235:305, 370:590], button, cv2.TM_CCOEFF_NORMED)
    _, peak, _, (x, y) = cv2.minMaxLoc(score)
    if peak >= .88:
        return (round((370 + x + button.shape[1]/2)*w/960),
                round((235 + y + button.shape[0]/2)*h/540))
    return None
