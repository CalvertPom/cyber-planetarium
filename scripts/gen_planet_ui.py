# -*- coding: utf-8 -*-
"""生成交付界面图：屏幕画面集、总览图（含分棱镜成像对照）、手机控制台示意图、网页离线预览。"""
import os
import re
import shutil
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.abspath(__file__))
AS = os.path.join(ROOT, "assets")
DEST = r"E:\单片机项目\星球\界面图"
os.makedirs(DEST, exist_ok=True)

FP = r"C:\Windows\Fonts\msyh.ttc"
def F(sz, bold=False):
    try: return ImageFont.truetype(r"C:\Windows\Fonts\msyhbd.ttc" if bold else FP, sz)
    except Exception: return ImageFont.load_default()

BG = "#03070d"; PANEL = "#081a28"; LINE = "#1d5a75"
CYAN = "#8fe4ff"; DIM = "#5f9db4"; AMBER = "#ffb454"; WHITE = "#eafcff"

SHOTS = [
    ("屏幕实际画面-地球.png", "screen-earth.png"),
    ("屏幕实际画面-火星.png", "screen-mars.png"),
    ("屏幕实际画面-土星.png", "screen-saturn.png"),
    ("屏幕实际画面-月球.png", "screen-moon.png"),
    ("屏幕实际画面-土星-放大.png", "screen-saturn-zoom.png"),
    ("屏幕实际画面-地球-缩小.png", "screen-earth-wide.png"),
    ("屏幕原始输出-水平镜像.png", "screen-lcd-hmirror.png"),
    ("屏幕实际画面-星图HUD.png", "screen-hud.png"),
]
for a, b in SHOTS:
    shutil.copyfile(os.path.join(AS, a), os.path.join(DEST, b))
shutil.copyfile(os.path.join(AS, "球面纹理-展开图.png"), os.path.join(DEST, "球面纹理-展开图.png"))
print("copied", len(SHOTS) + 1, "images")

# 网页离线预览（直接取 web.h 里的 rawliteral 内容）
web = open(os.path.join(ROOT, "Planetarium", "web.h"), encoding="utf-8").read()
html = re.search(r'R"rawliteral\((.*?)\)rawliteral"', web, re.S).group(1).lstrip("\n")
open(os.path.join(DEST, "网页控制台.html"), "w", encoding="utf-8", newline="\n").write(html)
print("网页控制台.html", len(html), "bytes")


def rr(d, box, r, fill, outline=None, w=1):
    d.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=w)


def ct(d, box, txt, font, fill):
    l, t, r, b = box
    bb = d.textbbox((0, 0), txt, font=font)
    d.text((l + (r - l - (bb[2] - bb[0])) / 2, t + (b - t - (bb[3] - bb[1])) / 2 - bb[1]),
           txt, font=font, fill=fill)


# ---------------- 总览图 ----------------
def overview():
    W, H = 1560, 2110
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    for x in range(0, W, 30): d.line([(x, 0), (x, H)], fill="#0b2230")
    for y in range(0, H, 30): d.line([(0, y), (W, y)], fill="#0b2230")
    d.text((56, 30), "星球 · 分棱镜星图观测台", font=F(40, True), fill=WHITE)
    d.text((58, 88), "PRISM STAR CHART  /  3D PLANET OBSERVER  /  PURE BLACK = TRANSPARENT", font=F(18), fill=DIM)
    d.line([(56, 128), (W - 56, 128)], fill=LINE, width=2)
    cards = [
        ("screen-earth.png", "地球 EARTH", "深蓝海洋 · 绿棕大陆 · 白色云带"),
        ("screen-mars.png", "火星 MARS", "锈红地表 · 柔和晨昏线"),
        ("screen-saturn.png", "土星 SATURN", "条带云顶 · 前后遮挡环系"),
        ("screen-moon.png", "月球 MOON", "月海暗斑 · 密集环形山"),
    ]
    SZ = 560
    for i, (fn, title, sub) in enumerate(cards):
        x = 150 + (i % 2) * (SZ + 30)
        y = 158 + (i // 2) * (SZ + 70)
        src = Image.open(os.path.join(DEST, fn)).convert("RGB").resize((SZ, SZ), Image.LANCZOS)
        im.paste(src, (x, y))
        d.rectangle([x, y, x + SZ, y + SZ], outline=LINE, width=2)
        d.text((x + 2, y + SZ + 8), title, font=F(20, True), fill=AMBER)
        d.text((x + 190, y + SZ + 10), sub, font=F(16), fill=DIM)
    y = 158 + 2 * (SZ + 70) + 8
    d.line([(56, y), (W - 56, y)], fill=LINE, width=1)
    d.text((56, y + 18), "纯黑背景透过分棱镜即透明：画面只有立体自转的星球与下方的名字；手机切目标、放大缩小、切换成像翻转",
           font=F(21), fill=CYAN)
    d.text((56, y + 58), "V2.3 NASA 实测贴图：Blue Marble 陆海云 / 火星镶嵌 / Cassini 条带 / LRO 月面；球外纯黑无光晕",
           font=F(18), fill=DIM)
    # 分棱镜成像对照
    y2 = y + 120
    d.text((56, y2), "分棱镜成像对照 / PRISM IMAGING", font=F(24, True), fill=WHITE)
    d.rectangle((56, y2 + 40, 59, y2 + 68), fill=AMBER)
    SZ2 = 400
    for k, (fn, cap, sub) in enumerate([
        ("screen-lcd-hmirror.png", "① LCD 原始输出", "整帧水平镜像补偿，字左右相反、名字仍在下方"),
        ("screen-earth.png", "② 分棱镜成像后", "字是正的，名字在星球正下方，背景透明")]):
        x = 150 + k * (SZ2 + 60)
        src = Image.open(os.path.join(DEST, fn)).convert("RGB").resize((SZ2, SZ2), Image.LANCZOS)
        im.paste(src, (x, y2 + 90))
        d.rectangle([x, y2 + 90, x + SZ2, y2 + 90 + SZ2], outline=LINE, width=2)
        d.text((x, y2 + 90 + SZ2 + 12), cap, font=F(19, True), fill=AMBER if k == 0 else CYAN)
        d.text((x, y2 + 90 + SZ2 + 40), sub, font=F(14), fill=DIM)
    im.save(os.path.join(DEST, "ui-overview.png"))
    print("ui-overview.png", im.size)


# ---------------- 手机控制台示意 ----------------
def webui():
    W, H = 500, 1340
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    for x in range(0, W, 30): d.line([(x, 0), (x, H)], fill="#0b1c28")
    for y in range(0, H, 30): d.line([(0, y), (W, y)], fill="#0b1c28")
    # header
    rr(d, (14, 14, W - 14, 88), 4, PANEL, LINE)
    d.rectangle((14, 14, 26, 26), outline=AMBER, width=2)
    d.text((30, 22), "星球 · 分棱镜观测台", font=F(20, True), fill=WHITE)
    d.text((30, 54), "PRISM STAR CHART / PLANETARIUM", font=F(11), fill=DIM)
    rr(d, (W - 118, 24, W - 26, 44), 3, "#08251c", "#1d6b58")
    ct(d, (W - 118, 24, W - 26, 44), "SYS ONLINE", F(11), "#4ce0b0")
    # chart（纯黑，只有星球 + 名字）
    rr(d, (14, 100, W - 14, 100 + 444), 4, "#02060c", LINE)
    src = Image.open(os.path.join(DEST, "screen-earth.png")).convert("RGB").resize((444, 444), Image.LANCZOS)
    im.paste(src, (28, 112))
    d.rectangle((28, 112, 472, 556), outline=LINE)
    # bar
    d.text((20, 556), "AP PLANETARIUM", font=F(12), fill=DIM)
    d.text((190, 556), "ZOOM x1.7", font=F(12), fill=DIM)
    d.text((400, 556), "FPS 25", font=F(12), fill=DIM)
    # section
    d.text((30, 594), "SELECT TARGET / 目标切换", font=F(14, True), fill=DIM)
    d.rectangle((20, 594, 23, 612), fill=AMBER)
    for i, (cn, en) in enumerate([("地球", "EARTH"), ("火星", "MARS"), ("土星", "SATURN"), ("月球", "MOON")]):
        x = 20 + i * 116
        on = i == 0
        rr(d, (x, 626, x + 108, 706), 3, "#261d0c" if on else PANEL, AMBER if on else LINE)
        if on: d.rectangle((x, 626, x + 108, 628), fill=AMBER)
        ct(d, (x, 632, x + 108, 652), "0%d" % (i + 1), F(11), "#4a7c94")
        ct(d, (x, 652, x + 108, 682), cn, F(19, True), "#ffd08a" if on else WHITE)
        ct(d, (x, 682, x + 108, 702), en, F(10), DIM)
    # zoom
    d.text((30, 730), "OPTICAL ZOOM / 光学放大", font=F(14, True), fill=DIM)
    d.rectangle((20, 730, 23, 748), fill=AMBER)
    rr(d, (20, 766, 66, 808), 3, PANEL, LINE); ct(d, (20, 766, 66, 808), "-", F(22), CYAN)
    rr(d, (434, 766, 480, 808), 3, PANEL, LINE); ct(d, (434, 766, 480, 808), "+", F(22), CYAN)
    d.line([(76, 787), (424, 787)], fill=LINE, width=3)
    d.line([(76, 787), (260, 787)], fill=AMBER, width=3)
    d.rectangle((252, 777, 268, 797), fill="#102030", outline=AMBER, width=2)
    d.text((20, 816), "WIDE", font=F(11), fill=DIM)
    d.text((180, 816), "拖动滑杆放大，星图与板子同步", font=F(11), fill=DIM)
    d.text((420, 814), "x1.7", font=F(15, True), fill=AMBER)
    # 分棱镜成像
    d.text((30, 852), "PRISM IMAGING / 分棱镜成像", font=F(14, True), fill=DIM)
    d.rectangle((20, 852, 23, 870), fill=AMBER)
    for i, t in enumerate(["不翻转", "水平镜像★", "180° 翻转", "垂直镜像"]):
        x = 20 + i * 116
        on = i == 1
        rr(d, (x, 882, x + 108, 920), 3, "#261d0c" if on else PANEL, AMBER if on else LINE)
        ct(d, (x, 882, x + 108, 920), t, F(12), AMBER if on else CYAN)
    # 棱镜几何校准
    d.text((30, 936), "PRISM CALIBRATION / 棱镜几何校准", font=F(14, True), fill=DIM)
    d.rectangle((20, 936, 23, 954), fill=AMBER)
    for i, (lab, val) in enumerate([("垂直拉伸", "100%"), ("画面上下", "0")]):
        yy = 968 + i * 46
        d.text((20, yy + 6), lab, font=F(12), fill="#5f8ba3")
        rr(d, (110, yy + 10, 400, yy + 14), 2, "#1d5a75")
        d.ellipse((240, yy + 3, 258, yy + 21), fill=AMBER)
        d.text((430, yy + 4), val, font=F(12), fill=AMBER)
    rr(d, (20, 1062, 480, 1100), 3, "#261d0c", "#6b5326")
    ct(d, (20, 1062, 480, 1100), "恢复默认校准", F(13), AMBER)
    # system
    d.text((30, 1120), "SYSTEM / 系统", font=F(14, True), fill=DIM)
    d.rectangle((20, 1120, 23, 1138), fill=AMBER)
    for i, t in enumerate(["自转 AUTO", "星图 HUD OFF", "扫描"]):
        x = 20 + i * 156
        rr(d, (x, 1150, x + 148, 1188), 3, PANEL, "#6b5326" if i == 2 else LINE)
        ct(d, (x, 1150, x + 148, 1188), t, F(13), AMBER if i == 2 else CYAN)
    d.line([(20, 1208), (480, 1208)], fill="#14384a")
    d.text((20, 1218), "纯黑背景经分棱镜就是透明，只悬浮星球与下方名字", font=F(12), fill="#5f8ba3")
    d.text((20, 1242), "默认水平镜像 ★：一次反射棱镜只做左右镜像，字正", font=F(12), fill="#5f8ba3")
    d.text((20, 1266), "斜看棱镜会压扁球体：拉伸/上下滑杆实时校准", font=F(12), fill="#5f8ba3")
    d.text((20, 1290), "板子热点 Planetarium（无密码）→ 浏览器 192.168.4.1", font=F(12), fill="#5f8ba3")
    d.text((20, 1314), "BOOT 键短按切下一颗星球，长按开关自转", font=F(12), fill="#5f8ba3")
    im.save(os.path.join(DEST, "web-ui.png"))
    print("web-ui.png", im.size)


overview()
webui()
