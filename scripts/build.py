#!/usr/bin/env python3
"""Build Planetarium firmware with arduino-cli and stage four flash segments."""
import glob
import hashlib
import os
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKETCH = ROOT / "Planetarium"
BUILD = ROOT / "build"
OUT = ROOT / "docs" / "firmware"
FQBN = "esp32:esp32:esp32s3:FlashSize=16M,PSRAM=opi,PartitionScheme=huge_app"


def find_boot_app0():
    candidates = []
    for base in (os.environ.get("ARDUINO_DIRECTORIES_DATA"),
                 str(Path.home() / "AppData" / "Local" / "Arduino15"),
                 str(Path.home() / ".arduino15")):
        if base:
            candidates += glob.glob(os.path.join(base, "packages", "esp32", "hardware",
                                                 "esp32", "*", "tools", "partitions", "boot_app0.bin"))
    if not candidates:
        raise SystemExit("boot_app0.bin not found; install esp32 core first")
    return Path(sorted(candidates)[-1])


def sha256(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    cli = os.environ.get("ARDUINO_CLI", "arduino-cli")
    cmd = [cli, "compile", "--fqbn", FQBN, "--build-path", str(BUILD),
           "--output-dir", str(BUILD), str(SKETCH)]
    libs = os.environ.get("ARDUINO_LIBS")
    if libs:
        for lib in libs.split(":"):
            cmd += ["--libraries", lib]
    subprocess.run(cmd, check=True)
    OUT.mkdir(parents=True, exist_ok=True)
    parts = [("Planetarium.ino.bootloader.bin", "bootloader.bin", 0),
             ("Planetarium.ino.partitions.bin", "partitions.bin", 0x8000),
             (find_boot_app0(), "boot_app0.bin", 0xe000),
             ("Planetarium.ino.bin", "planetarium.bin", 0x10000)]
    lines = []
    for src, dst, off in parts:
        p = src if isinstance(src, Path) else BUILD / src
        shutil.copyfile(p, OUT / dst)
        lines.append("%s  %s  (%s)" % (sha256(OUT / dst), dst, hex(off)))
    (OUT / "SHA256SUMS.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("staged four segments, sha256:")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
