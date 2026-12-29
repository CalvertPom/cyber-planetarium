# 烧录说明 · 星球 Planetarium

## 路线 A：一键烧录（推荐，Windows）
下载 Release 里的 `星球-一键包.zip`，解压到任意路径（中文、带空格都行），双击 `一键烧录.bat`，
输入 COM 口（直接回车用 COM3），出现 `Hash of data verified` 即完成。包内自带 esptool.exe 与 16MB 合并镜像，
不用装 Python / 驱动以外的任何东西。

## 路线 B：Flash Download Tool 普通烧录
芯片 ESP32-S3 / Flash 16MB / SPI MODE DIO / SPI SPEED 80MHz，Develop 模式，四行全勾：

| 地址 | 文件 |
| --- | --- |
| `0x0` | `bootloader.bin` |
| `0x8000` | `partitions.bin` |
| `0xe000` | `boot_app0.bin` |
| `0x10000` | `planetarium.bin` |

也可以只勾第一行、文件换成 `planetarium-merged-16MB.bin`（地址 `0x0`），与一键 bat 完全等价，二选一。

## 命令行
```
esptool.exe --chip esp32s3 --port COM3 --baud 460800 --before default_reset --after hard_reset write_flash --flash_mode dio --flash_size 16MB --flash_freq 80m 0x0 planetarium-merged-16MB.bin
```

## 源码编译
Arduino-ESP32 3.2.1-cn，安装 Adafruit GFX / ST7735-ST7789 / BusIO 库后：
```
python3 scripts/build.py
# 或
arduino-cli compile --fqbn "esp32:esp32:esp32s3:FlashSize=16M,PSRAM=opi,PartitionScheme=huge_app" --build-path build Planetarium
```

## 烧录完
手机连热点 `Planetarium`（无密码）→ `http://192.168.4.1`。
默认 `flip=1`（水平镜像），`/a?act=cal` 可一键恢复棱镜校准；`/s` 状态含 `flip/warp/shift`。
