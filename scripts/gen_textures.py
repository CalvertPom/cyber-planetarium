# -*- coding: utf-8 -*-
"""
星球 · 分棱镜星图观测台 —— 球面纹理生成器（v3：真实卫星观感）
输出 Planetarium/textures.h：4 张 256x128 等距圆柱投影索引纹理 + 256 色 RGB565 调色板。

v3 设计目标（对照真实卫星照片：深蓝海洋 / 绿棕大陆 / 白色旋涡云带 / 柔和大气边）：
  1) 多色相调色板：每星球 64 色，用 k-means 在 RGB 空间聚类，
     不再按亮度排序取分位数 —— 后者会把蓝海、绿陆、白云压成同一条亮度轴，
     这正是「整颗球一片蓝、洲海不分」的根因；
  2) 高频细节：大陆边缘、洋流、云带用 4~5 octave 噪声，云按纬向拉伸成旋涡条带；
  3) 真实配色：深海蓝 / 浅海青蓝 / 雨林绿 / 沙漠棕红 / 云白 / 冰白，
     通道上限 240（字节序修好后不必再「抗色散」压色，仍不留纯白 255）；
  4) 亮度留给光照：纹理本身不做明暗，立体感由固件的朗伯 + 临边昏暗 + 镜面高光负责。
经度方向严格无缝（周期噪声），纬度 y=0 为北极、y=127 为南极。
纯 Python + PIL，无 numpy 依赖。
"""
import math
import os
import random
from PIL import Image

W, H = 256, 128                 # 经度 256（2 的幂，固件可用 & 255 取模）、纬度 128
NPC = 64                        # 每颗星球 64 色（多色相）
NPL = 4                         # 地球 / 火星 / 土星 / 月球
CAP = 240                       # 通道上限：留余量、不到纯白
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


def fbm(u, v, octaves=4, base_gw=4, base_gh=3, seed=1):
    s, amp, tot = 0.0, 0.5, 0.0
    for k in range(octaves):
        s += amp * vnoise(u, v, base_gw * (2 ** k), base_gh * (2 ** k), seed + k * 37)
        tot += amp
        amp *= 0.5
    return s / tot


def clamp(v, lo=0.0, hi=1.0):
    return lo if v < lo else (hi if v > hi else v)


def cap(c):
    return tuple(clamp(x, 0, CAP) for x in c)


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
MARS_CR = make_crater_list(22, 7, 0.016, 0.055, 0.28)
MOON_CR = (make_crater_list(64, 21, 0.012, 0.055, 0.38)
           + make_crater_list(10, 22, 0.055, 0.105, 0.44))

CLOUD = (232, 238, 242)         # 云白
ICE = (224, 234, 240)           # 冰白
MARS_ICE = (226, 216, 206)      # 火星极冠
STORM = (240, 228, 198)         # 土星大白斑


def earth(u, v):
    """深蓝海洋 + 绿/棕大陆 + 白色纬向旋涡云带 + 极冠。"""
    lat = 90 - v * 180
    cont = fbm(u, v, 4, 3, 2, 11) + 0.14 * fbm(u, v, 3, 7, 5, 91)
    ice = clamp((abs(lat) - 68) / 16)

    # 大陆：软边掩膜，尺度和真实大陆相当
    land = clamp((cont - 0.478) * 9.0)
    # 海洋：深海 -> 浅海青蓝，叠高频洋流
    d = clamp((0.505 - cont) * 3.4)
    ocean = (6 + 28 * (1 - d), 30 + 78 * (1 - d), 80 + 106 * (1 - d))
    oc = (fbm(u, v, 4, 10, 6, 131) - 0.5) * 0.22
    ocean = tuple(x * (1 + oc) for x in ocean)

    # 陆地：雨林绿 -> 沙漠/澳洲红棕，按干燥度与纬度分布
    dry = clamp((fbm(u, v, 3, 5, 4, 211) - 0.43) * 2.6
                + clamp((abs(lat) - 16) / 48) * 0.55)
    forest, desert = (52, 104, 62), (190, 126, 80)
    landc = tuple(forest[i] * (1 - dry) + desert[i] * dry for i in range(3))
    ridge = clamp((fbm(u, v, 4, 9, 7, 307) - 0.56) * 3.2)
    landc = tuple(x * (1 + ridge * 0.30) for x in landc)

    c = tuple(ocean[i] * (1 - land) + landc[i] * land for i in range(3))

    # 云：经度低频、纬度高频 -> 东西向拉长的旋涡云带
    cloud = (fbm(u, v, 4, 6, 11, 401) + 0.30 * fbm(u, v, 3, 12, 20, 433)) / 1.30
    band = 0.06 * math.sin(lat * math.pi / 19 + 2.2 * fbm(u, v, 2, 4, 3, 461))
    cw = clamp((cloud + band - 0.525) * 5.0)
    cw *= (0.68 + 0.32 * math.cos(lat * math.pi / 180) ** 2)
    c = tuple(c[i] * (1 - cw) + CLOUD[i] * cw for i in range(3))
    c = tuple(c[i] * (1 - ice) + ICE[i] * ice for i in range(3))
    return cap(c)


def mars(u, v):
    """饱和锈红棕 + 暗火山平原，坑与极冠高对比。"""
    lat = 90 - v * 180
    h = fbm(u, v, 4, 4, 2, 57)
    h2 = fbm(u, v, 3, 7, 4, 133)
    base = (146 + 76 * h, 68 + 56 * h, 40 + 36 * h)
    dark = clamp((0.50 - h2) * 3.2) * 0.52
    base = tuple(x * (1 - dark) for x in base)
    cr, rim = craters(u, v, MARS_CR)
    base = tuple(clamp(x + cr * 175 + rim * 82, 0, 255) for x in base)
    ice = clamp((abs(lat) - 76) / 10) * (0.75 + 0.25 * h)
    base = tuple(clamp(x * (1 - ice) + MARS_ICE[i] * ice, 0, 255) for i, x in enumerate(base))
    return cap(base)


def saturn(u, v):
    """暖米黄高频纬向条带，暗赭带 / 亮奶黄带对比更强，含大白斑。"""
    lat = 90 - v * 180
    wobble = (fbm(u, v, 3, 4, 2, 401) - 0.5) * 0.024
    s = (math.sin((v + wobble) * math.pi * 13)
         + 0.50 * math.sin((v + wobble) * math.pi * 27 + 0.8)
         + 0.25 * math.sin((v + wobble) * math.pi * 47 + 1.7))
    s += (fbm(u, v, 3, 6, 3, 503) - 0.5) * 0.42
    t = clamp(0.5 + s * 0.27)
    if t < 0.34:
        c = (116 + 40 * t, 92 + 34 * t, 60 + 26 * t)          # 暗赭带
    elif t < 0.60:
        c = (166 + 44 * t, 142 + 40 * t, 100 + 32 * t)        # 米黄
    else:
        c = (212 + 34 * t, 194 + 30 * t, 148 + 34 * t)        # 亮奶黄
    du = min(abs(u - 0.31), 1 - abs(u - 0.31))
    d = math.sqrt((du / 0.055) ** 2 + ((v - 0.40) / 0.030) ** 2)
    if d < 1.0:
        w = (1 - d) ** 1.2
        c = tuple(c[i] * (1 - w) + STORM[i] * w for i in range(3))
    pole = clamp((abs(lat) - 74) / 16) * 0.34
    c = tuple(x * (1 - pole * 0.30) for x in c)
    return cap(c)


def moon(u, v):
    """高对比中性冷灰：亮高地 / 暗月海 / 锐利坑缘。"""
    h = fbm(u, v, 4, 4, 2, 71)
    base = 92 + 116 * h
    mare = clamp((0.46 - fbm(u, v, 3, 3, 2, 211)) * 3.0)
    base *= (1 - 0.36 * mare)
    cr, rim = craters(u, v, MOON_CR)
    g = clamp(base + cr * 165 + rim * 100, 0, 255)
    return cap((g * 0.94, g * 0.97, g * 1.0))


FUNCS = [earth, mars, saturn, moon]


# ---------------------------------------------------------------- 生成 + 量化
def rgb565(c):
    r, g, b = (int(clamp(x, 0, 255)) for x in c)
    return ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3)


def lum(c):
    return 0.30 * c[0] + 0.59 * c[1] + 0.11 * c[2]


def dist2(a, b):
    return ((a[0] - b[0]) ** 2 * 0.30 + (a[1] - b[1]) ** 2 * 0.59
            + (a[2] - b[2]) ** 2 * 0.11)


def quantize(samples, k, seed):
    """RGB 空间 k-means：亮度分位数初始化 + Lloyd 迭代（子采样加速）。
    多色相聚类能同时保留蓝海 / 绿陆 / 棕沙漠 / 白云这些不同色相簇。"""
    srt = sorted(samples, key=lum)
    pal = [srt[int((j + 0.5) * len(srt) / k)] for j in range(k)]
    sub = samples[::4]
    for _ in range(9):
        acc = [[0.0, 0.0, 0.0, 0] for _ in range(k)]
        for c in sub:
            best, bd = 0, 1e18
            for j, p in enumerate(pal):
                d = dist2(c, p)
                if d < bd:
                    bd, best = d, j
            a = acc[best]
            a[0] += c[0]; a[1] += c[1]; a[2] += c[2]; a[3] += 1
        for j in range(k):
            a = acc[j]
            if a[3]:
                pal[j] = (a[0] / a[3], a[1] / a[3], a[2] / a[3])
    return pal


def main():
    os.makedirs(ASSETS, exist_ok=True)
    palettes, textures = [], []
    for pi, fn in enumerate(FUNCS):
        samples = []
        for y in range(H):
            for x in range(W):
                samples.append(fn(x / W, (y + 0.5) / H))
        pal = quantize(samples, NPC, 1000 + pi)
        palettes.append(pal)
        idx = bytearray(W * H)
        for y in range(H):
            for x in range(W):
                c = samples[y * W + x]
                best, bd = 0, 1e18
                for k, p in enumerate(pal):
                    d = dist2(c, p)
                    if d < bd:
                        bd, best = d, k
                idx[y * W + x] = pi * NPC + best
        textures.append(idx)
        im = Image.new("RGB", (W, H))
        im.putdata([tuple(int(q) for q in pal[i % NPC]) for i in idx])
        im.resize((W * 2, H * 2), Image.NEAREST).save(
            os.path.join(ASSETS, "纹理-%s.png" % ["地球", "火星", "土星", "月球"][pi]))
        print("texture", pi, "palette", len(pal), "max channel",
              round(max(max(p) for p in pal), 1), "bytes", len(idx))

    # 预览：四张等距圆柱展开图拼一张
    sheet = Image.new("RGB", (W * 2, H * 2 + 60), (6, 10, 20))
    for pi, idx in enumerate(textures):
        im = Image.new("RGB", (W, H))
        im.putdata([tuple(int(q) for q in palettes[pi][i - pi * NPC]) for i in idx])
        sheet.paste(im, ((pi % 2) * W, (pi // 2) * (H + 30)))
    sheet.save(os.path.join(ASSETS, "球面纹理-展开图.png"))

    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write("#pragma once\n#include <stdint.h>\n")
        f.write("// 自动生成，请勿手改：gen_textures.py v3 -> 4 张 256x128 索引球面纹理\n")
        f.write("// 真实卫星观感：多色相 k-means 调色板 / 陆海云层高频细节 / 通道上限 240\n")
        f.write("#define TEX_W 256\n#define TEX_H 128\n")
        f.write("#define TEX_LEVELS 40\n")
        f.write("#define TEX_NPC 64\n")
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
