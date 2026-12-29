# -*- coding: utf-8 -*-
"""
星球 · 分棱镜星图观测台 —— 球面纹理生成器（v2：真实配色 / 不过曝 / 立体感）
输出 Planetarium/textures.h：4 张 256x128 等距圆柱投影索引纹理 + 128 色 RGB565 调色板。

v2 设计约束（针对一次反射式分棱镜实拍出现的「彩虹油膜色」）：
  1) 低频大色块：fbm 降到 2~3 个 octave，减少高频细纹经棱镜产生的衍射彩边；
  2) 窄色相：每颗星球只用 1~2 个主色相（地球蓝绿 / 火星锈红 / 土星暖米 / 月球中性灰）；
  3) 绝不过曝：全通道上限 205，云/冰盖/极冠/风暴都改用低饱和浅色，
     因为纯白含全光谱，经分光棱镜 RGB 分离后最容易炸出彩虹；
  4) 亮度留给光照：纹理本身不做明暗，立体感由固件的朗伯 + 临边昏暗 + 镜面高光负责。
经度方向严格无缝（周期噪声），纬度 y=0 为北极、y=127 为南极。
纯 Python + PIL，无 numpy 依赖。
"""
import math
import os
import random
from PIL import Image

W, H = 256, 128                 # 经度 256（2 的幂，固件可用 & 255 取模）、纬度 128
NPC = 32                        # 每颗星球 32 色
NPL = 4                         # 地球 / 火星 / 土星 / 月球
CAP = 205                       # 通道上限：避免纯白过曝被棱镜分出彩虹
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Planetarium", "textures.h")
ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")


# ---------------------------------------------------------------- 值噪声
def _hash(ix, iy, seed):
    n = (ix * 374761393 + iy * 668265263 + seed * 1442695041) & 0x7FFFFFFF
    n = (n ^ (n >> 13)) * 1274126177 & 0x7FFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0


def vnoise(u, v, gw, gh, seed):
    """u 为 [0,1) 周期经度，v 为 [0,1] 纬度；gw/gh 为网格分辨率。"""
    x, y = u * gw, v * gh
    x0, y0 = int(math.floor(x)), int(math.floor(y))
    fx, fy = x - x0, y - y0
    fx = fx * fx * (3 - 2 * fx)
    fy = fy * fy * (3 - 2 * fy)
    xa, xb = x0 % gw, (x0 + 1) % gw
    ya, yb = min(max(y0, 0), gh), min(max(y0 + 1, 0), gh)
    a = _hash(xa, ya, seed); b = _hash(xb, ya, seed)
    c = _hash(xa, yb, seed); d = _hash(xb, yb, seed)
    return (a + (b - a) * fx) * (1 - fy) + (c + (d - c) * fx) * fy


def fbm(u, v, octaves=3, base_gw=4, base_gh=3, seed=1):
    s, amp, tot = 0.0, 0.5, 0.0
    for k in range(octaves):
        s += amp * vnoise(u, v, base_gw * (2 ** k), base_gh * (2 ** k), seed + k * 37)
        tot += amp
        amp *= 0.5
    return s / tot


def clamp(v, lo=0.0, hi=1.0):
    return lo if v < lo else (hi if v > hi else v)


def cap(c):
    """统一限幅：不过曝、不留纯白，保持真实配色。"""
    return tuple(clamp(x * 0.95, 0, CAP) for x in c)


# ---------------------------------------------------------------- 撞击坑
def craters(u, v, items):
    """返回 (明暗强度, 是否坑缘)。items: (经度u, 纬度v[0,1], 半径[0,1], 强度)"""
    total, rim = 0.0, 0.0
    lat = (0.5 - v) * math.pi
    cl = max(math.cos(lat), 0.18)
    for cu, cv, r, strength in items:
        du = abs(u - cu)
        du = min(du, 1.0 - du) * cl
        dv = (v - cv)
        d = math.sqrt(du * du + dv * dv) / r
        if d > 1.35:
            continue
        if d < 0.72:
            total -= strength * (1.0 - d / 0.72) * 0.85
        if 0.72 <= d < 1.12:
            rim += strength * (1.0 - abs(d - 0.92) / 0.20) * 0.9
        if d < 0.16:
            total += strength * 0.35
    return total, rim


def make_crater_list(n, seed, rmin, rmax, strength):
    rnd = random.Random(seed)
    return [(rnd.random(), rnd.uniform(0.06, 0.94), rnd.uniform(rmin, rmax),
             strength * rnd.uniform(0.55, 1.0)) for _ in range(n)]


# ---------------------------------------------------------------- 各星球像素
EARTH_CR = make_crater_list(0, 1, 0, 0, 0)
MARS_CR = make_crater_list(16, 7, 0.020, 0.058, 0.22)
MOON_CR = (make_crater_list(55, 21, 0.014, 0.058, 0.32)
           + make_crater_list(8, 22, 0.058, 0.11, 0.38))

CLOUD = (158, 182, 196)         # 淡蓝灰云（不是纯白）
ICE = (168, 190, 202)           # 淡冰蓝
MARS_ICE = (186, 164, 148)      # 淡米极冠
STORM = (216, 198, 164)         # 土星大白斑（暖米，不过曝）


def earth(u, v):
    """深蓝海洋 + 青绿陆地，冷色主导；低频云带，无纯白。"""
    lat = 90 - v * 180
    h = fbm(u, v, 3, 3, 2, 11) + 0.06 * fbm(u, v, 2, 6, 4, 91)
    ice = clamp((abs(lat) - 70) / 14)
    if h + 0.05 * ice > 0.505:
        t = clamp((h - 0.48) * 3.0)
        c = (56 + 56 * t, 96 + 50 * t, 68 + 32 * t)         # 森林绿 → 橄榄绿
        if abs(lat) > 52:
            c = tuple(x * 0.82 + 18 for x in c)
    else:
        d = clamp((0.505 - h) * 4.0)
        c = (16 + 16 * (1 - d), 54 + 54 * (1 - d), 118 + 74 * (1 - d))  # 深海 → 浅海蓝
    cloud = fbm(u, v, 3, 5, 3, 301)
    cw = clamp((cloud - 0.60) * 4.0) * (0.55 + 0.45 * math.cos(lat * math.pi / 90) ** 2)
    c = tuple(c[i] * (1 - cw) + CLOUD[i] * cw for i in range(3))
    c = tuple(c[i] * (1 - ice) + ICE[i] * ice for i in range(3))
    return cap(c)


def mars(u, v):
    """锈红棕为主体，暗火山平原低频，极冠淡米不过曝。"""
    lat = 90 - v * 180
    h = fbm(u, v, 3, 4, 2, 57)
    h2 = fbm(u, v, 2, 7, 4, 133)
    base = (138 + 56 * h, 66 + 40 * h, 42 + 26 * h)
    dark = clamp((0.50 - h2) * 3.0) * 0.44
    base = tuple(x * (1 - dark) for x in base)
    cr, rim = craters(u, v, MARS_CR)
    base = tuple(clamp(x + cr * 150 + rim * 62, 0, 255) for x in base)
    ice = clamp((abs(lat) - 78) / 8) * (0.7 + 0.3 * h)
    base = tuple(clamp(x * (1 - ice) + MARS_ICE[i] * ice, 0, 255) for i, x in enumerate(base))
    return cap(base)


def saturn(u, v):
    """暖米黄纬向条带（低频），暗赭带 + 亮奶黄带，大白斑不过曝。"""
    lat = 90 - v * 180
    wobble = (fbm(u, v, 3, 4, 2, 401) - 0.5) * 0.035
    s = (math.sin((v + wobble) * math.pi * 9)
         + 0.45 * math.sin((v + wobble) * math.pi * 17 + 0.8))
    s += (fbm(u, v, 2, 6, 2, 503) - 0.5) * 0.30
    t = clamp(0.5 + s * 0.30)
    if t < 0.32:
        c = (132 + 34 * t, 108 + 30 * t, 74 + 22 * t)        # 暗赭带
    elif t < 0.58:
        c = (172 + 36 * t, 148 + 34 * t, 108 + 28 * t)       # 米黄
    else:
        c = (204 + 24 * t, 184 + 22 * t, 144 + 26 * t)       # 亮奶黄
    du = min(abs(u - 0.31), 1 - abs(u - 0.31))
    d = math.sqrt((du / 0.06) ** 2 + ((v - 0.40) / 0.034) ** 2)
    if d < 1.0:
        w = (1 - d) ** 1.3
        c = tuple(c[i] * (1 - w) + STORM[i] * w for i in range(3))
    pole = clamp((abs(lat) - 74) / 16) * 0.30
    c = tuple(x * (1 - pole * 0.30) for x in c)
    return cap(c)


def moon(u, v):
    """中性冷灰 + 低频月海暗斑，坑缘不过曝。"""
    h = fbm(u, v, 3, 4, 2, 71)
    base = 112 + 76 * h
    mare = clamp((0.44 - fbm(u, v, 2, 3, 2, 211)) * 2.6)
    base *= (1 - 0.26 * mare)
    cr, rim = craters(u, v, MOON_CR)
    g = clamp(base + cr * 130 + rim * 75, 0, 255)
    return cap((g * 0.95, g * 0.97, g * 1.0))


FUNCS = [earth, mars, saturn, moon]


# ---------------------------------------------------------------- 生成 + 量化
def rgb565(c):
    r, g, b = (int(clamp(x, 0, 255)) for x in c)
    return ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3)


def main():
    os.makedirs(ASSETS, exist_ok=True)
    # 按 32 级亮度梯度构建每星球调色板（亮度由弱到强，保证量化后层次清晰）
    palettes, textures = [], []
    for pi, fn in enumerate(FUNCS):
        samples = []
        for y in range(H):
            for x in range(W):
                samples.append(fn(x / W, (y + 0.5) / H))
        srt = sorted(samples, key=lambda c: 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2])
        pal = [srt[int((k + 0.5) * len(srt) / NPC)] for k in range(NPC)]
        palettes.append(pal)
        idx = bytearray(W * H)
        for y in range(H):
            for x in range(W):
                c = samples[y * W + x]
                best, bd = 0, 1e18
                for k, p in enumerate(pal):
                    d = ((c[0] - p[0]) ** 2 * 0.30 + (c[1] - p[1]) ** 2 * 0.59
                         + (c[2] - p[2]) ** 2 * 0.11)
                    if d < bd:
                        bd, best = d, k
                idx[y * W + x] = pi * NPC + best
        textures.append(idx)
        im = Image.new("RGB", (W, H))
        im.putdata([tuple(int(q) for q in pal[i % NPC]) for i in idx])
        im.resize((W * 2, H * 2), Image.NEAREST).save(
            os.path.join(ASSETS, "纹理-%s.png" % ["地球", "火星", "土星", "月球"][pi]))
        print("texture", pi, "palette", len(pal), "max channel",
              max(max(p) for p in pal), "bytes", len(idx))

    # 预览：四张等距圆柱展开图拼一张
    sheet = Image.new("RGB", (W * 2, H * 2 * 2 + 60), (6, 10, 20))
    for pi, idx in enumerate(textures):
        im = Image.new("RGB", (W, H))
        im.putdata([tuple(int(q) for q in palettes[pi][i - pi * NPC]) for i in idx])
        sheet.paste(im.resize((W, H), Image.NEAREST), ((pi % 2) * W, (pi // 2) * (H + 30)))
    sheet.save(os.path.join(ASSETS, "球面纹理-展开图.png"))

    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write("#pragma once\n#include <stdint.h>\n")
        f.write("// 自动生成，请勿手改：gen_textures.py v2 -> 4 张 256x128 索引球面纹理\n")
        f.write("// 低频大色块 / 窄色相 / 通道上限 205 不过曝（真实配色，非过曝白）\n")
        f.write("#define TEX_W 256\n#define TEX_H 128\n")
        f.write("#define TEX_LEVELS 40\n")
        f.write("static const uint16_t TEX_PALETTE[%d] = {\n" % (NPL * NPC))
        for pi, pal in enumerate(palettes):
            f.write("  // %s\n  " % ["EARTH", "MARS", "SATURN", "MOON"][pi])
            f.write(", ".join("0x%04X" % rgb565(c) for c in pal))
            f.write(",\n")
        f.write("};\n\n")
        names = ["TEX_EARTH", "TEX_MARS", "TEX_SATURN", "TEX_MOON"]
        for pi, idx in enumerate(textures):
            f.write("static const uint8_t %s[TEX_W*TEX_H] = {\n" % names[pi])
            for y in range(H):
                f.write("  " + ",".join("%d" % v for v in idx[y * W:(y + 1) * W]) + ",\n")
            f.write("};\n\n")
        f.write("static const uint8_t* const TEX_ALL[4] = {%s};\n" % ",".join(names))
    print("wrote", OUT, os.path.getsize(OUT), "bytes")


if __name__ == "__main__":
    main()
