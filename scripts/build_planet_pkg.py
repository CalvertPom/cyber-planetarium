# -*- coding: utf-8 -*-
"""组装 E:\\单片机项目\\星球 交付目录与一键包 zip。"""
import hashlib
import os
import shutil
import subprocess
import sys
import zipfile

ROOT = os.path.dirname(os.path.abspath(__file__))
WS = os.path.dirname(ROOT)
DEST = r"E:\单片机项目\星球"
PKG = os.path.join(DEST, "星球-一键包")
REF = r"E:\单片机项目\一起捉水母\一起捉水母-一键包"
BUILD = os.path.join(WS, "build_planet")
SRC = os.path.join(ROOT, "Planetarium")


def w(path, text, enc="utf-8"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    data = text.encode(enc)
    if enc.lower() in ("gbk", "cp936", "gb2312"):
        data = data.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
    open(path, "wb").write(data)


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def cp(a, b):
    os.makedirs(os.path.dirname(b), exist_ok=True)
    shutil.copyfile(a, b)


# ---------- 目录 ----------
for d in (DEST, PKG, os.path.join(PKG, "firmware"), os.path.join(PKG, "源码"),
          os.path.join(PKG, "界面图"), os.path.join(PKG, "工具下载"), os.path.join(DEST, "界面图")):
    os.makedirs(d, exist_ok=True)

# ---------- 固件 ----------
merged = os.path.join(BUILD, "Planetarium.ino.merged.bin")
cp(merged, os.path.join(PKG, "planetarium-merged-16MB.bin"))
FOUR = [("bootloader.bin", "Planetarium.ino.bootloader.bin", "0x0"),
        ("partitions.bin", "Planetarium.ino.partitions.bin", "0x8000"),
        ("boot_app0.bin", os.path.join(REF, "firmware", "boot_app0.bin"), "0xe000"),
        ("planetarium.bin", "Planetarium.ino.bin", "0x10000")]
lines = []
for out, src, addr in FOUR:
    a = src if os.path.isabs(src) else os.path.join(BUILD, src)
    cp(a, os.path.join(PKG, "firmware", out))
    lines.append("%s  %s  (%s)" % (sha(os.path.join(PKG, "firmware", out)), out, addr))
lines.append("%s  planetarium-merged-16MB.bin  (0x0)" % sha(os.path.join(PKG, "planetarium-merged-16MB.bin")))
w(os.path.join(PKG, "firmware", "SHA256SUMS.txt"), "\n".join(lines) + "\n")

w(os.path.join(PKG, "firmware", "烧录地址与设置.txt"), """星球 · 星图指挥台  四段固件烧录说明
================================
芯片：ESP32-S3 / Flash 16MB / SPI MODE DIO / SPI SPEED 80MHz
工具：Flash Download Tool 3.9.11（工具下载/ 里有官方与镜像地址）
模式：Develop（不是 Factory）

地址        文件
0x0         bootloader.bin
0x8000      partitions.bin
0xe000      boot_app0.bin
0x10000     planetarium.bin

四行全部勾选，波特率可用 460800，COM 口按设备管理器里的填。
也可以只勾第一行、文件换成上一级目录的 planetarium-merged-16MB.bin（地址 0x0），
与一键烧录.bat 完全等价，二选一即可，不要两种都烧。

SHA256SUMS.txt 可核对固件完整性。
""", "gbk")

# ---------- 工具 ----------
cp(os.path.join(WS, "cyber-jellyfish", "firmware", "esptool.exe"), os.path.join(PKG, "esptool.exe"))
for fn in os.listdir(os.path.join(REF, "工具下载")):
    cp(os.path.join(REF, "工具下载", fn), os.path.join(PKG, "工具下载", fn))

# ---------- 一键烧录 bat（GBK + CRLF + chcp 936 + %~dp0） ----------
w(os.path.join(PKG, "一键烧录.bat"), """@echo off
chcp 936 >nul 2>nul
setlocal
title 星球 Planetarium - 一键烧录
echo ============================================
echo   星球 · 分棱镜星图观测台  一键烧录
echo   ESP32-S3-N16R8 + ST7789 240x240
echo ============================================
echo.
set "PORT=COM3"
set /p "PORT=请输入板子的 COM 口（直接回车用 COM3）："
echo.
echo [1/1] 正在烧录整片 16MB 镜像到 %PORT%，约 1 分钟……
"%~dp0esptool.exe" --chip esp32s3 --port %PORT% --baud 460800 --before default_reset --after hard_reset write_flash --flash_mode dio --flash_size 16MB --flash_freq 80m 0x0 "%~dp0planetarium-merged-16MB.bin"
if errorlevel 1 (
  echo.
  echo [失败] 烧录没成功：确认板子插好、用的是能传数据的 Type-C 线、COM 口填对了。
  pause
  exit /b 1
)
echo.
echo 完成！板子重启后：
echo   手机连 WiFi 热点 Planetarium（无密码）
echo   浏览器打开 http://192.168.4.1
echo   纯黑背景经分棱镜即透明，只有星球与下方的名字
echo   切换 地球 / 火星 / 土星 / 月球，滑杆放大缩小
echo   默认整帧水平镜像补偿，字在棱镜里看是正的
echo   球被压扁/偏位：网页「棱镜几何校准」两条滑杆实时调
echo   BOOT 键：短按切下一颗星球，长按开关自转
echo.
pause
""", "gbk")

w(os.path.join(PKG, "先看我.txt"), """星球 · 分棱镜星图观测台  一键包
================================

【最省事】双击「一键烧录.bat」，输入板子的 COM 口（直接回车用 COM3），
等出现 Hash of data verified 就好了，不用装任何东西。

【烧录完怎么玩】
1. 板子重启后屏幕是纯黑背景（透过分棱镜就是透明），中央悬浮一颗
   会自转的立体星球，球体正下方是中文名 + 英文名。
2. 手机 WiFi 连热点 Planetarium（无密码），提示无互联网时选「保持连接」。
3. 浏览器打开 http://192.168.4.1
4. 点四张卡片切换地球 / 火星 / 土星 / 月球；拖滑杆或按 +/- 放大缩小；
   可开关自转与星图 HUD（默认关闭以保持纯黑透明）。
5. 「PRISM IMAGING / 分棱镜成像」默认「水平镜像 ★」：一次反射式棱镜做
   左右（水平）镜像（不是 180 度旋转、也不是上下镜像），板子已做整帧
   水平镜像补偿，透过棱镜看到的字是正的、名字在星球下方。若棱镜装法
   不同（字上下颠倒就改选垂直镜像），在这里换一种。
6. 斜着看棱镜会把球压扁、像会偏下：用「PRISM CALIBRATION / 棱镜几何
   校准」的垂直拉伸与画面上下两条滑杆实时调，直到球正圆、名字在中央；
   「恢复默认校准」可一键还原。
7. 板子 BOOT 键：短按切下一颗星球，长按开关自转。

【其它】
· 想用官方图形工具：看 firmware/烧录地址与设置.txt 和《星球-从买到玩.html》第 5 节。
· 界面图/ 里有四颗星球（NASA 真实贴图）的实际屏幕画面、V2.1 字节序故障复现对照、LCD 水平镜像原始输出对照、
  放大对比、可选星图 HUD、总览与手机控制台示意。
· 源码/ 里是完整 Arduino 工程、NASA 贴图来源与授权说明、纹理/字模/画面预览生成脚本。
· 包可以解压到任何路径（中文、带空格都行），bat 不会乱码。

硬件：ESP32-S3-N16R8（16MB Flash + 8MB PSRAM）+ ST7789 240x240 1.54 寸屏
接线：SCK=12 MOSI=11 CS=10 DC=9 RST=8 BL/VCC=3V3 GND=GND
""", "gbk")

# ---------- 界面图 ----------
for fn in os.listdir(os.path.join(DEST, "界面图")):
    if fn.endswith(".html"):
        continue
    cp(os.path.join(DEST, "界面图", fn), os.path.join(PKG, "界面图", fn))
for fn in ("wiring.svg", "flash-tool.svg", "typec-cable.svg", "dupont-howto.svg"):
    a = os.path.join(REF, "界面图", fn)
    if os.path.exists(a):
        cp(a, os.path.join(PKG, "界面图", fn))
        cp(a, os.path.join(DEST, "界面图", fn))

# ---------- 源码 ----------
for fn in ("Planetarium.ino", "config.h", "web.h", "textures.h", "font_ascii.h", "font_cn.h"):
    cp(os.path.join(SRC, fn), os.path.join(PKG, "源码", fn))
for fn in ("gen_textures.py", "gen_font.py", "gen_preview.py", "gen_planet_ui.py", "gen_planet_doc.py"):
    cp(os.path.join(ROOT, fn), os.path.join(PKG, "源码", fn))
cp(os.path.join(ROOT, "textures_src", "来源说明.txt"), os.path.join(PKG, "源码", "贴图来源说明.txt"))
w(os.path.join(PKG, "源码", "编译烧录说明.txt"), """星球 · 星图指挥台  源码编译说明
================================
环境：Arduino-ESP32 3.2.1-cn（esp32:esp32 板卡包），Arduino CLI 或 Arduino IDE 均可。
板卡：ESP32S3 Dev Module
参数：Flash Size=16MB(128Mb) / PSRAM=OPI PSRAM / Partition Scheme=Huge APP
接线：SCK=12 MOSI=11 CS=10 DC=9 RST=8 BL=-1（接 3V3 常亮）

Arduino CLI 命令（在含 tools/arduino-cli.exe 的工作区执行）：
tools\\arduino-cli.exe compile --fqbn "esp32:esp32:esp32s3:FlashSize=16M,PSRAM=opi,PartitionScheme=huge_app" --libraries "C:/Users/Administrator/AppData/Local/Arduino15/libraries" --build-path build_planet cyber-planet/Planetarium

合并镜像在 build_planet/Planetarium.ino.merged.bin，用 esptool 写 0x0：
esptool.exe --chip esp32s3 --port COM3 --baud 460800 --before default_reset --after hard_reset write_flash --flash_mode dio --flash_size 16MB --flash_freq 80m 0x0 Planetarium.ino.merged.bin

生成脚本（Python 3 + Pillow）：
  gen_textures.py  -> Planetarium/textures.h   四张 256x128 NASA 贴图索引纹理 + 256 色调色板
                     （读 textures_src/ 下 2k_*.jpg，并给网页注入 128x64 精简贴图）
  gen_font.py      -> font_ascii.h / font_cn.h 5x7 ASCII 与 16x16 中文点阵
  gen_preview.py   -> assets/屏幕实际画面-*.png 与固件同算法的画面预览
  gen_planet_ui.py -> 交付界面图（总览、手机控制台示意）
  gen_planet_doc.py-> 《星球-从买到玩.html》

AP 热点 Planetarium（无密码）-> http://192.168.4.1
接口：/s 状态（含 flip/warp/shift）；/a?act=planet&id=0..3；/a?act=zoom&v=0..6；
      /a?act=spin&on=0|1；/a?act=hud&on=0|1；/a?act=flip&v=0..3；
      /a?act=warp&v=100..220；/a?act=shift&v=-60..60；/a?act=cal；/a?act=scan

分棱镜成像：屏幕纯黑即透明；一次反射式分棱镜做的是左右（水平）镜像（不是 180 度旋转，
180 度 = 水平镜像 + 垂直镜像两次），所以逻辑画面（棱镜成像后所见）在推屏前
按 flipMode 做整帧补偿：0 不翻转 / 1 水平镜像（默认）/ 2 180 度 / 3 垂直镜像。
星球名字居中画在球体正下方，与整帧一起翻转，所以透过棱镜字正、名字在下。
棱镜几何校准：prismWarp 100..220% 垂直预拉伸抵消斜板透视压扁，prismShift
-60..60px 垂直平移把虚像挪进棱镜窗口，xLut/yLut 查表实现，25 FPS 无开销。
""", "gbk")

# ---------- 外层 README 与说明 ----------
w(os.path.join(DEST, "README.md"), """# 星球 · 分棱镜星图观测台 (Planetarium / Prism Star Chart)

ESP32-S3-N16R8 + ST7789 240×240 的**分棱镜 3D 星球观测台**：屏幕纯黑在棱镜里就是透明，
画面只有一颗按太空实拍观感渲染、自然自转的立体星球，名字居中显示在球体正下方。

- **热点**：`Planetarium`（无密码）→ `http://192.168.4.1`
- **四颗星球**：地球（深蓝海洋 / 绿棕大陆 / 白色旋涡云带）、火星（锈红 + 极冠撞击坑）、
  土星（条带 + 前后遮挡环系与卡西尼缝）、月球（月海 + 环形山）
- **V2.0 成像修复**：一次反射式棱镜只做左右（水平）镜像，默认 `flip=1` 整帧**水平镜像补偿**；
  上一版误按垂直镜像补偿导致 H∘V=180°、字倒且名字跑到球上方。网页可选 不翻转 / 水平镜像 ★ / 180° / 垂直镜像，
  另有**棱镜几何校准**（垂直拉伸、画面上下）
- **V2.1 颜色修复（真正根因）**：之前彩虹油膜色不是分棱镜色散，而是帧缓冲字节序错位——
  本项目颜色常量为标准小端 RGB565，推屏却走 `writePixels(..., true, true)` 的不交换分支（ESP32 硬 SPI 用
  `SPI.writeBytes()`），其他项目用 `BSWAP16` 存大端。整帧字节互换把亮度低位搬到 R/G 高位，明暗渐变旋成色相渐变。
  现于 `frameOut()` 统一 `__builtin_bswap16`，与既有项目一致；直接看 LCD 也是正常颜色
- **V2.3 真实行星贴图（本次）**：不再用程序化噪声编颜色。球面纹理换成 **Solar System Scope
  （CC BY 4.0）整理的 NASA / USGS / ESA 公开行星测绘成果**：地球 = Blue Marble 陆海冰真彩色 +
  云层掩膜（可辨认非洲、阿拉伯半岛与纬向旋涡云带）、火星全球彩色镶嵌、Cassini 土星纬向条带、
  LRO/Clementine 月面反照率。2048×1024 等距圆柱 → 256×128 → 每星球 64 色 MEDIANCUT 量化，
  手机网页 canvas 用同数据源 128×64 精简版。来源与授权见 `源码/贴图来源说明.txt`
- **V2.3 去掉球外光晕（本次）**：`r2 ≥ 1` 的球外区域一律纯黑，实拍视频里「一圈外围多余的青蓝光」
  就是旧版画的大气光晕；只保留球内 `r2 > 0.90` 的极薄临边大气（峰值 2.4），月球几乎没有
- **立体光照**：球面朗伯明暗 0.82 次幂 + 柔和临边昏暗 + 镜面太阳反光，40 级亮度消除同心色带
- **手机操作**：四张目标卡片、光学放大滑杆/±按钮（7 档，x1.0~x2.3）、自转开关、
  成像翻转、可选星图 HUD、扫描；canvas 显示棱镜成像后的画面
- **BOOT 键**：短按切下一颗星球，长按开关自转
- **3D 实现**：球面法线 → 等距圆柱投影纹理 → 强朗伯明暗 + 临边昏暗 + 镜面太阳反光 → 迎光侧
  球内薄临边大气（球外纯黑）；自转等价于经度平移，球面映射/光照/大气预缓存，每帧只查表，240×240 全屏 23~25 FPS
- **可选星图**（默认关闭）：深空星云、闪烁恒星、星座连线、战术网格、同心轨道虚线圆、
  方位刻度、四角锁定括号、十字准星、雷达扫掠、扫描线

## 目录
| 路径 | 内容 |
| --- | --- |
| `星球-一键包/` | 给朋友的一键烧录包（esptool + 16MB 合并镜像 + 四段固件 + 界面图 + 源码） |
| `星球-一键包.zip` | 同上压缩包 |
| `星球-从买到玩.html` | 从买配件、接线、烧录到手机操作与分棱镜成像的图文指引 |
| `界面图/` | 四颗星球实际画面（NASA 贴图）、LCD 水平镜像原始输出对照、缩放对比、可选星图 HUD、总览图、手机控制台示意、NASA 贴图展开图、V2.1 字节序故障复现对照、网页离线预览 |
| `planetarium-source/` | 完整 Arduino 工程与生成脚本 |
| `cyber-planetarium/` | GitHub 同步仓库（源码、CI、Pages、Release）：https://github.com/CalvertPom/cyber-planetarium |

## 硬件与编译
接线：`SCK=12 MOSI=11 CS=10 DC=9 RST=8 BL/VCC=3V3 GND=GND`
编译参数：`esp32:esp32:esp32s3:FlashSize=16M,PSRAM=opi,PartitionScheme=huge_app`，
合并镜像写 `0x0`。详见 `星球-一键包/源码/编译烧录说明.txt`。

GitHub：https://github.com/CalvertPom/cyber-planetarium · 在线烧录页：https://calvertpom.github.io/cyber-planetarium/
""")

# ---------- 文档 ----------
sys.path.insert(0, ROOT)
import gen_planet_doc  # noqa: E402  生成两份《从买到玩》

# ---------- zip ----------
zpath = os.path.join(DEST, "星球-一键包.zip")
with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
    for base, _, files in os.walk(PKG):
        for fn in files:
            p = os.path.join(base, fn)
            z.write(p, os.path.join("星球-一键包", os.path.relpath(p, PKG)))

print("=== 交付校验 ===")
bat = open(os.path.join(PKG, "一键烧录.bat"), "rb").read()
print("bat GBK:", bool(bat.decode("gbk")), "CRLF:", bat.count(b"\r\n") == bat.count(b"\n"),
      "chcp936:", b"chcp 936" in bat, "dp0:", b"%~dp0" in bat)
print("merged sha256:", sha(os.path.join(PKG, "planetarium-merged-16MB.bin")))
print("merged == build:", open(merged, "rb").read() == open(os.path.join(PKG, "planetarium-merged-16MB.bin"), "rb").read())
print("four files:", [f for f in os.listdir(os.path.join(PKG, "firmware")) if f.endswith(".bin")])
print("ui images:", len([f for f in os.listdir(os.path.join(PKG, "界面图")) if f.endswith(".png")]))
print("zip size: %.2f MB" % (os.path.getsize(zpath) / 1048576))
