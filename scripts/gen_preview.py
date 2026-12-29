# -*- coding: utf-8 -*-
"""
星球 · 分棱镜观测台 —— 屏幕画面模拟器
与 Planetarium.ino 完全同构地重算球面映射/强朗伯+临边昏暗+镜面反光光照/迎光侧大气光晕/
土星环/星球名字，输出 240x240 的「棱镜成像后所见画面」与「LCD 原始输出(水平镜像)」。
v2：低频大色块、窄色相、不过曝纹理，抗分棱镜色散；一次反射式棱镜 = 水平镜像（flip=1）。
默认纯黑背景（分棱镜里即透明），星图 HUD 仅按需开启。
"""
import math
import os
import re
from PIL import Image

ROOT = os.path.dirname(os.path.abspath(__file__))
W = H = 240
CX, CY = 120, 106
STEPS = [42, 52, 62, 72, 82, 92, 100]
PLANETS = [
    dict(en="EARTH", cn="地球", cls="TERRESTRIAL", tilt=-.30, atmo=0x4BDF, spec=.52, atmoA=8, ring=False),
    dict(en="MARS", cn="火星", cls="TERRESTRIAL", tilt=-.26, atmo=0xED4F, spec=.11, atmoA=5, ring=False),
    dict(en="SATURN", cn="土星", cls="GAS GIANT", tilt=-.44, atmo=0xF7B0, spec=.16, atmoA=6, ring=True),
    dict(en="MOON", cn="月球", cls="SATELLITE", tilt=-.12, atmo=0x94B5, spec=.04, atmoA=2, ring=False),
]
LEVELS = 40
OUT = os.path.join(ROOT, "assets")
os.makedirs(OUT, exist_ok=True)


def load_tex():
    s = open(os.path.join(ROOT, "Planetarium", "textures.h"), encoding="utf-8").read()
    pal = [int(v, 16) for v in re.search(r"TEX_PALETTE\[\d+\] = \{(.*?)\};", s, re.S).group(1).replace("// EARTH", "").replace("// MARS", "").replace("// SATURN", "").replace("// MOON", "").split(",") if v.strip().startswith("0x")]
    texs = []
    for nm in ("TEX_EARTH", "TEX_MARS", "TEX_SATURN", "TEX_MOON"):
        body = re.search(nm + r"\[TEX_W\*TEX_H\] = \{(.*?)\};", s, re.S).group(1)
        texs.append([int(v) for v in body.replace("\n", "").split(",") if v.strip()])
    return pal, texs


PAL, TEX = load_tex()
assert len(PAL) == 128 and all(len(t) == 32768 for t in TEX)


def unpack(c):
    return ((c >> 11) & 31, (c >> 5) & 63, c & 31)


def pack(r, g, b):
    return (min(31, max(0, r)) << 11) | (min(63, max(0, g)) << 5) | min(31, max(0, b))


SHADE = []
for c in PAL:
    R, G, B = unpack(c)
    SHADE.append([pack(int(R * (.08 + l / (LEVELS - 1) * 1.05)),
                       int(G * (.08 + l / (LEVELS - 1) * 1.05)),
                       int(B * (.08 + l / (LEVELS - 1) * 1.05))) for l in range(LEVELS)])


def rgb565_to_888(c):
    R, G, B = unpack(c)
    return (R * 255 // 31, G * 255 // 63, B * 255 // 31)


# ---------------- 固件同构绘制原语 ----------------
class FB:
    def __init__(self): self.b = [0x0000] * (W * H)

    def px(self, x, y, c):
        if 0 <= x < W and 0 <= y < H: self.b[y * W + x] = c

    def hl(self, x0, x1, y, c):
        if 0 <= y < H:
            for x in range(max(0, x0), min(W - 1, x1) + 1): self.b[y * W + x] = c

    def vl(self, x, y0, y1, c):
        if 0 <= x < W:
            for y in range(max(0, y0), min(H - 1, y1) + 1): self.b[y * W + x] = c

    def line(self, x0, y0, x1, y1, c):
        dx, sx = abs(x1 - x0), (1 if x0 < x1 else -1)
        dy, sy = -abs(y1 - y0), (1 if y0 < y1 else -1)
        err = dx + dy
        while True:
            self.px(x0, y0, c)
            if x0 == x1 and y0 == y1: break
            e2 = 2 * err
            if e2 >= dy: err += dy; x0 += sx
            if e2 <= dx: err += dx; y0 += sy

    def rect(self, x0, y0, x1, y1, c):
        self.hl(x0, x1, y0, c); self.hl(x0, x1, y1, c)
        self.vl(x0, y0, y1, c); self.vl(x1, y0, y1, c)

    def dim(self, x0, y0, x1, y1, q):
        for y in range(max(0, y0), min(H - 1, y1) + 1):
            for x in range(max(0, x0), min(W - 1, x1) + 1):
                r, g, b = unpack(self.b[y * W + x])
                self.b[y * W + x] = pack(r * q >> 8, g * q >> 8, b * q >> 8)

    def png(self, scale=3):
        im = Image.new("RGB", (W, H))
        im.putdata([rgb565_to_888(c) for c in self.b])
        return im.resize((W * scale, H * scale), Image.NEAREST)

    def flipped180(self):
        g = FB(); g.b = self.b[::-1]
        return g

    def flipV(self):
        g = FB()
        g.b = [c for y in range(H - 1, -1, -1) for c in self.b[y * W:(y + 1) * W]]
        return g

    def flipH(self):
        g = FB()
        g.b = [c for y in range(H) for c in self.b[y * W:(y + 1) * W][::-1]]
        return g


def blend(a, b, t):
    ra, ga, ba = unpack(a); rb, gb, bb = unpack(b)
    return pack((ra * (16 - t) + rb * t) // 16, (ga * (16 - t) + gb * t) // 16,
                (ba * (16 - t) + bb * t) // 16)


C_GRID, C_DIM, C_CYAN, C_BRIGHT, C_AMBER, C_WHITE, C_STAR = 0x090A, 0x18C6, 0x2D9F, 0x5FDF, 0xFD20, 0xFFFF, 0xAD75

# 5x7 ASCII 点阵（与 font_ascii.h 一致）
AS = open(os.path.join(ROOT, "Planetarium", "font_ascii.h"), encoding="utf-8").read()
ACH = re.search(r'ASCII_CHARS\[\] = "(.*?)"', AS).group(1)
ABITS = [[int(v, 16) for v in re.findall(r"0x[0-9A-Fa-f]{2}", m)]
         for m in re.findall(r"\{([^}]+)\}", AS)]
assert len(ABITS) == len(ACH), (len(ABITS), len(ACH))

# 16x16 中文点阵（与 font_cn.h 一致）
CN = open(os.path.join(ROOT, "Planetarium", "font_cn.h"), encoding="utf-8").read()
CNCH = re.search(r'CN_CHARS\[\] = "(.*?)"', CN).group(1)
CNB = [[int(v, 16) for v in re.findall(r"0x[0-9A-Fa-f]{4}", m)]
       for m in re.findall(r"\{([^}]+)\}", CN)]
assert len(CNB) == len(CNCH)


def text5(f, x, y, s, c, sc=1):
    for ch in s:
        if ch in ACH:
            g = ABITS[ACH.index(ch)]
            for r in range(7):
                for col in range(5):
                    if g[r] & (1 << (4 - col)):
                        for sy in range(sc):
                            for sx in range(sc): f.px(x + col * sc + sx, y + r * sc + sy, c)
        x += 6 * sc


def cnText(f, x, y, s, c, sc=1):
    for ch in s:
        if ch in CNCH:
            g = CNB[CNCH.index(ch)]
            for r in range(16):
                for col in range(16):
                    if g[r] & (1 << col):
                        for sy in range(sc):
                            for sx in range(sc): f.px(x + col * sc + sx, y + r * sc + sy, c)
        x += 17 * sc


CONSTEL = [
    [(18, 34), (36, 22), (52, 40), (30, 52)],
    [(196, 26), (214, 40), (228, 24), (208, 58)],
    [(16, 150), (32, 168), (48, 156), (26, 184)],
    [(196, 158), (218, 172), (232, 150), (210, 140)],
    [(72, 16), (88, 30), (104, 14), (96, 38)],
    [(140, 206), (160, 218), (180, 204), (168, 192)],
]


def build_bg():
    """可选星图 HUD 底纹（默认不用；纯黑才是棱镜透明背景）。"""
    f = FB()
    for y in range(H):
        for x in range(W):
            d = math.sqrt((x - 120) ** 2 + (y - CY) ** 2) / 170
            bl = int(6 * (1 - min(d, 1)))
            rr = int(1 * (1 - d * .4))
            f.b[y * W + x] = pack(rr, 1, min(bl + 3, 31))
    for cx, cy, rr, col, amp in [(52, 66, 62, 0x0C3E, .60), (196, 92, 74, 0x2814, .50),
                                 (96, 184, 58, 0x0A2E, .42), (214, 196, 52, 0x4208, .32)]:
        for y in range(max(0, int(cy - rr)), min(H, int(cy + rr))):
            for x in range(max(0, int(cx - rr)), min(W, int(cx + rr))):
                d = math.sqrt((x - cx) ** 2 + (y - cy) ** 2) / rr
                if d < 1: f.b[y * W + x] = blend(f.b[y * W + x], col, int((1 - d) ** 2 * amp * 9))
    for x in range(0, W, 30): f.vl(x, 0, H - 1, C_GRID)
    for y in range(0, H, 30): f.hl(0, W - 1, y, C_GRID)
    seed = 20261229
    stars = []
    for i in range(150):
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF; x = (seed >> 8) % W
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF; y = (seed >> 8) % H
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF; lum = 1 + (seed >> 12) % 6
        stars.append((x, y, lum))
        c = C_WHITE if lum > 4 else (C_STAR if lum > 2 else C_DIM)
        f.px(x, y, c)
        if lum == 6:
            for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)): f.px(x + dx, y + dy, C_DIM)
    for g in CONSTEL:
        for k in range(3): f.line(*g[k], *g[k + 1], 0x094D)
    for ri in range(3):
        r = 58 + ri * 28
        for a in range(0, 360, 8):
            t, t2 = math.radians(a), math.radians(a + 3)
            f.line(CX + int(r * math.cos(t)), CY + int(r * math.sin(t)),
                   CX + int(r * math.cos(t2)), CY + int(r * math.sin(t2)),
                   0x1A4D if ri == 1 else 0x094D)
    for a in range(0, 360, 15):
        t = math.radians(a - 90); ln = 7 if a % 45 == 0 else 3
        f.line(CX + int(112 * math.cos(t)), CY + int(112 * math.sin(t)),
               CX + int((112 + ln) * math.cos(t)), CY + int((112 + ln) * math.sin(t)),
               C_CYAN if a % 45 == 0 else C_DIM)
    text5(f, 108, 2, "000", C_DIM); text5(f, 220, 112, "090", C_DIM); text5(f, 2, 112, "270", C_DIM)
    K = C_AMBER
    for x0, y0, x1, y1 in [(4, 4, 22, 5), (4, 4, 5, 22), (217, 4, 235, 5), (234, 4, 235, 22),
                            (4, 234, 22, 235), (4, 217, 5, 235), (217, 234, 235, 235), (234, 217, 235, 235)]:
        f.rect(x0, y0, x1, y1, K)
    f.dim(0, 0, 239, 21, 150); f.hl(0, 239, 21, C_CYAN)
    text5(f, 8, 3, "STAR CHART / ", C_BRIGHT); cnText(f, 86, 2, "星球观测台", C_WHITE)
    text5(f, 178, 3, "SYS ONLINE", C_DIM)
    return f, stars


BG, STARS = build_bg()


def draw_name(f, pi, zi):
    P = PLANETS[pi]
    top = CY + STEPS[zi] + 7
    avail = H - top
    sc = 2 if avail >= 40 else (1 if avail >= 20 else 0)
    if not sc: return
    cnText(f, CX - 17 * sc * len(P["cn"]) // 2, top, P["cn"], C_WHITE, sc)
    ey = top + 16 * sc + 3
    es = 2 if ey + 14 <= H else (1 if ey + 7 <= H else 0)
    if es: text5(f, CX - len(P["en"]) * 6 * es // 2, ey, P["en"], C_CYAN, es)


def render(pi=0, zi=3, rotdeg=0, ms=1200, hud=False, autoSpin=True, notice=""):
    f = FB()
    if hud: f.b = BG.b[:]
    R = STEPS[zi]; P = PLANETS[pi]
    ct, st = math.cos(P["tilt"]), math.sin(P["tilt"])
    tex = TEX[pi]
    uOff = int(rotdeg / 360 * 256) & 255
    uM, vM, lM, eM, hM = {}, {}, {}, {}, {}
    LX, LY, LZ = -.46, -.34, .82
    specA, atmoA = P["spec"], P["atmoA"] / 8.0
    for y in range(H):
        ny = (y - CY) / R
        for x in range(W):
            nx = (x - CX) / R; r2 = nx * nx + ny * ny
            i = y * W + x
            dp = nx * LX + ny * LY
            if r2 >= 1:
                rr = math.sqrt(r2); fall = 1 - (rr - 1) / .17
                side = .30 + .70 * max(0, min(1, .5 + dp / rr / .8))
                if rr < 1.17 and fall > 0: hM[i] = int(fall * fall * side * 7 * atmoA)
                continue
            nz = math.sqrt(1 - r2)
            ay = ny * ct + nz * st; az = -ny * st + nz * ct
            v = max(0, min(127, int((.5 - math.asin(max(-1, min(1, ay))) / math.pi) * 128)))
            u = int((math.atan2(nx, az) / (2 * math.pi) + .5) * 256) & 255
            dot = dp + nz * LZ
            lit = dot ** .95 if dot > 0 else 0
            limbDark = .68 + .32 * nz
            spc = max(0, min(1, dot)) ** 26 * specA
            lv = int(max(0, min(1, lit * limbDark + spc)) * (LEVELS - 1))
            limb = min(9, int((r2 - .80) / .20 * 9) + 1) if r2 > .80 else 0
            uM[i], vM[i], lM[i], eM[i] = u, v, lv, int(limb * (.25 + .75 * lit) * atmoA)
    # 土星环
    ring = []
    if P["ring"]:
        A, ca, sa, k = -.30, math.cos(-.30), math.sin(-.30), .30
        rin, rout, gap, gw = R * 1.32, R * 2.30, R * 1.86, R * .075
        for y in range(max(0, int(CY - rout * k - 6)), min(H, int(CY + rout * k + 6))):
            dy = y - CY
            for x in range(max(0, int(CX - rout)), min(W, int(CX + rout))):
                dx = x - CX; ru = dx * ca + dy * sa; rv = -dx * sa + dy * ca
                rr = math.sqrt(ru * ru + (rv / k) ** 2)
                if rr < rin or rr > rout or abs(rr - gap) < gw: continue
                t = (rr - rin) / (rout - rin)
                lum = (42 if t < .18 else (92 if t < .53 else 70)) * (.82 + .18 * math.sin(rr * 1.3))
                if ru >= 0: lum *= .86
                c = pack(int(28 * lum / 100), int(46 * lum / 100), int(16 * lum / 100))
                ring.append((y * W + x, c, rv > 0))
    atmo = P["atmo"]
    for i, t in hM.items():
        if t: f.b[i] = blend(f.b[i], atmo, t)
    for off, c, near in ring:
        if not near: f.b[off] = c
    for i, u in uM.items():
        uu = (u + uOff) & 255
        idx = tex[(vM[i] << 8) | uu]
        c = SHADE[idx][lM[i]]
        if pi == 0 and lM[i] == 0 and idx >= 17:
            hq = (uu * 374761393 + vM[i] * 668265263) & 0xFFFFFFFF
            hq = ((hq ^ (hq >> 13)) * 1274126177) & 0xFFFFFFFF
            if (hq & 255) < 7: c = 0xA406
        e = eM[i]
        f.b[i] = blend(c, atmo, e) if e else c
    for off, c, near in ring:
        if near: f.b[off] = c
    # 闪烁（仅 HUD 模式）
    if hud:
        for i in range(0, len(STARS), 3):
            x, y, lum = STARS[i]
            ph = (ms // 90 + i * 7) % 24
            if ph <= 18: f.px(x, y, C_WHITE if ph < 4 else (C_BRIGHT if ph < 10 else C_CYAN))
        a = (ms % 6000) * .0010472
        f.line(CX, CY, CX + int(108 * math.cos(a)), CY + int(108 * math.sin(a)), 0x1AD1)
        sy = (ms // 14) % H
        for k in range(5): f.hl(0, 239, (sy - k + H) % H, 0x1AD1 if k == 0 else (0x1A4D if k < 3 else 0x094D))
        RR, L = R + 10, 12
        for q in range(4):
            sx = -1 if q in (0, 3) else 1; sy2 = -1 if q < 2 else 1
            x, y = CX + sx * RR, CY + sy2 * RR
            f.hl(min(x, x - sx * L), max(x, x - sx * L), y, C_AMBER)
            f.vl(x, min(y, y - sy2 * L), max(y, y - sy2 * L), C_AMBER)
        f.hl(CX - 8, CX - 4, CY, C_BRIGHT); f.hl(CX + 4, CX + 8, CY, C_BRIGHT)
        f.vl(CX, CY - 8, CY - 4, C_BRIGHT); f.vl(CX, CY + 4, CY + 8, C_BRIGHT)
        text5(f, 178, 3, "AUTO SPIN" if autoSpin else "SPIN OFF", C_CYAN if autoSpin else C_AMBER)
        if notice:
            f.dim(62, 100, 178, 122, 90); text5(f, 72, 107, notice, C_AMBER)
    draw_name(f, pi, zi)
    return f


if __name__ == "__main__":
    for pi in range(4):
        f = render(pi, 3, rotdeg=[120, 80, 140, 45][pi])
        f.png(3).save(os.path.join(OUT, "屏幕实际画面-%s.png" % PLANETS[pi]["cn"]))
        print(PLANETS[pi]["cn"], "ok")
    # 缩放对比
    render(2, 6, 140).png(3).save(os.path.join(OUT, "屏幕实际画面-土星-放大.png"))
    render(0, 0, 120).png(3).save(os.path.join(OUT, "屏幕实际画面-地球-缩小.png"))
    # LCD 原始输出（水平镜像补偿），用于核成像
    render(0, 3, 120).flipH().png(3).save(os.path.join(OUT, "屏幕原始输出-水平镜像.png"))
    # 星图 HUD 可选模式
    render(2, 3, 140, hud=True).png(3).save(os.path.join(OUT, "屏幕实际画面-星图HUD.png"))
    print("flip / hud previews ok")
