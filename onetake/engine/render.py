"""The renderer: builds the finished reel (or separate layers for CapCut).
Nothing is rendered while you edit — the studio previews everything live in
the browser, and this runs only when you press "Lock in my looks"."""
import copy
import json
import subprocess
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from . import analyze, config, draw, looks, project, timeline


def _frame_times(path):
    """Sorted presentation times (s) of every video frame, from ffprobe; [] if that fails (then frame numbers are used).
    Picking frames by number drifts out of lip sync on joined phone clips (Nov 18, 2026: up to 0.43 s)."""
    try:
        out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "packet=pts_time",
                              "-of", "csv=p=0", str(path)], capture_output=True, text=True, timeout=120).stdout
        pts = sorted(float(x.strip().strip(",")) for x in out.splitlines() if x.strip().strip(",") not in ("", "N/A"))
        return pts if len(pts) > 1 else []
    except Exception:  # noqa: BLE001
        return []


BRIDGE_GAP = 0.6  # s


def bridge_cutaways(items):
    """items: [(b, (start, end), ...)] in output seconds. When one cut-away ends and the next starts less than
    BRIDGE_GAP later (a pause between two words), the first one runs on until the next begins, so the viewer never sees
    a split-second flash of the full-screen speaker between them (looked like a glitch, Nov 19 2026)."""
    items = sorted(items, key=lambda x: x[1][0])
    out = []
    for k, it in enumerate(items):
        b, (s0, e0), *rest = it
        if k + 1 < len(items):
            nxt = items[k + 1][1][0]
            if nxt - e0 < BRIDGE_GAP and nxt > s0:  # small gap: run on; overlap: hand over to the newer one
                e0 = nxt
        out.append((b, (s0, e0), *rest))
    return out


class FrameReader:
    """Random-ish access to video frames, fast when reading forwards."""

    def __init__(self, path):
        self.path = path
        self.cap = cv2.VideoCapture(str(path))
        self.fps = self.cap.get(cv2.CAP_PROP_FPS) or 30
        self.n = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        self.pos = -1
        self.frame = None
        self.pts = _frame_times(path)  # each frame's real time: joined phone clips have small gaps between clips

    def at(self, t):
        if self.pts:  # the frame on screen at time t (as a player shows it), not frame number t*fps
            import bisect
            idx = max(0, bisect.bisect_right(self.pts, t + 0.5 / self.fps) - 1)
        else:
            idx = max(0, int(round(t * self.fps)))
        if self.n:
            idx = min(idx, self.n - 1)
        if idx == self.pos and self.frame is not None:
            return self.frame
        if idx < self.pos:
            # going back: start over and read forward. Never jump with CAP_PROP_POS_FRAMES: on joined phone clips it
            # lands up to ~15 frames off (OpenCV guesses times from the frame rate), which put lips 0.5 s off the voice
            # (Nov 19 2026). Reading forward frame by frame is exact.
            self.cap.release()
            self.cap = cv2.VideoCapture(str(self.path))
            self.pos = -1
        while self.pos < idx:
            if not self.cap.grab():
                break
            self.pos += 1
        ok, fr = self.cap.retrieve()
        if ok:
            self.frame = fr
        return self.frame


BROLL_FADE = 0.25


class StillReader:
    """A photo/screenshot used as a cut-away (same interface as FrameReader)."""

    def __init__(self, path):
        im = cv2.imread(str(path), cv2.IMREAD_UNCHANGED)
        if im is not None and im.ndim == 2:
            im = cv2.cvtColor(im, cv2.COLOR_GRAY2BGR)
        elif im is not None and im.shape[2] == 4:  # see-through PNG (logo, sticker): on white, not black
            a = im[..., 3:4].astype(np.float32) / 255
            im = (im[..., :3] * a + 255 * (1 - a)).astype(np.uint8)
        self.frame = im if im is not None else np.zeros((16, 16, 3), np.uint8)

    def at(self, t):
        return self.frame


def _reader(src):
    if not src:
        return None  # a plain colour panel
    path = config.absolute(src)
    if not path.exists():  # moved to the Google Drive B-roll library: copy it back for this render
        try:
            from . import cloudlib
            cloudlib.pull([src])
        except Exception:  # noqa: BLE001
            pass
    return StillReader(path) if path.suffix.lower() in config.IMAGE_EXT else FrameReader(path)


def _broll_frame(b, rd, t_local, W, H):
    if rd is None:
        col = draw.rgba(b.get("color", "#FFFFFF"))
        return np.full((H, W, 3), (col[2], col[1], col[0]), np.uint8)
    return cover_fit(rd.at(float(b.get("clip_start", 0)) + t_local), W, H)


CLASS_RED = (14, 12, 142)  # BGR: the deep red behind "class" screens (Look F)
CLASS_WIN = (0.025, 0.035, 0.975, 0.505)  # x0, y0, x1, y1 of the window on top
CLASS_CAM = (0.03, 0.535, 0.97, 0.985)    # the speaker box underneath
_mask_cache = {}


def _feather(w, h, r):
    k = (w, h, r)
    if k not in _mask_cache:
        m = np.zeros((h, w), np.float32)
        m[r:h - r, r:w - r] = 1.0
        m = cv2.GaussianBlur(m, (0, 0), r / 2)
        _mask_cache[k] = m[..., None]
    return _mask_cache[k]


def popup_layout(speaker, media, W, H, p, t_in, color="#0E0E12"):
    """'Pop-up card': the speaker stays sharp and full-screen; the clip (cover-cropped to 16:9) pops up as a rounded card
    with a soft shadow, 90% of the width, placed by timeline.popup_geom so it never covers the face. It pops in
    (90% -> 100% over 0.15 s) and cuts out. media None = a dark card (a graphic look goes on top)."""
    cyf, chf, _ = timeline.popup_geom(p)
    k = min(1.0, max(0.0, t_in / 0.15))
    sc = 0.9 + 0.1 * (1 - (1 - k) ** 3)
    cw, ch = int(W * 0.9 * sc), int(W * 0.9 * (9 / 16) * sc)
    if media is None:
        col = draw.rgba(color)
        card = np.full((ch, cw, 3), (col[2], col[1], col[0]), np.uint8)
    else:
        card = cover_fit(media, cw, ch)
    out = speaker.copy()
    x, y = (W - cw) // 2, int(H * cyf - ch / 2)
    sh = np.zeros((H, W), np.float32)  # soft shadow
    y0s, y1s = max(0, y + 12), min(H, y + ch + 12)
    sh[y0s:y1s, max(0, x):min(W, x + cw)] = 0.45
    sh = cv2.GaussianBlur(sh, (0, 0), 16)[..., None]
    out = (out * (1 - sh)).astype(np.uint8)
    r = max(10, min(cw, ch) // 16)
    m = np.zeros((ch, cw), np.uint8)
    cv2.rectangle(m, (r, 0), (cw - r, ch), 255, -1)
    cv2.rectangle(m, (0, r), (cw, ch - r), 255, -1)
    for cx_, cy_ in ((r, r), (cw - r - 1, r), (r, ch - r - 1), (cw - r - 1, ch - r - 1)):
        cv2.circle(m, (cx_, cy_), r, 255, -1, cv2.LINE_AA)
    a = (m.astype(np.float32) / 255)[..., None]
    yy0, yy1 = max(0, y), min(H, y + ch)
    roi = out[yy0:yy1, x:x + cw]
    cpart, apart = card[yy0 - y:yy1 - y], a[yy0 - y:yy1 - y]
    out[yy0:yy1, x:x + cw] = (cpart * apart + roi * (1 - apart)).astype(np.uint8)
    return out


def blur_card_layout(speaker, media, W, H):
    """'Card' cut-away: the speaker blurred and dimmed full-screen, with the screenshot / chart / clip on a rounded card
    in the middle (media: BGR frame, or None for just the blurred backdrop under a graphic)."""
    small = cv2.resize(speaker, (W // 8, H // 8), interpolation=cv2.INTER_AREA)  # blur cheaply at 1/8 size
    out = cv2.resize(cv2.GaussianBlur(small, (0, 0), 3), (W, H), interpolation=cv2.INTER_LINEAR)
    out = cv2.convertScaleAbs(out, alpha=0.78, beta=0)
    if media is None:
        return out
    mh, mw = media.shape[:2]
    maxw, maxh = int(W * 0.88), int(H * 0.52)
    sc = min(maxw / mw, maxh / mh)
    cw, ch = max(1, int(mw * sc)), max(1, int(mh * sc))
    card = cv2.resize(media, (cw, ch), interpolation=cv2.INTER_AREA)
    x, y = (W - cw) // 2, int(H * 0.42 - ch / 2)
    sh = np.zeros((H, W), np.float32)  # soft shadow
    sh[y + 14:y + ch + 14, x:x + cw] = 0.55
    sh = cv2.GaussianBlur(sh, (0, 0), 18)[..., None]
    out = (out * (1 - sh)).astype(np.uint8)
    r = max(8, min(cw, ch) // 28)  # rounded corners
    m = np.zeros((ch, cw), np.uint8)
    cv2.rectangle(m, (r, 0), (cw - r, ch), 255, -1)
    cv2.rectangle(m, (0, r), (cw, ch - r), 255, -1)
    for cx_, cy_ in ((r, r), (cw - r - 1, r), (r, ch - r - 1), (cw - r - 1, ch - r - 1)):
        cv2.circle(m, (cx_, cy_), r, 255, -1, cv2.LINE_AA)
    a = (m.astype(np.float32) / 255)[..., None]
    roi = out[y:y + ch, x:x + cw]
    out[y:y + ch, x:x + cw] = (card * a + roi * (1 - a)).astype(np.uint8)
    return out


def class_layout(speaker, media, W, H, focus=(0.5, 0.4)):
    """Look F 'class screen': deep red page, a window on top (screenshot, screen recording or notes) and the speaker in
    a soft-edged box underneath. media: BGR frame for the window, or None (an empty page for a graphic on top)."""
    out = np.empty((H, W, 3), np.uint8)
    out[:] = CLASS_RED
    x0, y0, x1, y1 = (int(CLASS_CAM[0] * W), int(CLASS_CAM[1] * H), int(CLASS_CAM[2] * W), int(CLASS_CAM[3] * H))
    bw, bh = x1 - x0, y1 - y0
    sh, sw = speaker.shape[:2]
    sc = max(bw / sw, bh / sh) * 1.25  # a little closer than the full frame, framed on the face
    nw, nh = int(sw * sc), int(sh * sc)
    big = cv2.resize(speaker, (nw, nh), interpolation=cv2.INTER_AREA)
    cx = int(min(max(0, focus[0] * nw - bw / 2), nw - bw))
    cy = int(min(max(0, focus[1] * nh - bh * 0.42), nh - bh))
    cam = big[cy:cy + bh, cx:cx + bw].astype(np.float32)
    m = _feather(bw, bh, max(8, int(W * 0.035)))
    out[y0:y1, x0:x1] = (cam * m + out[y0:y1, x0:x1].astype(np.float32) * (1 - m)).astype(np.uint8)
    if media is not None:
        wx0, wy0, wx1, wy1 = (int(CLASS_WIN[0] * W), int(CLASS_WIN[1] * H), int(CLASS_WIN[2] * W), int(CLASS_WIN[3] * H))
        bar = int(H * 0.022)
        cv2.rectangle(out, (wx0 + 6, wy0 + 10), (wx1 + 6, wy1 + 10), (8, 6, 90), -1)  # soft drop shadow
        cv2.rectangle(out, (wx0, wy0), (wx1, wy1), (250, 250, 250), -1)
        for k, col in enumerate(((95, 95, 255), (60, 190, 255), (80, 200, 40))):  # the mac window dots
            cv2.circle(out, (wx0 + 24 + k * 26, wy0 + bar // 2 + 2), 8, col, -1, cv2.LINE_AA)
        iw, ih = wx1 - wx0 - 16, wy1 - wy0 - bar - 12
        mh, mw = media.shape[:2]
        s2 = min(iw / mw, ih / mh)
        rw, rh = max(1, int(mw * s2)), max(1, int(mh * s2))
        r = cv2.resize(media, (rw, rh), interpolation=cv2.INTER_AREA)
        ox, oy = wx0 + 8 + (iw - rw) // 2, wy0 + bar + 4 + (ih - rh) // 2
        out[oy:oy + rh, ox:ox + rw] = r
    return out


def cover_fit(fr, W, H):
    h, w = fr.shape[:2]
    if (w, h) == (W, H):
        return fr.copy()
    sc = max(W / w, H / h)
    nw, nh = int(round(w * sc)), int(round(h * sc))
    r = cv2.resize(fr, (nw, nh), interpolation=cv2.INTER_AREA)
    x, y = (nw - W) // 2, (nh - H) // 2
    return r[y:y + H, x:x + W].copy()


def apply_variant(p, v):
    """A trial-reel variant: different opening line, length and/or hook text, same look."""
    p = copy.deepcopy(p)
    order = None
    if not v:
        return p, None
    if v.get("caption_style"):
        p["caption_style"] = v["caption_style"]
    first_kept = next((l for l in project.lines(p) if not l["cut"]), None)
    hook_looks = {"typed_title", "serif_hook", "headline_slam", "jess_title", "title_card"}

    def is_hook(ov):  # the opening title: marked as the hook, or a title look sitting on the first line
        return ov.get("role") == "hook" or (first_kept is not None and ov.get("look") in hook_looks
                                            and ov.get("w0") == first_kept["w0"])
    hooks = [ov for ov in p["overlays"] if is_hook(ov)]
    if v.get("hook_text") or v.get("hook_sub") is not None:
        for ov in hooks:
            if True:
                if v.get("hook_text"):
                    ov.setdefault("params", {})["text"] = v["hook_text"]
                if v.get("hook_sub") is not None:
                    ov.setdefault("params", {})["sub"] = v["hook_sub"]
    for ov_id, params in (v.get("overlay_params") or {}).items():  # e.g. a different call to action per trial
        for ov in p["overlays"]:
            if ov.get("id") == ov_id:
                ov.setdefault("params", {}).update(params)
    ls = [l for l in project.lines(p) if not l["cut"]]
    if v.get("drop_lines"):
        for l in project.lines(p):
            if l["id"] in v["drop_lines"]:
                for i in range(l["w0"], l["w1"] + 1):
                    p["words"][i]["cut"] = True
        ls = [l for l in project.lines(p) if not l["cut"]]
    if v.get("max_len"):
        # drop lines from the back half (never the first or last line) until it fits
        keep = v.get("open_line")  # never trim away the line the trial opens with
        while len(ls) > 2 and timeline.total(project.segments(p)) > v["max_len"]:
            cands = [l for l in ls[1:-1] if l["id"] != keep]
            if not cands:
                break
            victim = cands[-1]
            for i in range(victim["w0"], victim["w1"] + 1):
                p["words"][i]["cut"] = True
            ls = [l for l in project.lines(p) if not l["cut"]]
    if v.get("open_line") is not None:
        first = next((l for l in ls if l["id"] == v["open_line"]), None)
        if first:
            order = [(first["w0"], first["w1"])] + [(l["w0"], l["w1"]) for l in ls if l["id"] != first["id"]]
            for ov in hooks:  # a cold open: the hook title opens the reel with the new first line
                ov["w0"], ov["w1"] = first["w0"], first["w1"]
    return p, order


def _has_audio(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0",
                          str(path)], capture_output=True, text=True).stdout
    return bool(out.strip())


def _audio(p, segs, T, out):
    src = str(config.absolute(p["source"]))
    parts, fl = [], []
    for k, sg in enumerate(segs):
        ln = sg["e"] - sg["s"]
        fl.append(f"[0:a]atrim={sg['s']}:{sg['e']},asetpts=PTS-STARTPTS,"
                  f"afade=t=in:d=0.012,afade=t=out:st={max(0, ln - 0.012):.3f}:d=0.012[a{k}]")
        parts.append(f"[a{k}]")
    vv = float(p.get("voice_volume", 1.0))  # the timeline's "Mute clip" sets this to 0
    # Voice clean-up: cut rumble and set a comfortable, natural level. Nov 27 2026: the user said -18 LUFS with a
    # compressor "feels like I'm yelling", so no compressor (it pushed the quiet parts up) and a gentler -20 LUFS with
    # a wide range so it keeps its natural ups and downs. Every step adds 0 ms delay (afftdn denoise was dropped: +25 ms).
    # "voice_fx": false turns it off; "voice_lufs" sets the level per reel.
    vfx = (f",highpass=f=80,loudnorm=I={float(p.get('voice_lufs', -20))}:TP=-3:LRA=15,aresample=48000"
           if p.get("voice_fx", True) else "")
    fl.append("".join(parts) + f"concat=n={len(segs)}:v=0:a=1" + vfx + (f",volume={vv}" if vv != 1.0 else "") + "[voice]")
    cmd = ["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-i", src]
    snd = p.get("sound") or {}
    mix = ["[voice]"]
    n_in = 1
    if snd.get("src") and config.absolute(snd["src"]).exists():
        cmd += ["-stream_loop", "-1", "-i", str(config.absolute(snd["src"]))]
        off = float(snd.get("offset", 0))
        fl.append(f"[{n_in}:a]atrim={off}:{off + T},asetpts=PTS-STARTPTS,volume={float(snd.get('volume', 0.12))},"
                  f"afade=t=in:d=0.3,afade=t=out:st={max(0, T - 1.5):.3f}:d=1.5[m]")
        mix.append("[m]")
        n_in += 1
    for k, b in enumerate(p.get("broll", [])):  # cut-away clips whose sound plays under the voice
        if b.get("audio") != "under" or not b.get("src"):
            continue
        path = config.absolute(b["src"])
        if path.suffix.lower() not in config.VIDEO_EXT or not _has_audio(path):
            continue
        sp = timeline.range_out(p["words"], segs, b["w0"], b["w1"])
        if not sp:
            continue
        cs = float(b.get("clip_start", 0))
        cmd += ["-i", str(path)]
        fl.append(f"[{n_in}:a]atrim={cs:.3f}:{cs + sp[1] - sp[0]:.3f},asetpts=PTS-STARTPTS,aresample=48000,volume=0.35,"
                  f"afade=t=in:d=0.15,afade=t=out:st={max(0, sp[1] - sp[0] - 0.2):.3f}:d=0.2,adelay={int(sp[0] * 1000)}:all=1[br{k}]")
        mix.append(f"[br{k}]")
        n_in += 1
    if p.get("sfx_on", True):  # sound effects, each delayed to its moment
        from . import sfx
        master = float(p.get("sfx_volume", 0.6))
        for k, (fx, t) in enumerate(sfx.times(p, segs)):
            path = config.absolute(fx["src"]) if fx.get("src") else None
            if fx.get("muted") or not path or not path.exists() or t >= T:
                continue
            cmd += ["-i", str(path)]
            ms = int(t * 1000)
            fl.append(f"[{n_in}:a]aresample=48000,volume={float(fx.get('volume', 0.4)) * master:.3f},"
                      f"adelay={ms}:all=1[fx{k}]")
            mix.append(f"[fx{k}]")
            n_in += 1
    if p.get("voiceovers"):  # lines in the user's cloned voice (engine/voice.py), at full volume, on their word
        from . import sfx
        for k, (vo, t) in enumerate(sfx.times({**p, "sfx": p["voiceovers"]}, segs)):
            path = config.absolute(vo["src"]) if vo.get("src") else None
            if vo.get("muted") or not path or not path.exists() or t >= T:
                continue
            cmd += ["-i", str(path)]
            fl.append(f"[{n_in}:a]aresample=48000,volume={float(vo.get('volume', 1.0)):.3f},adelay={int(t * 1000)}:all=1[vo{k}]")
            mix.append(f"[vo{k}]")
            n_in += 1
    if len(mix) > 1:
        fl.append("".join(mix) + f"amix=inputs={len(mix)}:normalize=0:duration=first[out]")
    else:
        fl.append("[voice]anull[out]")
    script = Path(out).with_suffix(".filter.txt")
    script.write_text(";\n".join(fl))
    cmd += ["-filter_complex_script", str(script), "-map", "[out]", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", str(out)]
    subprocess.run(cmd, check=True)
    script.unlink()


def _cover(frame, pos, cov, W, H):
    cx, cy, s = pos
    size = int(s * W * float(cov.get("scale", 1.3)) * 1.25)
    if size < 8:
        return
    X, Y = int(cx * W), int(cy * H)
    style = cov.get("style", "emoji")
    if style in ("blur", "pixelate"):
        x0, y0, x1, y1 = max(0, X - size // 2), max(0, Y - int(size * 0.6)), min(W, X + size // 2), min(H, Y + int(size * 0.6))
        if x1 <= x0 or y1 <= y0:
            return
        roi = frame[y0:y1, x0:x1]
        if style == "blur":
            k = max(3, (size // 3) | 1)
            fx = cv2.GaussianBlur(roi, (k, k), 0)
            fx = cv2.GaussianBlur(fx, (k, k), 0)
        else:
            small = cv2.resize(roi, (max(1, roi.shape[1] // 18), max(1, roi.shape[0] // 18)), interpolation=cv2.INTER_AREA)
            fx = cv2.resize(small, (roi.shape[1], roi.shape[0]), interpolation=cv2.INTER_NEAREST)
        mask = np.zeros(roi.shape[:2], np.uint8)
        cv2.ellipse(mask, (roi.shape[1] // 2, roi.shape[0] // 2), (roi.shape[1] // 2, roi.shape[0] // 2), 0, 0, 360, 255, -1)
        mask = cv2.GaussianBlur(mask, (21, 21), 0)[:, :, None] / 255.0
        frame[y0:y1, x0:x1] = (fx * mask + roi * (1 - mask)).astype(np.uint8)
    else:
        kind, ref = ("emoji", cov.get("emoji", "1f60a")) if style == "emoji" else ("image", str(config.absolute(cov["image"])))
        base = draw.emoji(ref) if kind == "emoji" else draw.load_image(ref)
        if base is None:
            return
        r = size / max(base.size)
        draw.blend(frame, draw.resized(kind, ref, base.width * r, base.height * r), X, Y)


def _overlay_img(ov, t_local, dur, W, H):
    kind = ov["kind"]
    if kind == "look":
        img = looks.frame(ov["look"], ov.get("params", {}), t_local, dur, W, H)
        if img is None:
            return None
        sc = float(ov.get("scale", 1.0))
    else:
        if kind == "emoji":
            img = draw.emoji(ov["emoji"])
        else:
            img = draw.media_image(str(config.absolute(ov["src"])), t_local)
        if img is None:
            return None
        sc = float(ov.get("scale", 0.5)) * W / img.width
        if kind == "emoji" or draw.load_image(str(config.absolute(ov["src"]))) is not None:  # static: cache
            ref = ov["emoji"] if kind == "emoji" else str(config.absolute(ov["src"]))
            return draw.resized("emoji" if kind == "emoji" else "image", ref, img.width * sc, img.height * sc)
    if abs(sc - 1.0) > 0.01:
        img = img.resize((max(1, int(img.width * sc)), max(1, int(img.height * sc))), Image.LANCZOS)
    return img


def watermark(W):
    """'Made with One Take' in small white type on a soft dark pill (the free edition's renders)."""
    from PIL import Image, ImageDraw, ImageFont
    f = ImageFont.truetype(str(config.FONTS / "Montserrat_700Bold.ttf"), max(18, W // 40))
    text = f"made with {config.edition()['name']}"
    w = int(f.getlength(text)) + 36
    h = int(f.size * 1.7)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=h // 2, fill=(0, 0, 0, 110))
    d.text((w / 2, h / 2), text, font=f, fill=(255, 255, 255, 220), anchor="mm")
    return img


def blend_onto_rgba(layer, img, cx, cy):
    """'over' compositing onto a transparent BGRA layer."""
    H, W = layer.shape[:2]
    w, h = img.size
    x0, y0 = int(round(cx - w / 2)), int(round(cy - h / 2))
    fx0, fy0, fx1, fy1 = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    if fx1 <= fx0 or fy1 <= fy0:
        return
    a = np.asarray(img)[fy0 - y0:fy1 - y0, fx0 - x0:fx1 - x0].astype(np.float32)
    sa = a[:, :, 3:4] / 255.0
    src = a[:, :, 2::-1]
    dst = layer[fy0:fy1, fx0:fx1].astype(np.float32)
    da = dst[:, :, 3:4] / 255.0
    oa = sa + da * (1 - sa)
    rgb = (src * sa + dst[:, :, :3] * da * (1 - sa)) / np.maximum(oa, 1e-6)
    layer[fy0:fy1, fx0:fx1, :3] = rgb.astype(np.uint8)
    layer[fy0:fy1, fx0:fx1, 3:4] = (oa * 255).astype(np.uint8)


class Composer:
    """Builds output frames for one edit. Used by render() and by `engine still`."""

    def __init__(self, name, variant=None, layer="full", p=None):
        s = config.settings()
        self.W, self.H, self.fps = s["width"], s["height"], s["fps"]
        p = p or project.load(name)
        p, order = apply_variant(p, variant)
        self.p, self.layer = p, layer
        self.words = words = p["words"]
        self.segs = segs = project.segments(p, order=order)
        if not segs:
            raise RuntimeError("Everything is cut — nothing to render.")
        self.T = timeline.total(segs)
        styles = {c["id"]: c for c in project.caption_styles()}
        self.style = dict(styles.get(p.get("caption_style")) or next(iter(styles.values())))
        if p.get("caption_y") is not None:  # per-reel caption height override
            self.style["y"] = float(p["caption_y"])
        self.groups = timeline.caption_groups(words, segs, self.style) if p.get("captions", True) else []
        self.ovs = []
        for ov in p.get("overlays", []):
            sp = timeline.overlay_span(p, words, segs, ov)
            if sp:  # word cues inside the look ({"w": i}) become seconds from its start
                self.ovs.append((timeline.with_cues(ov, words, segs, sp[0]), sp))
        from . import fx as _fx
        self.fx = _fx.spans(p, words, segs) if layer in ("full", "base") else []
        self.brolls = []
        for b in p.get("broll", []):
            sp = timeline.range_out(words, segs, b["w0"], b["w1"])
            if sp:
                self.brolls.append((b, sp, _reader(b.get("src"))))
        self.brolls = bridge_cutaways(self.brolls)
        self.tracks = {f["id"]: f["track"] for f in p.get("faces", {}).get("detected", [])}
        self.covers = [c for c in p.get("faces", {}).get("covers", []) if c.get("face") in self.tracks]
        self.src = FrameReader(config.absolute(p["source"]))
        bc = p.get("burned_captions") or {}
        self.burn_band = (bc.get("band") or [0.0, 1.0]) if bc.get("remove") else None
        self.burn_state = {}
        fid = p.get("filter") or "none"
        self.filter = next((x for x in json.loads((config.LOOKBOOK / "filters.json").read_text()) if x["id"] == fid), None) \
            if (config.LOOKBOOK / "filters.json").exists() else None
        self.filter = draw.combined_filter(self.filter, p.get("adjust"))  # the Adjust sliders on top
        self.transparent = layer in ("captions", "graphics")
        self.cap_cache = {}

    def frame(self, t):
        W, H, layer, words, segs, style = self.W, self.H, self.layer, self.words, self.segs, self.style
        if self.transparent:
            frame = np.zeros((H, W, 4), np.uint8)
            put = lambda img, x, y: blend_onto_rgba(frame, img, x, y)
        else:
            sg, ts = timeline.out_to_src(segs, t)
            br = next(((b, sp, rd) for b, sp, rd in self.brolls if sp[0] <= t < sp[1]), None)
            split = bool(br and br[0].get("layout") == "split")
            if br and br[0].get("layout") == "class":  # Look F: red page, window on top, speaker below
                b, sp, rd = br
                media = rd.at(float(b.get("clip_start", 0)) + t - sp[0]) if (b.get("src") and rd is not None) else None
                frame = class_layout(self.speaker(ts, t), media, W, H, timeline.focus(self.p))
            elif br and br[0].get("layout") == "popup":  # you stay full-screen, the clip pops up as a card
                b, sp, rd = br
                media = rd.at(float(b.get("clip_start", 0)) + t - sp[0]) if (b.get("src") and rd is not None) else None
                if media is not None:
                    media = draw.apply_filter(media, self.filter)
                frame = popup_layout(self.speaker(ts, t), media, W, H, self.p, t - sp[0], b.get("color") or "#0E0E12")
            elif br and br[0].get("layout") == "card":  # screenshot/chart/clip on a card over you, blurred
                b, sp, rd = br
                media = rd.at(float(b.get("clip_start", 0)) + t - sp[0]) if (b.get("src") and rd is not None) else None
                frame = blur_card_layout(self.speaker(ts, t), media, W, H)
            elif br and not split:
                b, sp, rd = br
                frame = draw.apply_filter(_broll_frame(b, rd, t - sp[0], W, H), self.filter)
                if b.get("trans") == "fade":  # "Comes in: Fade" — cross-dissolve with the speaker
                    k = min(1.0, (t - sp[0]) / BROLL_FADE, (sp[1] - t) / BROLL_FADE)
                    if k < 1.0:
                        frame = cv2.addWeighted(frame, k, self.speaker(ts, t), 1 - k, 0)
            else:
                frame = self.speaker(ts, t)
                if split:  # top half: the clip/graphic, bottom half: the speaker (eyes kept in view)
                    b, sp, rd = br
                    top = draw.apply_filter(_broll_frame(b, rd, t - sp[0], W, H // 2), self.filter)
                    if b.get("trans") == "fade":
                        k = min(1.0, (t - sp[0]) / BROLL_FADE, (sp[1] - t) / BROLL_FADE)
                        if k < 1.0:
                            top = cv2.addWeighted(top, k, frame[:H // 2], 1 - k, 0)
                    # keep the eyes ~40% down the bottom half
                    y0 = int(min(max(0, timeline.focus(self.p)[1] * H - 0.4 * (H // 2)), H - (H - H // 2)))
                    bottom = frame[y0:y0 + (H - H // 2)].copy()
                    frame = np.vstack([top, bottom])
            if self.fx:  # transitions / camera moves on a word (whip, zoom, shake, glitch, light leak)
                from . import fx as _fx
                for f, a, b in self.fx:
                    if a <= t < b and f["kind"] not in ("flash", "drip"):
                        frame = _fx.footage(frame, f, (t - a) / (b - a), int(round(t * self.fps)))
            dim = max((float(ov.get("dim", 0)) for ov, (a, b) in self.ovs if a <= t < b), default=0.0)
            if dim > 0:  # receipt stacks: darken the background so the cards read
                frame = (frame * (1 - min(0.8, dim))).astype(np.uint8)
            put = lambda img, x, y: draw.blend(frame, img, x, y)
        if layer in ("full", "graphics"):
            for ov, (a, b) in self.ovs:
                if a <= t < b:
                    img = _overlay_img(ov, t - a, b - a, W, H)
                    if img is None:
                        continue
                    st = draw.overlay_state(ov, t, a, b)
                    ps = draw.push_scale(ov, t, a, b)
                    if ps != 1.0:
                        st = dict(st, scale=st["scale"] * ps)
                    img = draw.transform(img, st)
                    put(img, (float(ov.get("x", 0.5)) + st["dx"]) * W, (float(ov.get("y", 0.5)) + st["dy"]) * H)
        if layer in ("full", "captions"):
            g = next((g for g in self.groups if g["start"] <= t < g["end"]), None)
            if g:
                gi = self.groups.index(g)
                active = g["w"][0]
                for i in g["w"]:
                    wo = timeline.word_out(words, segs, i)
                    if wo and wo[0] <= t:
                        active = i
                t_in = t - g["start"]
                pop = bool(style.get("pop"))
                chars = None
                if style.get("type_cps"):  # typewriter captions (Look F)
                    total = sum(len(words[i]["t"]) + 1 for i in g["w"])
                    chars = int(t_in * float(style["type_cps"]))
                    chars = None if chars >= total else chars
                key = (gi, active, min(5, int(t_in * self.fps)) if pop else 0, chars)
                if key not in self.cap_cache:
                    if len(self.cap_cache) > 40:  # each is a full-width image: keep the cache small
                        self.cap_cache.clear()
                    self.cap_cache[key] = draw.caption_image(words, g, active, style, W, t_in if pop else None, chars)
                in_split = any(b.get("layout") == "split" and sp[0] <= t < sp[1] for b, sp, _ in self.brolls)
                in_class = any(b.get("layout") == "class" and sp[0] <= t < sp[1] for b, sp, _ in self.brolls)
                in_popup = any(b.get("layout") == "popup" and sp[0] <= t < sp[1] for b, sp, _ in self.brolls)
                cy = 0.52 if in_class else 0.5 if in_split else timeline.popup_geom(self.p)[2] if in_popup \
                    else style.get("y", 0.7)  # split screen: caption sits on the seam; pop-up card: out of its way
                cap = self.cap_cache[key]
                fade = float(style.get("fade") or 0)
                if fade and t_in < fade:  # word swap as a 2-frame cross-dissolve, like the notebook style
                    k = t_in / fade
                    prev = self.groups[gi - 1] if gi else None
                    if prev and g["start"] - prev["end"] < 0.05:
                        pkey = ("fadeout", gi - 1)
                        if pkey not in self.cap_cache:
                            self.cap_cache[pkey] = draw.caption_image(words, prev, prev["w"][-1], style, W, None)
                        put(draw.transform(self.cap_cache[pkey], {"scale": 1, "rot": 0, "alpha": 1 - k, "dx": 0, "dy": 0}),
                            float(style.get("x", 0.5)) * W, cy * H)
                    cap = draw.transform(cap, {"scale": 1, "rot": 0, "alpha": k, "dx": 0, "dy": 0})
                put(cap, float(style.get("x", 0.5)) * W, cy * H)
        for f, a, b in getattr(self, "fx", []):  # a white flash covers the graphics too
            if f["kind"] in ("flash", "drip") and a <= t < b:
                from . import fx as _fx
                frame = _fx.over_everything(frame, f, (t - a) / (b - a))
        if config.lite() and not self.transparent:  # free edition: a small mark that points people to One Take
            if getattr(self, "_mark", None) is None:
                self._mark = watermark(W)
            put(self._mark, W * 0.5, H * 0.062)
        return frame

    def speaker(self, ts, t):
        """The talking-head frame at source time ts: old captions painted out, faces covered, camera zoom."""
        W, H = self.W, self.H
        frame = cover_fit(self.src.at(ts), W, H)
        if self.burn_band:  # paint out captions that were already in the video
            analyze.remove_burned_text(frame, self.burn_band, state=self.burn_state)
        frame = draw.clarity(frame, self.p.get("clarity"))  # denoise + sharpen the footage (project "clarity")
        frame = draw.apply_filter(frame, self.filter)  # color filter on footage only, not covers or graphics
        for c in self.covers:
            pos = analyze.face_at(self.tracks[c["face"]], ts)
            if pos:
                _cover(frame, pos, c, W, H)
        z = timeline.camera_zoom(self.p, self.words, self.segs, t)
        if z > 1.001:
            cw, ch = W / z, H / z
            ax, ay = timeline.focus(self.p)
            x0 = min(max(0, ax * W - cw * ax), W - cw)
            y0 = min(max(0, ay * H - ch * ay), H - ch)
            frame = cv2.resize(frame[int(y0):int(y0 + ch), int(x0):int(x0 + cw)], (W, H), interpolation=cv2.INTER_LINEAR)
        return frame


_ENC = None


def _prores_alpha():
    """Transparent ProRes 4444 for CapCut. Uses the Mac's hardware encoder when ffmpeg has it."""
    global _ENC
    if _ENC is None:
        encs = subprocess.run(["ffmpeg", "-hide_banner", "-encoders"], capture_output=True, text=True).stdout
        _ENC = "prores_videotoolbox" if "prores_videotoolbox" in encs else "prores_ks"
    if _ENC == "prores_videotoolbox":
        return ["-c:v", "prores_videotoolbox", "-profile:v", "4444", "-pix_fmt", "bgra"]
    return ["-c:v", "prores_ks", "-profile:v", "4444", "-pix_fmt", "yuva444p10le", "-vendor", "apl0"]


def still(name, t, out):
    c = Composer(name)
    fr = c.frame(min(t, c.T - 0.01))
    cv2.imwrite(str(out), fr)
    return out


def render(name, out=None, variant=None, layer="full", progress=None, p=None):
    """layer: full | base (video, no graphics) | captions | graphics (transparent .mov)"""
    c = Composer(name, variant, layer, p)
    W, H, fps = c.W, c.H, c.fps
    N = int(c.T * fps)
    out = Path(out or project.pdir(name) / "exports" / ("reel.mp4" if not c.transparent else f"{layer}.mov"))
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp_audio = out.with_name(out.stem + "_audio.m4a")
    if not c.transparent:
        _audio(c.p, c.segs, c.T, tmp_audio)
        enc = ["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
               "-r", str(fps), "-i", "-", "-i", str(tmp_audio), "-map", "0:v", "-map", "1:a",
               "-vf", config.RGB_TO_BT709, "-c:v", "libx264", *config.x264_player_safe(),
               # the final reel: high quality (Instagram re-compresses it, so give it a clean 1080p to start from)
               "-preset", "veryfast" if config.fast() else "medium", "-crf", str(config.settings().get("render_crf", 15)),
               "-tune", "film",
               "-pix_fmt", "yuv420p", *config.BT709_TAGS, "-c:a", "copy", "-shortest", "-movflags", "+faststart", str(out)]
    else:
        enc = ["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}",
               "-r", str(fps), "-i", "-"] + _prores_alpha() + [str(out)]
    proc = subprocess.Popen(enc, stdin=subprocess.PIPE)
    try:
        for n in range(N):
            proc.stdin.write(c.frame(n / fps).tobytes())
            if n % 300 == 299:  # hand freed memory back now and then (renders run inside the studio)
                looks._trim_memory()
            if progress and n % 15 == 0:
                progress(n / N)
    finally:
        proc.stdin.close()
        proc.wait()
        if tmp_audio.exists():
            tmp_audio.unlink()
    if proc.returncode != 0:
        global _ENC
        if c.transparent and _ENC == "prores_videotoolbox":  # hardware encoder refused: fall back
            _ENC = "prores_ks"
            return render(name, out, variant, layer, progress, p)
        raise RuntimeError("ffmpeg failed while encoding")
    speed = float(c.p.get("speed") or 1.0)
    if abs(speed - 1.0) > 1e-3:  # play the whole reel faster (pitch kept)
        tmp = out.with_name(out.stem + "_speed" + out.suffix)
        cmd = ["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-i", str(out), "-filter:v", f"setpts=PTS/{speed}"]
        if c.transparent:
            cmd += _prores_alpha()
        else:
            cmd += ["-filter:a", f"atempo={speed}", "-c:v", "libx264", *config.x264_player_safe(), "-preset", "veryfast" if config.fast() else "fast", "-crf", "19", "-pix_fmt", "yuv420p",
                    *config.BT709_TAGS, "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart"]
        subprocess.run(cmd + [str(tmp)], check=True)
        tmp.replace(out)
    if progress:
        progress(1.0)
    return out


def sync_check(name, out=None, points=6):
    """After a render: does the picture match the footage at the moment the voice plays? Compares the finished video
    with the source (ffmpeg -ss, exact by timestamp) at a few full-screen moments. Returns
    {"ok": bool, "worst_frames": n, "checked": k}. ok = no point more than 2 frames off (1 frame = 1/30 s)."""
    import subprocess as sp_
    p = project.load(name)
    c = Composer(name, p=p)
    out = str(out or project.pdir(name) / "exports" / "reel.mp4")
    src = str(config.absolute(p["source"]))

    def grab(f, t):
        raw = sp_.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-ss", f"{t:.3f}", "-i", f, "-frames:v", "1",
                       "-vf", "scale=108:192", "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True).stdout
        return np.frombuffer(raw, np.uint8).reshape(192, 108).astype(np.float32) if len(raw) == 108 * 192 else None

    cands = []
    t = 1.0
    while t < c.T - 0.5:
        # skip cut-aways and zoomed moments (push-in / punch-ins): a zoomed frame can't be compared with the footage
        zoomed = abs(timeline.camera_zoom(c.p, c.words, c.segs, t) - 1.0) > 0.002
        if not zoomed and not any(sp[0] - 0.1 <= t < sp[1] + 0.1 for _, sp, _ in c.brolls):
            sg = [s for s in c.segs if s["o"] <= t][-1]
            ts = sg["s"] + (t - sg["o"])
            # skip the first 0.15 s after a cut: a sample right on a cut can land on the frame before it and read as
            # "7 frames off" (Nov 26 2026: a false alarm on a reel that was in sync everywhere else)
            if ts < sg["e"] - 0.1 and t - sg["o"] >= 0.15:
                cands.append((t, ts))
        t += 0.5
    step = max(1, len(cands) // points) if cands else 1
    worst, n = 0, 0
    for t, ts in cands[::step][:points]:
        r = grab(out, t)
        if r is None:
            continue
        best = None
        for k in range(-6, 7):
            f = grab(src, ts + k / 30)
            if f is None:
                continue
            e = float(np.mean(np.abs(r[115:] - f[115:])))  # the speaker's lower body: graphics sit higher up
            if best is None or e < best[0]:
                best = (e, k)
        if best and best[0] < 12:
            worst = max(worst, abs(best[1]))
            n += 1
    voice = voice_check(src, out, c.segs)
    voice_ok = voice.pop("ok", True)  # (Nov 28 2026 fix: voice's own "ok" used to overwrite the picture result)
    return {"ok": worst <= 2 and voice_ok, "worst_frames": worst, "checked": n, **voice}


def voice_check(src, out, segs, points=6):
    """The SOUND half of the lip-sync check (added Nov 26 2026, after a reel was reported out of sync with an echo and
    the picture-only check couldn't say whether the file was at fault). Inside unbroken stretches of the edit (never
    across a cut, which would look like a 'second voice'), the render's voice must line up with the footage's voice
    (voice_ms ~0) and must not contain a second, delayed copy of it (echo)."""
    import subprocess as sp_

    def pcm(f, t, d):
        raw = sp_.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-ss", f"{t:.3f}", "-t", f"{d:.3f}", "-i", f, "-vn",
                       "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True).stdout
        x = np.frombuffer(raw, np.int16).astype(np.float32)
        return x - x.mean() if len(x) else x

    wins = []
    for sg in segs:
        ln = sg["e"] - sg["s"]
        for k in range(int((ln - 0.4) // 1.6)):  # 1.4 s windows, 0.2 s away from both cuts
            wins.append((sg["o"] + 0.2 + k * 1.6, sg["s"] + 0.2 + k * 1.6))
    if not wins:
        return {"voice_ms": 0, "echo": False, "voice_checked": 0}
    step = max(1, len(wins) // points)
    worst_ms, echo, n = 0, False, 0
    for o, s in wins[::step][:points]:
        r, x = pcm(out, o, 1.4), pcm(src, s - 0.3, 2.0)
        if len(r) < 16000 or len(x) <= len(r) or float(np.abs(r).mean()) < 50:  # silence: nothing to compare
            continue
        cc = np.correlate(x, r, "valid")
        if cc.max() <= 0:
            continue
        cc = cc / cc.max()
        pk = int(np.argmax(cc))
        lags = (np.arange(len(cc)) - pk) / 16000
        far = np.abs(lags) > 0.04
        worst_ms = max(worst_ms, abs(round((pk / 16000 - 0.3) * 1000)))
        if far.any() and cc[far].max() > 0.5:
            echo = True
        n += 1
    return {"voice_ms": worst_ms, "echo": echo, "voice_checked": n, "ok": worst_ms <= 67 and not echo}


def join_check(name, log=print):
    """After an import: for each original clip, is its picture where its sound is in the joined footage? Catches a join
    that slides the voice off the lips (phone clips' sound runs a little longer than their picture). Stored in
    project["join_sync"]; anything over 2 frames is reported so it's fixed BEFORE editing, not after rendering."""
    import subprocess as sp_
    p = project.load(name)
    d = project.pdir(name)
    src = str(config.absolute(p["source"]))

    def gray(f, t):
        raw = sp_.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-ss", f"{t:.3f}", "-i", str(f), "-frames:v", "1", "-vf",
                       "scale=72:128", "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True).stdout
        return np.frombuffer(raw, np.uint8).astype(np.float32) if len(raw) == 72 * 128 else None

    def pcm(f, t, dur):
        raw = sp_.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-ss", f"{t:.3f}", "-t", f"{dur:.3f}", "-i", str(f), "-vn",
                       "-ac", "1", "-ar", "8000", "-f", "s16le", "-"], capture_output=True).stdout
        x = np.frombuffer(raw, np.int16).astype(np.float32)
        return x - x.mean() if len(x) else x

    def vdur(f):
        out = sp_.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=duration", "-of",
                       "csv=p=0", str(f)], capture_output=True, text=True).stdout
        return float(out.split(",")[0].strip() or 0)

    # Find each clip in the joined footage by its SOUND first, searching widely (clip lengths only give a rough start:
    # phone clips' sound runs a little longer than their picture, so after several clips the estimate drifts by more
    # than half a second, Nov 30 2026), then look for its picture right there.
    res, start, worst = [], 0.0, 0.0
    for f in sorted((d / "raw").glob("*")):
        if f.suffix.lower() not in config.VIDEO_EXT:
            continue
        ln = vdur(f)
        probe = min(4.0, ln / 2)
        a = pcm(f, probe, 2.0)
        if len(a) == 0 or float(np.abs(a).mean()) < 50:
            start += ln
            continue
        b = pcm(src, max(0.0, start + probe - 3.0), 2.0 + 6.0)
        if len(b) <= len(a):
            start += ln
            continue
        lag = int(np.argmax(np.correlate(b, a, "valid"))) / 8000.0
        snd = max(0.0, start + probe - 3.0) + lag           # where this moment's sound is in the joined footage
        ref, best = gray(f, probe), None
        for k in range(-15, 16):
            g = gray(src, snd + k / 30)
            if ref is None or g is None:
                continue
            e = float(np.mean(np.abs(g - ref)))
            if best is None or e < best[0]:
                best = (e, k)
        if best:
            off = float(best[1])                             # + = picture late vs voice, in frames
            res.append({"clip": f.name, "frames": round(off, 1)})
            worst = max(worst, abs(off))
        start = snd - probe + ln                             # carry the real position forward
    out = {"ok": worst <= 2, "worst_frames": round(worst, 1), "clips": res}
    project.update(name, lambda q: q.__setitem__("join_sync", out))
    log(f"  lip-sync check of the joined clips: {'✓ in sync' if out['ok'] else '⚠ OFF'} (worst {out['worst_frames']} frames)")
    return out
