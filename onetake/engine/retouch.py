"""Retouch on the speaker's face, like CapCut's Face tools: smooth skin, dark circles, bright eyes, white teeth.

Project "retouch": {"smooth": 0-100, "dark_circles": 0-100, "eyes": 0-100, "teeth": 0-100}. Applied in the render on
the footage only (before zoom, split screens and graphics), following the face track (analyze.detect_faces), so it
stays on the face as you move. Nothing changes timing. Strengths are kept natural: 100 is noticeable, never plastic.
Speed: the soft changes (smoothing, under-eye lift, teeth) are worked out on a half-size copy of the face and added
back; only the eye sharpening runs at full size, in two small boxes.
"""
import cv2
import numpy as np

KEYS = ("smooth", "dark_circles", "eyes", "teeth")


def active(settings):
    return bool(settings) and any(float(settings.get(k, 0) or 0) > 0 for k in KEYS)


def _ellipse_mask(h, w, cx, cy, ax, ay, feather):
    m = np.zeros((h, w), np.float32)
    cv2.ellipse(m, (int(cx), int(cy)), (max(1, int(ax)), max(1, int(ay))), 0, 0, 360, 1.0, -1)
    k = max(3, int(feather) | 1)
    return cv2.GaussianBlur(m, (k, k), 0)


def apply(frame, pos, settings, W=None, H=None):
    """frame: BGR uint8 (H x W), pos: (cx, cy, size) as fractions (size = face width / frame width)."""
    if not pos or not active(settings):
        return frame
    H, W = frame.shape[:2]
    cx, cy, size = pos
    fw = size * W                       # face box width in pixels (the detector's box is square)
    if fw < 24:
        return frame
    fx, fy = cx * W, cy * H             # face centre
    top = fy - fw / 2                   # top of the face box (around the hairline)
    pad = int(fw * 0.35)
    x0, y0 = max(0, int(fx - fw / 2) - pad), max(0, int(top) - pad)
    x1, y1 = min(W, int(fx + fw / 2) + pad), min(H, int(top + fw) + pad)
    if x1 - x0 < 16 or y1 - y0 < 16:
        return frame
    s = {k: max(0.0, min(100.0, float(settings.get(k, 0) or 0))) / 100 for k in KEYS}
    roi8 = frame[y0:y1, x0:x1]
    h, w = roi8.shape[:2]
    lx, ly = fx - fw / 2 - x0, top - y0  # the face box's top-left corner inside the roi
    out = roi8.astype(np.float32)

    if s["smooth"] or s["dark_circles"] or s["teeth"]:  # soft changes: on a half-size copy, then added back
        q = 0.5
        hs, ws = max(8, int(h * q)), max(8, int(w * q))
        small8 = cv2.resize(roi8, (ws, hs), interpolation=cv2.INTER_AREA)
        small = small8.astype(np.float32)
        res = small.copy()
        sx, sy, sf = lx * q, ly * q, fw * q
        if s["smooth"]:  # edge-keeping smoothing on cheeks and forehead (beard and mouth edges stay crisp)
            sm = cv2.bilateralFilter(small8, 7, 18 + 40 * s["smooth"], 3 + 3 * s["smooth"]).astype(np.float32)
            m = _ellipse_mask(hs, ws, sx + sf * 0.5, sy + sf * 0.42, sf * 0.44, sf * 0.48, sf * 0.3)
            a = (m * 0.7 * s["smooth"])[..., None]
            res = res * (1 - a) + sm * a
        if s["dark_circles"]:  # brighten just under each eye, keeping the skin colour
            for side in (-1, 1):
                m = _ellipse_mask(hs, ws, sx + sf * (0.5 + side * 0.2), sy + sf * 0.53, sf * 0.13, sf * 0.055, sf * 0.08)
                res = res * (1 + (m * 0.22 * s["dark_circles"])[..., None])
        if s["teeth"]:  # whiten only bright, slightly yellow pixels inside the mouth area
            m = _ellipse_mask(hs, ws, sx + sf * 0.5, sy + sf * 0.80, sf * 0.2, sf * 0.09, sf * 0.06)
            lab = cv2.cvtColor(np.clip(res, 0, 255).astype(np.uint8), cv2.COLOR_BGR2LAB).astype(np.float32)
            L, A, B = lab[..., 0], lab[..., 1] - 128, lab[..., 2] - 128
            teeth = ((L > 120) & (np.abs(A) < 18) & (B > 2)).astype(np.float32)
            teeth = cv2.GaussianBlur(teeth, (3, 3), 0) * m * s["teeth"]
            lab[..., 2] = 128 + B * (1 - 0.75 * teeth)
            lab[..., 0] = np.clip(L + 12 * teeth, 0, 255)
            res = cv2.cvtColor(lab.astype(np.uint8), cv2.COLOR_LAB2BGR).astype(np.float32)
        delta = cv2.resize(res - small, (w, h), interpolation=cv2.INTER_LINEAR)
        out += delta

    if s["eyes"]:  # a little light and clarity on each eye: full size, but only in two small boxes
        for side in (-1, 1):
            ex, ey = lx + fw * (0.5 + side * 0.2), ly + fw * 0.40
            bx0, by0 = max(0, int(ex - fw * 0.16)), max(0, int(ey - fw * 0.09))
            bx1, by1 = min(w, int(ex + fw * 0.16)), min(h, int(ey + fw * 0.09))
            if bx1 - bx0 < 6 or by1 - by0 < 6:
                continue
            box = out[by0:by1, bx0:bx1]
            m = _ellipse_mask(by1 - by0, bx1 - bx0, ex - bx0, ey - by0, fw * 0.12, fw * 0.06, fw * 0.06)[..., None]
            sharp = box + (box - cv2.GaussianBlur(box, (0, 0), 2.0)) * 0.8
            out[by0:by1, bx0:bx1] = box * (1 - m * s["eyes"]) + (sharp * 1.06) * (m * s["eyes"])

    frame[y0:y1, x0:x1] = np.clip(out, 0, 255).astype(np.uint8)
    return frame


def main_track(faces):
    """One track for the person on camera: the face detector loses you for moments (turning, moving) and starts new
    tracks, so every track of a similar-sized face is merged into one, in time order."""
    det = (faces or {}).get("detected") or []
    if not det:
        return None
    main = max(det, key=lambda f: len(f.get("track", [])))["track"]
    size = sorted(x[3] for x in main)[len(main) // 2]
    pts = [x for f in det for x in f.get("track", []) if 0.6 * size <= x[3] <= 1.6 * size]
    pts.sort(key=lambda x: x[0])
    out = []
    for x in pts:  # one point per moment (two tracks can see the same frame)
        if out and abs(out[-1][0] - x[0]) < 1e-3:
            continue
        out.append(x)
    return out


def face_at(track, t):
    """Where the face is at source time t, holding through the detector's short gaps (no flicker on and off)."""
    from .analyze import face_at as _fa
    return _fa(track, t, hold=3.0, max_gap=12.0)
