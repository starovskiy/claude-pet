"""Spider-Man desktop pet: walks slowly back and forth along the bottom of the desktop.

Every 20 s he stops, faces you and pulls the Claude Code usage-limit panel
towards himself with webs (3 s), then the panel disappears.

Controls: drag with left mouse button, double-click = jump (web-swing pose),
right-click = menu (Quit). Limit data comes from statusline.py -> usage.json.

Run: double-click the shortcut or `pythonw claude_pet.pyw`.
Preview frames: `python claude_pet.pyw --preview`
"""
import ctypes
import json
import math
import os
import random
import sys
import time
import tkinter as tk
from ctypes import wintypes

from PIL import Image, ImageChops, ImageDraw, ImageOps, ImageTk

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    pass


def work_area():
    r = wintypes.RECT()
    ctypes.windll.user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(r), 0)  # SPI_GETWORKAREA
    return r.left, r.top, r.right, r.bottom


# ---------------------------------------------------------------- constants
W, H = 150, 152
LABEL_H = 46                      # top strip reserved for the usage panel
FW, FH = W, H - LABEL_H           # figure box (150 x 106: extra headroom for the Santa hat)
GROUND = FH - 3
KEY = "#010203"                   # transparent colour
INK = "#1a1a1a"
_BASE = os.path.dirname(sys.executable) if getattr(sys, "frozen", False) else os.path.dirname(os.path.abspath(__file__))
USAGE = os.path.join(_BASE, "usage.json")
SPEED = 3                         # px per tick (slow)
TICK = 50                         # ms
NFRAMES = 12                      # walk cycle frames (one frame per 2 ticks)
SHOW_EVERY = 20.0                 # seconds between limit pulls
PULL_SECS = 3.0                   # how long the panel is shown
NPULL = 8                         # frames of the pulling animation

SS = 4                            # supersampling factor
C_RED = (200, 18, 44, 255)
C_BLUE = (22, 56, 146, 255)
C_INK = (20, 20, 24, 255)
C_WEB = (95, 6, 20, 255)
C_WHITE = (250, 250, 250, 255)
L1, L2, TORSO = 18.0, 18.0, 27.0


def _dark(c, k):
    return (int(c[0] * k), int(c[1] * k), int(c[2] * k), 255)


# ---------------------------------------------------------------- drawing helpers
class Ctx:
    """Supersampled drawing surface with a mask of the red (web-patterned) areas."""

    def __init__(self):
        self.size = (FW * SS, FH * SS)
        self.im = Image.new("RGBA", self.size, (0, 0, 0, 0))
        self.red = Image.new("L", self.size, 0)
        self.headm = Image.new("L", self.size, 0)
        self.d = ImageDraw.Draw(self.im)
        self.md = ImageDraw.Draw(self.red)
        self.hd = ImageDraw.Draw(self.headm)
        self.heads = []

    def sc(self, p):
        return (p[0] * SS, p[1] * SS)

    def seg(self, dr, p, q, w, fill):
        dr.line([self.sc(p), self.sc(q)], fill=fill, width=max(1, int(w * SS)))
        r = w * SS / 2
        for x, y in (self.sc(p), self.sc(q)):
            dr.ellipse((x - r, y - r, x + r, y + r), fill=fill)

    def limb(self, pts, widths, col, red=False):
        for (p, q), w in zip(zip(pts, pts[1:]), widths):
            self.seg(self.d, p, q, w + 1.8, C_INK)
        for (p, q), w in zip(zip(pts, pts[1:]), widths):
            self.seg(self.d, p, q, w, col)
            if red:
                self.seg(self.md, p, q, w, 255)

    def hand(self, hn, col):
        r = 3.1 * SS
        x, y = self.sc(hn)
        self.d.ellipse((x - r - 4, y - r - 4, x + r + 4, y + r + 4), fill=C_INK)
        self.d.ellipse((x - r, y - r, x + r, y + r), fill=col)
        self.md.ellipse((x - r, y - r, x + r, y + r), fill=255)

    def head(self, hc, rx, ry):
        box = ((hc[0] - rx) * SS, (hc[1] - ry) * SS, (hc[0] + rx) * SS, (hc[1] + ry) * SS)
        pad = 1.0 * SS
        self.d.ellipse((box[0] - pad, box[1] - pad, box[2] + pad, box[3] + pad), fill=C_INK)
        self.d.ellipse(box, fill=C_RED)
        self.hd.ellipse(box, fill=255)
        self.heads.append(hc)

    def hat(self, hc, u, pr, rx, ry, droop):
        """Santa hat on the head. u = 'up' unit vector of the head, pr = across, droop = sideways tip offset."""
        d, sc = self.d, self.sc

        def pt(a, b):                      # a along u from head centre, b along pr
            return (hc[0] + u[0] * a + pr[0] * b, hc[1] + u[1] * a + pr[1] * b)

        hw = rx * 1.08
        base = ry * 0.50
        top = base + 2.0
        tip = pt(top + 11.0, droop)
        c0, c1 = pt(top, -hw * 0.92), pt(top, hw * 0.92)
        ctl = pt(top + 12.0, droop * 0.25)
        cone = [c0]
        for k in range(1, 12):
            t = k / 12
            cone.append(((1 - t) ** 2 * c0[0] + 2 * (1 - t) * t * ctl[0] + t * t * tip[0],
                         (1 - t) ** 2 * c0[1] + 2 * (1 - t) * t * ctl[1] + t * t * tip[1]))
        cone.append(tip)
        back = []
        for k in range(11, 0, -1):
            t = k / 12
            back.append(((1 - t) ** 2 * c1[0] + 2 * (1 - t) * t * ctl[0] + t * t * tip[0],
                         (1 - t) ** 2 * c1[1] + 2 * (1 - t) * t * ctl[1] + t * t * tip[1]))
        poly = [sc(q) for q in cone + [tip] + back[::-1] + [c1]]
        d.polygon(poly, fill=(226, 36, 48, 255), outline=C_INK, width=int(1.2 * SS))
        band = [sc(pt(base - 1.8, -hw)), sc(pt(base - 1.8, hw)), sc(pt(top + 1.0, hw)), sc(pt(top + 1.0, -hw))]
        d.polygon(band, fill=C_WHITE, outline=C_INK, width=int(1.2 * SS))
        r = 3.4 * SS
        x, y = sc(pt(top + 11.0 - 1.5, droop))
        d.ellipse((x - r, y - r, x + r, y + r), fill=C_WHITE, outline=C_INK, width=int(1.2 * SS))

    def finish(self):
        """Overlay web patterns and return the RGB image on the transparent key colour."""
        size, im = self.size, self.im
        hatch = Image.new("L", size, 0)
        hh = ImageDraw.Draw(hatch)
        step = 6 * SS
        for o in range(-size[1], size[0] + size[1], step):
            hh.line([(o, 0), (o + size[1], size[1])], fill=255, width=SS)
            hh.line([(o, size[1]), (o + size[1], 0)], fill=255, width=SS)
        body_web = ImageChops.multiply(hatch, self.red)
        im.paste(Image.new("RGBA", size, C_WEB), mask=body_web.point(lambda v: int(v * 0.55)))
        rad = Image.new("L", size, 0)
        rd = ImageDraw.Draw(rad)
        for hc in self.heads:
            cx, cy = hc[0] * SS, hc[1] * SS
            for ang in range(0, 360, 30):
                a = math.radians(ang)
                rd.line([(cx, cy), (cx + 14 * SS * math.cos(a), cy + 16 * SS * math.sin(a))], fill=255, width=SS)
            for rr in (3.2, 6.0, 8.8):
                rd.ellipse((cx - rr * SS, cy - rr * 1.2 * SS, cx + rr * SS, cy + rr * 1.2 * SS), outline=255, width=SS)
        head_web = ImageChops.multiply(rad, self.headm)
        im.paste(Image.new("RGBA", size, C_WEB), mask=head_web.point(lambda v: int(v * 0.8)))

    def output(self):
        bg = Image.new("RGBA", self.size, (1, 2, 3, 255))
        bg.alpha_composite(self.im)
        return bg.resize((FW, FH), Image.LANCZOS).convert("RGB")


# ---------------------------------------------------------------- side view (walking)
def render(pose, blink=False):
    """One figure facing right. Returns (RGB image, near-hand position)."""
    c = Ctx()
    d, md, sc = c.d, c.md, c.sc

    def leg_pts(hip, a, k):
        kn = (hip[0] + L1 * math.sin(a), hip[1] + L1 * math.cos(a))
        b = a - k
        ft = (kn[0] + L2 * math.sin(b), kn[1] + L2 * math.cos(b))
        return kn, ft

    def arm_pts(sh, b, f, la=13.0, lb=13.0):
        el = (sh[0] + la * math.sin(b), sh[1] + la * math.cos(b))
        cc = b + f
        return el, (el[0] + lb * math.sin(cc), el[1] + lb * math.cos(cc))

    lean = pose["lean"]
    legs = [pose["leg_far"], pose["leg_near"]]
    if pose.get("air"):
        hip = (FW / 2 - 4, 62.0)
    else:
        lowest = 0
        for a, k in legs:
            lowest = max(lowest, leg_pts((0, 0), a, k)[1][1])
        hip = (FW / 2 - 4, GROUND - 2.5 - lowest)
    u = (math.sin(lean), -math.cos(lean))
    pr = (math.cos(lean), math.sin(lean))
    neck = (hip[0] + u[0] * TORSO, hip[1] + u[1] * TORSO)
    sh = (hip[0] + u[0] * TORSO * 0.86, hip[1] + u[1] * TORSO * 0.86)
    hc = (neck[0] + u[0] * 9 + 1.5, neck[1] + u[1] * 9)

    def along(t, w):
        base = (hip[0] + u[0] * TORSO * t, hip[1] + u[1] * TORSO * t)
        return ((base[0] - pr[0] * w, base[1] - pr[1] * w), (base[0] + pr[0] * w, base[1] + pr[1] * w))

    def draw_leg(a, k, shade):
        kn, ft = leg_pts(hip, a, k)
        c.limb([hip, kn, ft], [9.5, 7.2], _dark(C_BLUE, shade))
        red = _dark(C_RED, shade)
        bt = (ft[0] + (kn[0] - ft[0]) * 0.42, ft[1] + (kn[1] - ft[1]) * 0.42)
        c.limb([bt, ft], [6.6], red, red=True)
        c.limb([ft, (ft[0] + 7.5, ft[1] + 1.6)], [4.6], red, red=True)

    def draw_arm(b, f, shade):
        el, hn = arm_pts(sh, b, f)
        red = _dark(C_RED, shade)
        c.limb([sh, el, hn], [6.4, 5.4], red, red=True)
        c.hand(hn, red)
        return hn

    draw_leg(*pose["leg_far"], 0.72)
    draw_arm(*pose["arm_far"], 0.72)

    lo, shl, nk = along(0, 5.2), along(0.86, 8.0), along(1.0, 4.2)
    torso = [sc(lo[0]), sc(lo[1]), sc(shl[1]), sc(nk[1]), sc(nk[0]), sc(shl[0])]
    d.polygon(torso, fill=C_BLUE, outline=C_INK, width=int(1.4 * SS))
    mid = along(0.42, 6.6)
    red_pts = [sc(mid[0]), sc(mid[1]), sc(shl[1]), sc(nk[1]), sc(nk[0]), sc(shl[0])]
    d.polygon(red_pts, fill=C_RED)
    md.polygon(red_pts, fill=255)
    d.polygon(torso, outline=C_INK, width=int(1.4 * SS))
    ex, ey = hip[0] + u[0] * TORSO * 0.66 + pr[0] * 2.6, hip[1] + u[1] * TORSO * 0.66 + pr[1] * 2.6
    d.ellipse(((ex - 1.6) * SS, (ey - 2.2) * SS, (ex + 1.6) * SS, (ey + 2.2) * SS), fill=C_INK)
    for dy in (-2.5, -0.8, 0.8, 2.5):
        d.line([sc((ex, ey)), sc((ex + 3.2, ey + dy * 1.4))], fill=C_INK, width=SS)
    b0, b1 = along(0.1, 5.4)
    d.line([sc(b0), sc(b1)], fill=C_INK, width=int(1.2 * SS))

    draw_leg(*pose["leg_near"], 1.0)
    c.head(hc, 8.6, 10.4)
    hn_near = draw_arm(*pose["arm_near"], 1.0)
    c.finish()
    c.hat(hc, u, pr, 8.6, 10.4, -7.0)

    if blink:
        d.line([sc((hc[0] + 1.5, hc[1] - 0.5)), sc((hc[0] + 8, hc[1] - 3))], fill=C_INK, width=int(1.6 * SS))
    else:
        lens = [(hc[0] + 0.5, hc[1] - 0.8), (hc[0] + 8.2, hc[1] - 5.0), (hc[0] + 8.6, hc[1] - 0.2), (hc[0] + 2.5, hc[1] + 4.0)]
        d.polygon([sc(p) for p in lens], fill=C_WHITE, outline=C_INK, width=int(1.3 * SS))
    return c.output(), hn_near


def pose_walk(i):
    th = 2 * math.pi * i / NFRAMES

    def leg(t):
        return (0.55 * math.sin(t), 0.15 + 1.0 * max(0.0, math.cos(t)))

    def arm(t):
        return (-0.55 * math.sin(t), 0.75)

    return {"lean": 0.2, "leg_near": leg(th), "leg_far": leg(th + math.pi),
            "arm_near": arm(th), "arm_far": arm(th + math.pi)}


POSE_IDLE = {"lean": 0.08, "leg_near": (0.10, 0.05), "leg_far": (-0.08, 0.05),
             "arm_near": (0.12, 0.35), "arm_far": (-0.05, 0.3)}
POSE_AIR = {"lean": 0.12, "air": True, "leg_near": (0.85, 1.5), "leg_far": (-0.3, 0.9),
            "arm_near": (2.85, 0.1), "arm_far": (0.9, 0.9)}


# ---------------------------------------------------------------- front view (pulling the panel)
def render_front(i):
    """Facing the viewer, hand-over-hand pulling. Returns (RGB image, [left hand, right hand])."""
    c = Ctx()
    d, md, sc = c.d, c.md, c.sc
    cx = FW / 2
    pl = (1 + math.sin(2 * math.pi * i / NPULL)) / 2     # 0 = arm stretched up, 1 = pulled in
    pr_ = 1 - pl
    ground = GROUND - 2.5
    hip_y = ground - (L1 + L2) * 0.985
    neck_y = hip_y - TORSO
    sh_y = hip_y - TORSO * 0.86

    # legs
    for sx in (-1, 1):
        top = (cx + sx * 4.5, hip_y)
        knee = (cx + sx * 7.0, hip_y + L1)
        ft = (cx + sx * 8.5, ground)
        c.limb([top, knee, ft], [10.0, 7.6], C_BLUE)
        bt = (ft[0] + (knee[0] - ft[0]) * 0.42, ft[1] + (knee[1] - ft[1]) * 0.42)
        c.limb([bt, ft], [6.8], C_RED, red=True)
        c.limb([ft, (ft[0] + sx * 5.5, ft[1] + 1.0)], [4.8], C_RED, red=True)

    # arms behind torso edge: draw before torso so shoulders overlap cleanly
    def lerp(a, b, t):
        return a + (b - a) * t

    hands = []
    for sx, p in ((-1, pl), (1, pr_)):
        s = (cx + sx * 12.0, sh_y + 1.0)
        au, af = lerp(2.6, 1.5, p), lerp(2.9, 2.6, p)
        el = (s[0] + sx * 13 * math.sin(au), s[1] + 13 * math.cos(au))
        hn = (el[0] + sx * 13 * math.sin(af), el[1] + 13 * math.cos(af))
        c.limb([s, el, hn], [6.6, 5.6], C_RED, red=True)
        c.hand(hn, C_RED)
        hands.append(hn)

    # torso: blue lower, red upper (front)
    waist, shoulder, neck = 8.8, 12.6, 4.2
    torso = [sc((cx - waist, hip_y)), sc((cx + waist, hip_y)), sc((cx + shoulder, sh_y)),
             sc((cx + neck, neck_y)), sc((cx - neck, neck_y)), sc((cx - shoulder, sh_y))]
    d.polygon(torso, fill=C_BLUE, outline=C_INK, width=int(1.4 * SS))
    my = hip_y - TORSO * 0.40
    mw = waist + (shoulder - waist) * (0.40 / 0.86)
    red_pts = [sc((cx - mw, my)), sc((cx + mw, my)), sc((cx + shoulder, sh_y)),
               sc((cx + neck, neck_y)), sc((cx - neck, neck_y)), sc((cx - shoulder, sh_y))]
    d.polygon(red_pts, fill=C_RED)
    md.polygon(red_pts, fill=255)
    d.polygon(torso, outline=C_INK, width=int(1.4 * SS))
    # spider emblem
    ey = hip_y - TORSO * 0.66
    d.ellipse(((cx - 2.0) * SS, (ey - 3.2) * SS, (cx + 2.0) * SS, (ey + 3.2) * SS), fill=C_INK)
    d.ellipse(((cx - 1.3) * SS, (ey - 5.2) * SS, (cx + 1.3) * SS, (ey - 2.6) * SS), fill=C_INK)
    for sx in (-1, 1):
        for dy, ln in ((-3.6, 6.5), (-1.4, 7.5), (1.0, 7.5), (3.2, 6.5)):
            d.line([sc((cx + sx * 1.5, ey + dy * 0.6)), sc((cx + sx * ln, ey + dy * 1.7))], fill=C_INK, width=int(0.9 * SS))
    bx0, bx1 = hip_y, hip_y
    d.line([sc((cx - waist, bx0 - 2.6)), sc((cx + waist, bx1 - 2.6))], fill=C_INK, width=int(1.2 * SS))

    # head with two lenses
    hc = (cx, neck_y - 9.0)
    c.head(hc, 9.0, 10.6)
    c.finish()
    c.hat(hc, (0.0, -1.0), (1.0, 0.0), 9.0, 10.6, 8.0)
    for sx in (-1, 1):
        lens = [(hc[0] + sx * 1.0, hc[1] + 1.6), (hc[0] + sx * 8.3, hc[1] - 3.6),
                (hc[0] + sx * 8.6, hc[1] + 1.0), (hc[0] + sx * 3.2, hc[1] + 5.4)]
        d.polygon([sc(p) for p in lens], fill=C_WHITE, outline=C_INK, width=int(1.3 * SS))
    return c.output(), hands


# ---------------------------------------------------------------- the pet
class Pet:
    def __init__(self):
        self.root = tk.Tk()
        r = self.root
        r.overrideredirect(True)
        r.attributes("-topmost", True)
        r.attributes("-transparentcolor", KEY)
        r.config(bg=KEY)
        self.cv = tk.Canvas(r, width=W, height=H, bg=KEY, highlightthickness=0)
        self.cv.pack()

        # pre-render all frames
        self.frames = {}
        for dr in (1, -1):
            for i in range(NFRAMES):
                self._store(("walk", i, dr), render(pose_walk(i)), dr)
            for blink in (False, True):
                self._store(("idle", blink, dr), render(POSE_IDLE, blink), dr)
            self._store(("air", 0, dr), render(POSE_AIR), dr)
        for i in range(NPULL):
            img, hands = render_front(i)
            self.frames[("front", i, 1)] = (ImageTk.PhotoImage(img, master=r), hands)

        l, t, rt, b = work_area()
        self.left, self.right, self.floor = l, rt - W, b - H
        self.x = float(random.randint(self.left, self.right))
        self.y = float(self.floor)
        self.dir = random.choice([-1, 1])
        self.state = "walk"       # walk | idle | jump | fall | drag | pull
        self.timer = random.randint(100, 300)
        self.frame = 0
        self.vy = 0.0
        self.drag = (0, 0)
        self.usage = None
        self.pull_t0 = 0.0
        self.next_show = time.time() + SHOW_EVERY
        self.panel_on = False
        self.last_pos = None
        self.last_key = None

        self.fig = self.cv.create_image(0, LABEL_H, anchor="nw")
        self.web = None

        self.menu = tk.Menu(r, tearoff=0)
        self.menu.add_command(label="Chiqish", command=r.destroy)
        self.cv.bind("<ButtonPress-1>", self.on_press)
        self.cv.bind("<B1-Motion>", self.on_drag)
        self.cv.bind("<ButtonRelease-1>", self.on_release)
        self.cv.bind("<Double-Button-1>", self.on_jump)
        self.cv.bind("<Button-3>", lambda e: self.menu.tk_popup(e.x_root, e.y_root))

        self.tick()
        r.mainloop()

    def _store(self, key, rendered, dr):
        img, hand = rendered
        hx = hand[0]
        if dr == -1:
            img = ImageOps.mirror(img)
            hx = FW - hx
        self.frames[key] = (ImageTk.PhotoImage(img, master=self.root), (hx, hand[1]))

    # ---- input
    def on_press(self, e):
        self.state = "drag"
        self.drag = (e.x, e.y)

    def on_drag(self, e):
        self.x = e.x_root - self.drag[0]
        self.y = e.y_root - self.drag[1]

    def on_release(self, _e):
        if self.state == "drag":
            self.state = "fall"
            self.vy = 0.0

    def on_jump(self, _e):
        if self.y >= self.floor - 1:
            self.state = "jump"
            self.vy = -14.0

    # ---- logic
    def tick(self):
        self.frame += 1
        s = self.state
        now = time.time()
        if s == "walk":
            self.x += SPEED * self.dir
            if self.x <= self.left:
                self.x, self.dir = self.left, 1
            elif self.x >= self.right:
                self.x, self.dir = self.right, -1
            self.timer -= 1
            if self.timer <= 0:
                self.state = "idle"
                self.timer = random.randint(40, 120)
        elif s == "idle":
            self.timer -= 1
            if self.timer <= 0:
                self.state = "walk"
                self.timer = random.randint(100, 300)
                if random.random() < 0.5:
                    self.dir *= -1
        elif s in ("jump", "fall"):
            self.vy += 1.0
            self.y += self.vy
            if s == "jump":
                self.x += SPEED * self.dir
            self.x = min(max(self.x, self.left), self.right)
            if self.y >= self.floor:
                self.y = self.floor
                self.state = "walk"
                self.timer = random.randint(100, 300)

        # time to show the limit panel?
        if self.state in ("walk", "idle") and now >= self.next_show and self.y >= self.floor - 1:
            self.load_usage()
            self.state = "pull"
            self.pull_t0 = now

        pos = (int(self.x), int(self.y))
        if pos != self.last_pos:
            self.root.geometry(f"{W}x{H}+{pos[0]}+{pos[1]}")
            self.last_pos = pos

        if self.state == "pull":
            t = (now - self.pull_t0) / PULL_SECS
            if t >= 1.0:
                self.end_pull(now)
            else:
                self.update_figure()
                self.draw_pull(t)
        else:
            if self.panel_on:
                self.clear_panel()
            self.update_figure()
        self.root.after(TICK, self.tick)

    def end_pull(self, now):
        self.clear_panel()
        self.state = "walk"
        self.timer = random.randint(100, 300)
        self.next_show = self.pull_t0 + SHOW_EVERY
        self.update_figure()

    def update_figure(self):
        s, dr = self.state, self.dir
        if s == "walk":
            key = ("walk", (self.frame // 2) % NFRAMES, dr)
        elif s == "idle":
            key = ("idle", (self.frame % 60) < 3, dr)
        elif s == "pull":
            key = ("front", self.frame % NPULL, 1)
        else:
            key = ("air", 0, dr)
        if key != self.last_key:
            photo, hand = self.frames[key]
            self.cv.itemconfigure(self.fig, image=photo)
            self.last_key = key
            if key[0] == "air":
                x, y = hand[0], LABEL_H + hand[1]
                if self.web is None:
                    self.web = self.cv.create_line(x, y, x, LABEL_H, fill="#f2f2f2", width=2)
                else:
                    self.cv.coords(self.web, x, y, x, LABEL_H)
                    self.cv.itemconfigure(self.web, state="normal")
            elif self.web is not None:
                self.cv.itemconfigure(self.web, state="hidden")

    # ---- usage panel
    def load_usage(self):
        try:
            with open(USAGE, encoding="utf-8") as f:
                self.usage = json.load(f)
        except Exception:
            self.usage = None

    def rows(self):
        rows, now = [], time.time()
        if self.usage:
            for key, name in (("five_hour", "5h"), ("seven_day", "7d")):
                w = self.usage.get(key)
                if w and not (w.get("resets_at") and w["resets_at"] < now):
                    rows.append((name, max(0.0, min(100.0, float(w["pct"])))))
        return rows

    def clear_panel(self):
        self.cv.delete("usage", "web2")
        self.panel_on = False

    def draw_pull(self, t):
        """Panel hangs at the top while Spider-Man tugs it, then is pulled into his hands."""
        c = self.cv
        c.delete("usage", "web2")
        self.panel_on = True
        if t < 0.6:
            s = 1.0
            bottom = 44 + 2.5 * math.sin(self.frame * 0.9)       # tugging jiggle
        else:
            u = (t - 0.6) / 0.4
            e = u * u * (3 - 2 * u)
            s = 1 - 0.8 * e
            bottom = 44 + 20 * e
        cx = W / 2
        pw, ph = 142 * s, 42 * s
        x0, y0 = cx - pw / 2, bottom - ph

        # webs from both hands to the panel's lower corners
        hands = self.frames[self.last_key][1] if self.last_key and self.last_key[0] == "front" else []
        for hnd, cxn in zip(hands, (x0 + 4 * s, x0 + pw - 4 * s)):
            hx, hy = hnd[0], LABEL_H + hnd[1]
            c.create_line(hx, hy, cxn, bottom, fill="#f4f4f4", width=2, tags="web2")
            c.create_line(hx, hy, cxn, bottom, fill="#8a8a8a", width=1, tags="web2")

        c.create_rectangle(x0, y0, x0 + pw, bottom, fill="#fffaf2", outline=INK, width=2, tags="usage")
        rows = self.rows()
        if s < 0.5:
            return
        fs = max(5, int(8 * s))
        if not rows:
            c.create_text(cx, y0 + 21 * s, text="Limit: ma'lumot kutilmoqda", font=("Segoe UI", fs), fill=INK, tags="usage")
            return
        for i, (name, pct) in enumerate(rows):
            y = y0 + (12 + i * 18) * s
            col = "#4caf50" if pct < 60 else "#f0a020" if pct < 85 else "#d33"
            c.create_text(x0 + 8 * s, y, text=name, anchor="w", font=("Segoe UI", fs, "bold"), fill=INK, tags="usage")
            c.create_rectangle(x0 + 30 * s, y - 6 * s, x0 + 96 * s, y + 6 * s, fill="white", outline=INK, tags="usage")
            c.create_rectangle(x0 + 30 * s, y - 6 * s, x0 + (30 + 66 * pct / 100) * s, y + 6 * s, fill=col, outline=col, tags="usage")
            c.create_text(x0 + 134 * s, y, text="%d%%" % round(pct), anchor="e", font=("Segoe UI", fs, "bold"), fill=INK, tags="usage")


def preview():
    items = [render(pose_walk(i))[0] for i in range(NFRAMES)] + [render(POSE_IDLE)[0], render(POSE_AIR)[0]]
    items += [render_front(i)[0] for i in range(0, NPULL, 2)]
    cols = 6
    sheet = Image.new("RGB", (FW * cols, FH * math.ceil(len(items) / cols)), (1, 2, 3))
    for n, img in enumerate(items):
        sheet.paste(img, ((n % cols) * FW, (n // cols) * FH))
    out = os.path.join(_BASE, "pet_preview.png")
    sheet.save(out)
    print(out)


if __name__ == "__main__":
    if "--preview" in sys.argv:
        preview()
    else:
        # Toggle: launching while a pet is already running closes it instead.
        pid_file = os.path.join(_BASE, "pet.pid")
        old = 0
        try:
            with open(pid_file) as f:
                old = int(f.read().strip())
        except Exception:
            pass
        if old and old != os.getpid():
            k32 = ctypes.windll.kernel32
            k32.OpenProcess.restype = wintypes.HANDLE
            h = k32.OpenProcess(0x1001, False, old)  # TERMINATE | QUERY_LIMITED
            if h:
                code = wintypes.DWORD()
                k32.GetExitCodeProcess(h, ctypes.byref(code))
                buf = ctypes.create_unicode_buffer(520)
                n = wintypes.DWORD(520)
                k32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(n))
                is_py = "python" in os.path.basename(buf.value).lower()
                if code.value == 259 and is_py:  # alive and a python process
                    k32.TerminateProcess(h, 0)
                    k32.CloseHandle(h)
                    try:
                        os.remove(pid_file)
                    except OSError:
                        pass
                    sys.exit(0)
                k32.CloseHandle(h)
        with open(pid_file, "w") as f:
            f.write(str(os.getpid()))
        Pet()
