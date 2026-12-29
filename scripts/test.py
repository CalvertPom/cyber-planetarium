#!/usr/bin/env python3
"""Static consistency checks for the Planetarium repository."""
from pathlib import Path
import json
import os
import re

root = Path(__file__).resolve().parents[1]
ino = (root / "Planetarium" / "Planetarium.ino").read_text(encoding="utf-8")
cfg = (root / "Planetarium" / "config.h").read_text(encoding="utf-8")
web = (root / "Planetarium" / "web.h").read_text(encoding="utf-8")
tex = (root / "Planetarium" / "textures.h").read_text(encoding="utf-8")
readme = (root / "README.md").read_text(encoding="utf-8")
guide = (root / "docs" / "星球-从买到玩.html").read_text(encoding="utf-8")
manifest = json.loads((root / "docs" / "manifest.json").read_text(encoding="utf-8"))
bat = (root / "firmware" / "一键烧录.bat").read_bytes()
errors = []


def check(cond, msg):
    if not cond:
        errors.append(msg)


for name, value in {"TFT_SCLK": 12, "TFT_MOSI": 11, "TFT_RST": 8, "TFT_DC": 9, "TFT_CS": 10}.items():
    check(re.search(r"#define\s+" + name + r"\s+" + str(value) + r"\b", cfg), "config.h pin mismatch: " + name)
for pin in (12, 11, 8, 9, 10):
    check("GPIO%d" % pin in readme, "README missing GPIO%d" % pin)
check('AP_SSID "Planetarium"' in cfg, "Wrong AP SSID")
# V2.0 imaging + V2.1 pixel byte order + V2.2/V2.3 texture & lighting
check("flipMode  = 1" in ino, "default flip must be horizontal mirror (1)")
check("horizontal mirror" in ino, "prism log should state horizontal mirror")
check("flipMode = 1; prismWarp" in ino, "cal reset must restore flip=1")
check("S.flip=1" in web.replace(" ", ""), "web default flip must be 1")
check("水平镜像 ★" in web, "web should mark horizontal mirror as recommended")
for token in ("limbDark", "specAmp", "powf(dot, 0.82f)", "atmoAmt", "0.06f + (float)l",
              "TEX_LEVELS - 1", "prismWarp", "prismShift", "xLut", "yLut"):
    check(token in ino, "Missing implementation token: " + token)
check("#define TEX_LEVELS 40" in tex, "texture brightness levels should be 40")
for act in ("act=planet&id=", "act=zoom&v=", "act=flip&v=", "act=warp&v=", "act=shift&v=", "act=cal"):
    check(act in web or act in ino, "Missing action: " + act)
check("整帧水平镜像补偿" in guide and "flip=1" in guide, "guide must describe horizontal mirror / flip=1")
check("__builtin_bswap16" in ino, "frameOut must byteswap RGB565 for SPI.writeBytes()")
check("字节序错位" in guide and "frameOut()" in guide, "guide must document V2.1 byte-order root cause")
check("pixel format: fb little-endian" in ino, "serial log must state pixel format")
check("TEX_NPC" in tex and "TEX_PALETTE[256]" in tex, "v3 texture must be 64 colors x 4 planets")
check("4 * TEX_NPC" in ino, "shadeLut must cover the full 256-color palette")
check("0.82f" in ino and "0.78f" in ino, "v3 lighting constants required")
check("edgeMap[i] = 0;" in ino and "0.90f" in ino, "V2.3 must remove outer halo and keep thin limb")
check("NASA" in tex and "MEDIANCUT" in tex, "textures.h must be generated from NASA maps")
check((root / "textures_src" / "来源说明.txt").is_file(), "NASA texture attribution required")
check("PALB64" in web and "TEXB64" in web, "web canvas must embed the real texture data")
check("V2.3" in readme and "CC BY 4.0" in readme, "README must document V2.3 texture license")
check(bat.startswith(b"@echo off") and b"\r\n" in bat and b"chcp 936" in bat and b"%~dp0" in bat,
      "bat must be GBK + CRLF + chcp 936 + %~dp0")
try:
    bat.decode("gbk")
except UnicodeDecodeError:
    errors.append("bat is not GBK decodable")
parts = manifest["builds"][0]["parts"]
check([p["offset"] for p in parts] == [0, 32768, 57344, 65536], "manifest offsets mismatch")
for p in parts:
    check((root / "docs" / p["path"]).exists(), "manifest missing " + p["path"])
for img in ("ui-overview.png", "screen-earth.png", "screen-mars.png", "screen-saturn.png",
            "screen-moon.png", "web-ui.png", "screen-lcd-hmirror.png", "字节序故障复现.png"):
    check((root / "docs" / "images" / img).exists(), "missing interface image: " + img)
check(len(list((root / "docs" / "firmware").glob("*.bin"))) == 4, "four flash segments required")
check((root / "firmware" / "planetarium-merged-16MB.bin").stat().st_size == 16777216, "merged image must be 16MB")
if errors:
    print("FAIL:")
    for e in errors:
        print(" -", e)
    raise SystemExit(1)
print("OK: pins, flip=1, lighting, images, manifest, firmware, bat encoding are consistent")
