#pragma once
#include <Arduino.h>

// 星球 · 星图指挥台 —— 与既有赛博鱼缸 / 一起捉水母 完全一致的接线
#define TFT_SCLK   12
#define TFT_MOSI   11
#define TFT_DC      9
#define TFT_RST     8
#define TFT_CS     10
#define TFT_BL     -1        // BL 接 3V3 常亮
#define PIN_BOOT    0

#define TFT_W      240
#define TFT_H      240
#define TFT_ROTATION 0
#define TFT_SPI_SPEED 40000000
#define FRAME_MS      40     // 25 FPS

#define AP_SSID "Planetarium"

// RGB565 战术配色
#define C_DEEP      0x0006   // 深空底
#define C_GRID      0x090A   // 极暗网格
#define C_DIM       0x18C6   // 暗青
#define C_CYAN      0x2D9F   // 主青
#define C_BRIGHT    0x5FDF   // 亮青
#define C_AMBER     0xFD20   // 琥珀（锁定）
#define C_WHITE     0xFFFF
#define C_STAR      0xAD75

#define PLANET_CX   120
#define PLANET_CY   106      // 星球略偏上，给下方「星球名字」留位置
