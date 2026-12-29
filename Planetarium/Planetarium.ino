/*
 * 星球 · 分棱镜星图观测台 (Planetarium / Prism Star Chart)
 * ESP32-S3-N16R8 + ST7789 240x240（BL 接 3V3，无触摸）
 *
 * 显示约定（分棱镜成像）：屏幕纯黑在分棱镜里就是透明，所以默认背景全黑、
 * 画面里只有一颗自转的立体 3D 星球，星球名字居中显示在球体下方。
 * 分棱镜会把画面做<b>一次反射 = 水平（左右）镜像</b>（不是 180° 旋转、也不是上下镜像），
 * 故输出到 LCD 前对整帧做水平镜像补偿（flipMode 可选 不翻转 / 水平镜像 / 180° / 垂直镜像），
 * 这样透过棱镜看到的字是正的、名字在星球下方。手机 canvas 显示的是「棱镜成像后」的画面。
 *
 * 3D 观察：逐像素球面法线 + 等距圆柱投影纹理采样 + 强朗伯明暗 + 临边昏暗 + 镜面太阳反光的
 * 立体光照 + 迎光侧大气辉光/球外光晕，夜面近黑（地球有稀疏城市灯光）；
 * 纹理用低频大色块、窄色相、不过曝的配色；帧缓冲内是标准小端 RGB565，
 * 推屏前在 frameOut() 统一转大端（少这一步会整帧字节错位、明暗渐变变彩虹色相环）；
 * 自然状态持续自转（各星球自转速度/轴倾角不同）；土星有前后遮挡的环系与卡西尼缝。
 * 因为光源固定在观察坐标系、自转只是经度平移，球面映射/光照/大气可全部预缓存：
 * 每帧只需 u = uMap + 自转偏移 的查表，所以 240x240 全屏 3D 也能跑满 25 FPS。
 *
 * 手机连热点 Planetarium -> http://192.168.4.1 ：
 *   切换 地球 / 火星 / 土星 / 月球，放大缩小、自转、成像翻转、可选战术星图 HUD。
 *
 * 可选星图：深空星云 + 闪烁恒星 + 星座连线 + 战术网格 + 同心轨道虚线圆 +
 * 方位刻度 + 四角锁定括号 + 旋转扫掠 + 扫描线 + 目标数据面板（默认关闭）。
 */
#include <SPI.h>
#include <Adafruit_GFX.h>
#include <Adafruit_ST7789.h>
#include <esp_heap_caps.h>
#include <WiFi.h>
#include <WebServer.h>
#include <math.h>
#include "config.h"
#include "textures.h"
#include "font_ascii.h"
#include "font_cn.h"
#include "web.h"

Adafruit_ST7789 tft(&SPI, TFT_CS, TFT_DC, TFT_RST);
WebServer server(80);

#define FB_SIZE ((size_t)TFT_W * TFT_H)
#define LV_OUT  255                     // 球外哨兵
#define PI_F    3.14159265f

static uint16_t* fb = nullptr;          // 整帧 RGB565（内部 RAM，逻辑画面 = 棱镜成像后所见）
static uint16_t* pushBuf = nullptr;     // 成像翻转后的推屏缓冲（PSRAM）
static uint16_t* bgLayer = nullptr;     // 可选星图：静态深空 + 星图底纹（PSRAM）
static uint8_t*  uMap = nullptr;        // 球面经度索引（PSRAM）
static uint8_t*  vMap = nullptr;        // 球面纬度索引（PSRAM）
static uint8_t*  lvMap = nullptr;       // 朗伯亮度级（PSRAM）
static uint8_t*  edgeMap = nullptr;     // 边缘大气强度 0..15（PSRAM）
static uint16_t  shadeLut[128][TEX_LEVELS];   // 调色板 x 亮度级预烘焙

struct RingPx { uint16_t off; uint16_t color; uint8_t nearSide; };
#define MAX_RING 12000
static RingPx* ringPx = nullptr;
static int ringCount = 0;

// ---------------- 星球数据 ----------------
struct PlanetInfo {
  const char* en;
  const char* cn;      // UTF-8，中文点阵按 CN_CHARS 索引
  const char* cls;
  const char* dia;
  const char* rot;
  const char* dist;
  float spin;          // rad/s（视觉自转速度）
  float tilt;          // 轴倾角（视觉）
  float spec;          // 镜面太阳反光强度（地球海洋最强，月球几乎无）
  uint16_t atmo;       // 边缘大气色
  uint8_t atmoAmt;     // 边缘大气强度倍率 0..8（月球无大气）
  bool ring;
};
//        英文名   中文   分类          直径       自转      距离      spin  tilt  spec  atmo   大气 环
static const PlanetInfo PLANETS[4] = {
  {"EARTH",  "地球", "TERRESTRIAL", "12742 KM", "23.93 H", "1.000 AU", 0.235f, -0.30f, 0.52f, 0x4BDF, 8, false},
  {"MARS",   "火星", "TERRESTRIAL",  "6779 KM", "24.62 H", "1.524 AU", 0.225f, -0.26f, 0.11f, 0xED4F, 5, false},
  {"SATURN", "土星", "GAS GIANT",  "116460 KM", "10.66 H", "9.583 AU", 0.330f, -0.44f, 0.16f, 0xF7B0, 6, true },
  {"MOON",   "月球", "SATELLITE",   "3474 KM", "655.7 H", "0.0026 AU",0.130f, -0.12f, 0.04f, 0x94B5, 2, false},
};

static const int ZOOM_STEPS[] = {42, 52, 62, 72, 82, 92, 100};
#define ZOOM_N 7

static int   curPlanet   = 0;
static int   zoomIdx     = 3;
static float rotAngle    = 0.0f;
static bool  autoRotate  = true;
static bool  hudOn       = false;       // 纯黑背景（棱镜透明），星图 HUD 仅按需开启
static uint8_t flipMode  = 1;           // 分棱镜成像补偿：0 不翻转 1 水平镜像 2 180° 3 垂直镜像
                                        // 一次反射式分棱镜 = 水平（左右）镜像，故默认 1；
                                        // 若误用垂直镜像，H∘V=180°，名字会跑到球上方且整个倒过来
static uint8_t prismWarp = 100;         // 垂直预拉伸(%): 补偿斜板小角度观察造成的压扁，100=不补偿
static int8_t  prismShift= 0;           // 逻辑画面垂直平移(px): 把成像挪到棱镜窗口中央
static uint32_t noticeMs = 0;
static char  notice[24]  = "";
static uint32_t fpsMs    = 0;
static int   fpsCount    = 0;
static int   fpsValue    = 0;

// ---------------- 基础绘制（写到指定缓冲） ----------------
static inline void px(uint16_t* b, int x, int y, uint16_t c) {
  if ((unsigned)x < TFT_W && (unsigned)y < TFT_H) b[y * TFT_W + x] = c;
}
static void hline(uint16_t* b, int x0, int x1, int y, uint16_t c) {
  if (y < 0 || y >= TFT_H) return;
  if (x0 < 0) x0 = 0;
  if (x1 >= TFT_W) x1 = TFT_W - 1;
  for (int x = x0; x <= x1; x++) b[y * TFT_W + x] = c;
}
static void vline(uint16_t* b, int x, int y0, int y1, uint16_t c) {
  if (x < 0 || x >= TFT_W) return;
  if (y0 < 0) y0 = 0;
  if (y1 >= TFT_H) y1 = TFT_H - 1;
  for (int y = y0; y <= y1; y++) b[y * TFT_W + x] = c;
}
static void dline(uint16_t* b, int x0, int y0, int x1, int y1, uint16_t c) {
  int dx = abs(x1 - x0), sx = x0 < x1 ? 1 : -1;
  int dy = -abs(y1 - y0), sy = y0 < y1 ? 1 : -1;
  int err = dx + dy;
  while (true) {
    px(b, x0, y0, c);
    if (x0 == x1 && y0 == y1) break;
    int e2 = 2 * err;
    if (e2 >= dy) { err += dy; x0 += sx; }
    if (e2 <= dx) { err += dx; y0 += sy; }
  }
}
static void rect(uint16_t* b, int x0, int y0, int x1, int y1, uint16_t c) {
  hline(b, x0, x1, y0, c); hline(b, x0, x1, y1, c);
  vline(b, x0, y0, y1, c); vline(b, x1, y0, y1, c);
}
static void fillrect(uint16_t* b, int x0, int y0, int x1, int y1, uint16_t c) {
  if (x0 < 0) x0 = 0; if (y0 < 0) y0 = 0;
  if (x1 >= TFT_W) x1 = TFT_W - 1; if (y1 >= TFT_H) y1 = TFT_H - 1;
  for (int y = y0; y <= y1; y++) hline(b, x0, x1, y, c);
}
// 半透明压暗（用于 HUD 面板底）
static void dimrect(uint16_t* b, int x0, int y0, int x1, int y1, uint8_t q) {
  for (int y = max(y0, 0); y <= min(y1, TFT_H - 1); y++)
    for (int x = max(x0, 0); x <= min(x1, TFT_W - 1); x++) {
      uint16_t c = b[y * TFT_W + x];
      uint8_t r = (c >> 11) & 31, g = (c >> 5) & 63, bl = c & 31;
      b[y * TFT_W + x] = ((r * q >> 8) << 11) | ((g * q >> 8) << 5) | (bl * q >> 8);
    }
}
static uint16_t blend565(uint16_t a, uint16_t b, uint8_t t) {  // t 0..16
  const uint32_t M = 0x07E0F81F;
  uint32_t ra = (a | ((uint32_t)a << 16)) & M;
  uint32_t rb = (b | ((uint32_t)b << 16)) & M;
  uint32_t r = (ra * (16 - t) + rb * t) >> 4;
  return (uint16_t)((r | (r >> 16)) & 0xFFFF);
}

// ---------------- 文字 ----------------
static int glyphIdx(char c) {
  for (int i = 0; i < (int)sizeof(ASCII_CHARS) - 1; i++) if (ASCII_CHARS[i] == c) return i;
  return -1;
}
static void text5(uint16_t* b, int x, int y, const char* s, uint16_t c, int sc = 1) {
  for (const char* p = s; *p; p++) {
    int g = glyphIdx(*p);
    if (g >= 0) {
      for (int r = 0; r < 7; r++)
        for (int col = 0; col < 5; col++)
          if (ASCII_BITS[g][r] & (1 << (4 - col)))
            for (int sy = 0; sy < sc; sy++)
              for (int sx = 0; sx < sc; sx++)
                px(b, x + col * sc + sx, y + r * sc + sy, c);
    }
    x += 6 * sc;
  }
}
static int cnIdx(const char* s) {
  // CN_CHARS 为 UTF-8，每字 3 字节
  for (int i = 0, k = 0; CN_CHARS[i]; i += 3, k++)
    if (s[0] == CN_CHARS[i] && s[1] == CN_CHARS[i + 1] && s[2] == CN_CHARS[i + 2]) return k;
  return -1;
}
static void cnText(uint16_t* b, int x, int y, const char* s, uint16_t c, int sc = 1) {
  for (const char* p = s; *p; p += 3) {
    int g = cnIdx(p);
    if (g >= 0)
      for (int r = 0; r < 16; r++)
        for (int col = 0; col < 16; col++)
          if (CN_BITS[g][r] & (1 << col))
            for (int sy = 0; sy < sc; sy++)
              for (int sx = 0; sx < sc; sx++)
                px(b, x + col * sc + sx, y + r * sc + sy, c);
    x += 17 * sc;
  }
}

// ---------------- 亮度查找表 ----------------
static void buildShadeLut() {
  for (int i = 0; i < 128; i++) {
    uint16_t c = TEX_PALETTE[i];
    uint8_t R = (c >> 11) & 31, G = (c >> 5) & 63, B = c & 31;
    for (int l = 0; l < TEX_LEVELS; l++) {
      // 夜面接近全黑（棱镜里即透明），迎光面按朗伯亮度拉开层次；上限严格不过曝
      float f = 0.08f + (float)l / (TEX_LEVELS - 1) * 1.05f;
      int r = min(31, (int)(R * f)), g = min(63, (int)(G * f)), bl = min(31, (int)(B * f));
      shadeLut[i][l] = (r << 11) | (g << 5) | bl;
    }
  }
}

// ---------------- 静态背景 / 星图底纹 ----------------
struct Star { uint8_t x, y, lum; };
#define NSTAR 150
static Star stars[NSTAR];
static const int CONSTEL[6][4][2] = {
  {{18, 34}, {36, 22}, {52, 40}, {30, 52}},
  {{196, 26}, {214, 40}, {228, 24}, {208, 58}},
  {{16, 150}, {32, 168}, {48, 156}, {26, 184}},
  {{196, 158}, {218, 172}, {232, 150}, {210, 140}},
  {{72, 16}, {88, 30}, {104, 14}, {96, 38}},
  {{140, 206}, {160, 218}, {180, 204}, {168, 192}},
};

static void buildBackground() {
  uint16_t* b = bgLayer;
  // 深空渐变（中心略亮的蓝黑）
  for (int y = 0; y < TFT_H; y++)
    for (int x = 0; x < TFT_W; x++) {
      float d = sqrtf((x - 120.0f) * (x - 120.0f) + (y - 116.0f) * (y - 116.0f)) / 170.0f;
      int bl = (int)(6.0f * (1.0f - min(d, 1.0f)));
      int rr = (int)(1.0f * (1.0f - d * 0.4f));
      b[y * TFT_W + x] = (uint16_t)((rr << 11) | (1 << 5) | min(bl + 3, 31));
    }
  // 星云：几团柔和的青/紫/琥珀辉光
  const float NEB[4][5] = {
    {52, 66, 62, 0x0C3E, 0.60f}, {196, 92, 74, 0x2814, 0.50f},
    {96, 184, 58, 0x0A2E, 0.42f}, {214, 196, 52, 0x4208, 0.32f}
  };
  for (int i = 0; i < 4; i++) {
    float cx = NEB[i][0], cy = NEB[i][1], rr = NEB[i][2];
    uint16_t col = (uint16_t)NEB[i][3]; float amp = NEB[i][4];
    for (int y = max(0, (int)(cy - rr)); y < min(TFT_H, (int)(cy + rr)); y++)
      for (int x = max(0, (int)(cx - rr)); x < min(TFT_W, (int)(cx + rr)); x++) {
        float d = sqrtf((x - cx) * (x - cx) + (y - cy) * (y - cy)) / rr;
        if (d < 1.0f) b[y * TFT_W + x] = blend565(b[y * TFT_W + x], col,
                                                   (int)((1.0f - d) * (1.0f - d) * amp * 9));
      }
  }
  // 战术网格
  for (int x = 0; x < TFT_W; x += 30) vline(b, x, 0, TFT_H - 1, C_GRID);
  for (int y = 0; y < TFT_H; y += 30) hline(b, 0, TFT_W - 1, y, C_GRID);
  // 恒星（固定种子）
  uint32_t seed = 20261229;
  for (int i = 0; i < NSTAR; i++) {
    seed = seed * 1103515245u + 12345u;
    int x = (seed >> 8) % TFT_W;
    seed = seed * 1103515245u + 12345u;
    int y = (seed >> 8) % TFT_H;
    seed = seed * 1103515245u + 12345u;
    int lum = 1 + ((seed >> 12) % 6);
    stars[i] = {(uint8_t)x, (uint8_t)y, (uint8_t)lum};
    uint16_t c = (lum > 4) ? C_WHITE : (lum > 2 ? C_STAR : C_DIM);
    px(b, x, y, c);
    if (lum == 6) { px(b, x - 1, y, C_DIM); px(b, x + 1, y, C_DIM);
                    px(b, x, y - 1, C_DIM); px(b, x, y + 1, C_DIM); }
  }
  // 星座连线
  for (int i = 0; i < 6; i++)
    for (int k = 0; k < 3; k++)
      dline(b, CONSTEL[i][k][0], CONSTEL[i][k][1],
            CONSTEL[i][k + 1][0], CONSTEL[i][k + 1][1], 0x094D);
  // 同心轨道虚线圆
  for (int ri = 0; ri < 3; ri++) {
    float r = 58.0f + ri * 28.0f;
    for (int a = 0; a < 360; a += 8) {
      float t = a * 0.0174533f, t2 = (a + 3) * 0.0174533f;
      dline(b, PLANET_CX + (int)(r * cosf(t)), PLANET_CY + (int)(r * sinf(t)),
            PLANET_CX + (int)(r * cosf(t2)), PLANET_CY + (int)(r * sinf(t2)),
            ri == 1 ? 0x1A4D : 0x094D);
    }
  }
  // 外圈方位刻度
  for (int a = 0; a < 360; a += 15) {
    float t = (a - 90) * 0.0174533f;
    int len = (a % 45 == 0) ? 7 : 3;
    dline(b, 120 + (int)(112 * cosf(t)), 116 + (int)(112 * sinf(t)),
          120 + (int)((112 + len) * cosf(t)), 116 + (int)((112 + len) * sinf(t)),
          (a % 45 == 0) ? C_CYAN : C_DIM);
  }
  text5(b, 108, 2, "000", C_DIM);
  text5(b, 220, 112, "090", C_DIM);
  text5(b, 2, 112, "270", C_DIM);
  // 四角括号
  const uint16_t K = C_AMBER;
  rect(b, 4, 4, 22, 5, K); rect(b, 4, 4, 5, 22, K);
  rect(b, 217, 4, 235, 5, K); rect(b, 234, 4, 235, 22, K);
  rect(b, 4, 234, 22, 235, K); rect(b, 4, 217, 5, 235, K);
  rect(b, 217, 234, 235, 235, K); rect(b, 234, 217, 235, 235, K);
  // 顶部标题栏（底部留给星球名字，不再放数据面板）
  dimrect(b, 0, 0, 239, 21, 150);
  hline(b, 0, 239, 21, C_CYAN);
  text5(b, 8, 3, "STAR CHART / ", C_BRIGHT);
  cnText(b, 8 + 13 * 6, 2, "星球观测台", C_WHITE);
  text5(b, 178, 3, "SYS ONLINE", C_DIM);
}

// ---------------- 球面 / 环 缓存重建（仅切星球、切缩放时） ----------------
static void rebuildSphere() {
  int R = ZOOM_STEPS[zoomIdx];
  float invR = 1.0f / R;
  float ct = cosf(PLANETS[curPlanet].tilt), st = sinf(PLANETS[curPlanet].tilt);
  const float LX = -0.46f, LY = -0.34f, LZ = 0.82f;   // 光源：左上前方（观察坐标系）
  const float specAmp = PLANETS[curPlanet].spec;
  const uint8_t atmoAmt = PLANETS[curPlanet].atmoAmt;
  for (int y = 0; y < TFT_H; y++) {
    float ny = (y - PLANET_CY) * invR;
    for (int x = 0; x < TFT_W; x++) {
      int i = y * TFT_W + x;
      float nx = (x - PLANET_CX) * invR;
      float r2 = nx * nx + ny * ny;
      float d = nx * LX + ny * LY;              // 光源在屏幕平面上的投影方向
      if (r2 >= 1.0f) {
        lvMap[i] = LV_OUT;
        // 球外大气光晕：只在迎光侧明显，向外二次衰减（黑底上的一圈薄辉光）
        float rr = sqrtf(r2);
        float fall = 1.0f - (rr - 1.0f) / 0.17f;
        float side = 0.30f + 0.70f * constrain(0.5f + d / rr / 0.8f, 0.0f, 1.0f);
        edgeMap[i] = (rr < 1.17f && fall > 0)
                       ? (uint8_t)(fall * fall * side * 7.0f * atmoAmt / 8.0f) : 0;
        continue;
      }
      float nz = sqrtf(1.0f - r2);
      // 观察系 -> 模型系：先绕 X 轴反倾斜
      float ay = ny * ct + nz * st;
      float az = -ny * st + nz * ct;
      float lat = asinf(constrain(ay, -1.0f, 1.0f));
      int v = (int)((0.5f - lat / PI_F) * TEX_H);
      vMap[i] = (uint8_t)constrain(v, 0, TEX_H - 1);
      // 自转 = 经度平移，故只需缓存 rot=0 的经度
      float lon = atan2f(nx, az);
      uMap[i] = (uint8_t)((int)((lon / (2 * PI_F) + 0.5f) * TEX_W) & (TEX_W - 1));
      float dot = d + nz * LZ;
      // 强朗伯（指数 >1 压暗中间调）+ 临边昏暗（球心亮、边缘暗）+ 镜面太阳反光，
      // 三者合起来才是「从太空看下去的一颗球」，而不是一张平面圆盘贴图
      float lit = dot > 0 ? powf(dot, 0.95f) : 0.0f;
      float limbDark = 0.68f + 0.32f * nz;
      float spec = powf(constrain(dot, 0.0f, 1.0f), 26.0f) * specAmp;
      lvMap[i] = (uint8_t)(constrain(lit * limbDark + spec, 0.0f, 1.0f) * (TEX_LEVELS - 1));
      // 临边大气：迎光侧强、夜面弱（真实太空照片的蓝色/锈色薄边）
      float limb = r2 > 0.80f ? (float)min(9, (int)((r2 - 0.80f) / 0.20f * 9) + 1) : 0.0f;
      edgeMap[i] = (uint8_t)(limb * (0.25f + 0.75f * lit) * atmoAmt / 8.0f);
    }
  }
  // 土星环像素（环是轴对称的，不随自转变化）
  ringCount = 0;
  if (PLANETS[curPlanet].ring) {
    const float A = -0.30f, ca = cosf(A), sa = sinf(A), k = 0.30f;
    float rin = R * 1.32f, rout = R * 2.30f, gap = R * 1.86f, gw = R * 0.075f;
    int x0 = max(0, (int)(PLANET_CX - rout)), x1 = min(TFT_W - 1, (int)(PLANET_CX + rout));
    int y0 = max(0, (int)(PLANET_CY - rout * k - 6)), y1 = min(TFT_H - 1, (int)(PLANET_CY + rout * k + 6));
    for (int y = y0; y <= y1; y++) {
      float dy = y - PLANET_CY;
      for (int x = x0; x <= x1; x++) {
        if (ringCount >= MAX_RING) break;
        float dx = x - PLANET_CX;
        float u = dx * ca + dy * sa;
        float v = -dx * sa + dy * ca;
        float rr = sqrtf(u * u + (v / k) * (v / k));
        if (rr < rin || rr > rout || fabsf(rr - gap) < gw) continue;
        float t = (rr - rin) / (rout - rin);
        int lum;
        if (t < 0.18f) lum = 42;                       // C 环：暗
        else if (t < 0.53f) lum = 92;                  // B 环：最亮
        else lum = 70;                                 // A 环
        lum = (int)(lum * (0.82f + 0.18f * sinf(rr * 1.30f)));
        lum = (int)(lum * (u < 0 ? 1.0f : 0.86f));     // 迎光侧更亮
        int r = min(31, 28 * lum / 100), g = min(63, 46 * lum / 100), bl = min(31, 16 * lum / 100);
        ringPx[ringCount++] = {(uint16_t)(y * TFT_W + x),
                               (uint16_t)((r << 11) | (g << 5) | bl), (uint8_t)(v > 0 ? 1 : 0)};
      }
    }
  }
}

static void setNotice(const char* s) {
  strncpy(notice, s, sizeof(notice) - 1);
  notice[sizeof(notice) - 1] = 0;
  noticeMs = millis();
}
static void selectPlanet(int p) {
  if (p < 0 || p > 3 || p == curPlanet) return;
  curPlanet = p;
  rotAngle = 0;
  rebuildSphere();
  char buf[24]; snprintf(buf, sizeof(buf), "TARGET %s", PLANETS[p].en);
  setNotice(buf);
}
static void setZoom(int z) {
  z = constrain(z, 0, ZOOM_N - 1);
  if (z == zoomIdx) return;
  zoomIdx = z;
  rebuildSphere();
  char buf[24]; snprintf(buf, sizeof(buf), "ZOOM x%.1f", 1.0f + z * 0.22f);
  setNotice(buf);
}

// ---------------- 每帧绘制 ----------------
static void drawSphere() {
  const uint8_t* tex = TEX_ALL[curPlanet];
  int uOff = (int)(rotAngle / (2 * PI_F) * TEX_W) & (TEX_W - 1);
  uint16_t atmo = PLANETS[curPlanet].atmo;
  // 远侧环（在球后，随后被球遮住）
  for (int i = 0; i < ringCount; i++) if (!ringPx[i].nearSide) fb[ringPx[i].off] = ringPx[i].color;
  for (int i = 0; i < (int)FB_SIZE; i++) {
    uint8_t e = edgeMap[i];
    uint8_t lv = lvMap[i];
    if (lv == LV_OUT) {                       // 球外：迎光侧薄大气光晕
      if (e) fb[i] = blend565(fb[i], atmo, e);
      continue;
    }
    uint8_t u = (uMap[i] + uOff) & (TEX_W - 1);
    uint8_t idx = tex[(vMap[i] << 8) | u];
    uint16_t c = shadeLut[idx][lv];
    // 地球夜面的稀疏城市灯光：只在陆地调色板段随机点亮，模拟太空夜景
    if (curPlanet == 0 && lv == 0 && idx >= 17) {
      uint32_t h = (uint32_t)u * 374761393u + (uint32_t)vMap[i] * 668265263u;
      h ^= h >> 13; h *= 1274126177u;
      if ((h & 0xFF) < 7) c = 0xA406;
    }
    fb[i] = e ? blend565(c, atmo, e) : c;
  }
  // 近侧环（盖在球前）
  for (int i = 0; i < ringCount; i++) if (ringPx[i].nearSide) fb[ringPx[i].off] = ringPx[i].color;
}

static void drawTwinkle(uint32_t ms) {
  for (int i = 0; i < NSTAR; i += 3) {
    int ph = (ms / 90 + i * 7) % 24;
    if (ph > 18) continue;
    uint16_t c = (ph < 4) ? C_WHITE : (ph < 10 ? C_BRIGHT : C_CYAN);
    px(fb, stars[i].x, stars[i].y, c);
  }
}

// 星球名字：居中显示在球体正下方，随缩放自适应点阵大小（棱镜里看是正的）
static void drawName() {
  const PlanetInfo& P = PLANETS[curPlanet];
  int R = ZOOM_STEPS[zoomIdx];
  int top = PLANET_CY + R + 7;
  int avail = TFT_H - top;
  int sc = (avail >= 40) ? 2 : (avail >= 20 ? 1 : 0);
  if (!sc) return;
  int nch = strlen(P.cn) / 3;               // 中文 UTF-8，每字 3 字节
  int cw = 17 * sc * nch;
  cnText(fb, PLANET_CX - cw / 2, top, P.cn, C_WHITE, sc);
  int ey = top + 16 * sc + 3;
  int es = (ey + 14 <= TFT_H) ? 2 : ((ey + 7 <= TFT_H) ? 1 : 0);
  if (es) text5(fb, PLANET_CX - (int)strlen(P.en) * 6 * es / 2, ey, P.en, C_CYAN, es);
}

// 分棱镜成像补偿：把「逻辑画面」按 flipMode + 垂直预拉伸/平移变换后推给 LCD。
// 变换都是轴对齐的，故预计算 xLut/yLut，每帧只做一次查表采样（25 FPS 无压力）。
//   flip    : 0 原样 / 1 水平镜像 / 2 180° / 3 垂直镜像
//   warp    : LCD 上把逻辑画面垂直拉长 k=warp/100，抵消斜板观察时的垂直压缩
//   shift   : 逻辑画面垂直平移，用来把虚像挪进棱镜窗口
static uint8_t xLut[TFT_W];
static int16_t yLut[TFT_H];

static uint16_t* frameOut() {
  bool mx = (flipMode == 1 || flipMode == 2);   // 水平镜像
  bool my = (flipMode == 2 || flipMode == 3);   // 垂直镜像
  for (int x = 0; x < TFT_W; x++) xLut[x] = mx ? (TFT_W - 1 - x) : x;
  const int C = (TFT_H - 1) / 2;
  for (int y = 0; y < TFT_H; y++) {
    int s = my ? (TFT_H - 1 - y) : y;
    // 逆映射：LCD 坐标 -> 逻辑坐标
    long v = C + (long)(s - C) * 100L / prismWarp - prismShift;
    yLut[y] = (v < 0 || v >= TFT_H) ? -1 : (int16_t)v;
  }
  for (int y = 0; y < TFT_H; y++) {
    uint16_t* d = pushBuf + y * TFT_W;
    int sy = yLut[y];
    if (sy < 0) { memset(d, 0, TFT_W * sizeof(uint16_t)); continue; }
    const uint16_t* s = fb + sy * TFT_W;
    // fb 内是标准小端 RGB565；tft.writePixels(..., true, true) 在 ESP32 硬 SPI 上
    // 走 SPI.writeBytes() 不交换字节，故这里统一转成大端（与既有项目 BSWAP16 一致）。
    // 少了这一步会把亮度低位搬到 R/G 高位，明暗渐变变成色相旋转 -> 整球彩虹油膜色。
    for (int x = 0; x < TFT_W; x++) d[x] = __builtin_bswap16(s[xLut[x]]);
  }
  return pushBuf;
}

static void drawHud(uint32_t ms) {
  // 旋转扫掠线（雷达）
  float a = (ms % 6000) * 0.0010472f;
  dline(fb, PLANET_CX, PLANET_CY,
        PLANET_CX + (int)(108 * cosf(a)), PLANET_CY + (int)(108 * sinf(a)), 0x1AD1);
  // 扫描线 + 拖尾
  int sy = (ms / 14) % TFT_H;
  for (int k = 0; k < 5; k++) {
    uint16_t c = (k == 0) ? 0x1AD1 : (k < 3 ? 0x1A4D : 0x094D);
    hline(fb, 0, 239, (sy - k + TFT_H) % TFT_H, c);
  }
  // 锁定四角括号（随缩放）
  int R = ZOOM_STEPS[zoomIdx] + 10;
  int L = 12;
  const uint16_t K = C_AMBER;
  int cx = PLANET_CX, cy = PLANET_CY;
  for (int q = 0; q < 4; q++) {
    int sx = (q == 0 || q == 3) ? -1 : 1, sy2 = (q < 2) ? -1 : 1;
    int x = cx + sx * R, y = cy + sy2 * R;
    hline(fb, min(x, x - sx * L), max(x, x - sx * L), y, K);
    vline(fb, x, min(y, y - sy2 * L), max(y, y - sy2 * L), K);
  }
  // 十字准星（中心留空）
  hline(fb, cx - 8, cx - 4, cy, C_BRIGHT); hline(fb, cx + 4, cx + 8, cy, C_BRIGHT);
  vline(fb, cx, cy - 8, cy - 4, C_BRIGHT); vline(fb, cx, cy + 4, cy + 8, C_BRIGHT);
  // 顶部右侧状态（底部留给星球名字）
  char sb[20]; snprintf(sb, sizeof(sb), "%s", autoRotate ? "AUTO SPIN" : "SPIN OFF");
  text5(fb, 178, 3, sb, autoRotate ? C_CYAN : C_AMBER);
  // 切换提示
  if (notice[0] && ms - noticeMs < 1300) {
    dimrect(fb, 62, 100, 178, 122, 90);
    text5(fb, 72, 107, notice, C_AMBER);
  }
}

static void render(uint32_t ms) {
  // 纯黑 = 分棱镜里的透明，只让星球与名字发光悬浮
  memset(fb, 0, FB_SIZE * sizeof(uint16_t));
  if (hudOn) { memcpy(fb, bgLayer, FB_SIZE * sizeof(uint16_t)); drawTwinkle(ms); }
  drawSphere();
  if (hudOn) drawHud(ms);
  drawName();                     // 名字永远在最上层、位于球体下方
}

// ---------------- HTTP ----------------
static void handleRoot() { server.send(200, "text/html; charset=utf-8", WEB_HTML); }

static void handleStatus() {
  char buf[256];
  snprintf(buf, sizeof(buf),
           "{\"planet\":%d,\"en\":\"%s\",\"zoom\":%d,\"radius\":%d,\"rot\":%d,"
           "\"spin\":%d,\"hud\":%d,\"flip\":%d,\"warp\":%d,\"shift\":%d,"
           "\"ring\":%d,\"fps\":%d}",
           curPlanet, PLANETS[curPlanet].en, zoomIdx, ZOOM_STEPS[zoomIdx],
           (int)(rotAngle * 180.0f / PI_F) % 360, autoRotate ? 1 : 0, hudOn ? 1 : 0,
           (int)flipMode, (int)prismWarp, (int)prismShift,
           PLANETS[curPlanet].ring ? 1 : 0, fpsValue);
  server.send(200, "application/json", buf);
}

static void handleAction() {
  String act = server.arg("act");
  if (act == "planet") {
    int id = server.arg("id").toInt();
    if (id < 0 || id > 3) { server.send(400, "text/plain", "bad id"); return; }
    selectPlanet(id);
  } else if (act == "zoom") {
    if (server.hasArg("v")) setZoom(server.arg("v").toInt());
    else setZoom(zoomIdx + (server.arg("dir") == "out" ? -1 : 1));
  } else if (act == "spin") {
    autoRotate = server.arg("on").toInt() != 0;
    setNotice(autoRotate ? "AUTO SPIN ON" : "AUTO SPIN OFF");
  } else if (act == "hud") {
    hudOn = server.arg("on").toInt() != 0;
  } else if (act == "flip") {
    flipMode = (uint8_t)constrain(server.arg("v").toInt(), 0, 3);
    static const char* FN[4] = {"FLIP OFF", "FLIP MIRROR H", "FLIP 180", "FLIP MIRROR V"};
    setNotice(FN[flipMode]);
  } else if (act == "warp") {
    prismWarp = (uint8_t)constrain(server.arg("v").toInt(), 100, 220);
    char nb[20]; snprintf(nb, sizeof(nb), "WARP %d%%", (int)prismWarp); setNotice(nb);
  } else if (act == "shift") {
    prismShift = (int8_t)constrain(server.arg("v").toInt(), -60, 60);
    char nb[20]; snprintf(nb, sizeof(nb), "SHIFT %d", (int)prismShift); setNotice(nb);
  } else if (act == "cal") {
    // 一键恢复默认棱镜校准：一次反射 = 水平镜像
    flipMode = 1; prismWarp = 100; prismShift = 0;
    setNotice("PRISM RESET");
  } else if (act == "scan") {
    setNotice("SCANNING");
  } else { server.send(400, "text/plain", "unknown act"); return; }
  server.send(200, "text/plain", "ok");
}

// ---------------- 入口 ----------------
void setup() {
  Serial.begin(115200);
  pinMode(PIN_BOOT, INPUT_PULLUP);

  SPI.begin(TFT_SCLK, -1, TFT_MOSI, TFT_CS);
  tft.init(TFT_W, TFT_H, SPI_MODE0);
  tft.setSPISpeed(TFT_SPI_SPEED);
  tft.setRotation(TFT_ROTATION);
  tft.fillScreen(ST77XX_BLACK);

  fb = (uint16_t*)heap_caps_malloc(FB_SIZE * sizeof(uint16_t), MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT);
  bool inInternal = fb != nullptr;
  if (!fb) fb = (uint16_t*)heap_caps_malloc(FB_SIZE * sizeof(uint16_t), MALLOC_CAP_SPIRAM);
  if (!fb) { Serial.println("FRAMEBUFFER ALLOC FAILED"); while (1) delay(1000); }
  pushBuf = (uint16_t*)heap_caps_malloc(FB_SIZE * sizeof(uint16_t), MALLOC_CAP_SPIRAM);
  bgLayer = (uint16_t*)heap_caps_malloc(FB_SIZE * sizeof(uint16_t), MALLOC_CAP_SPIRAM);
  uMap = (uint8_t*)heap_caps_malloc(FB_SIZE, MALLOC_CAP_SPIRAM);
  vMap = (uint8_t*)heap_caps_malloc(FB_SIZE, MALLOC_CAP_SPIRAM);
  lvMap = (uint8_t*)heap_caps_malloc(FB_SIZE, MALLOC_CAP_SPIRAM);
  edgeMap = (uint8_t*)heap_caps_malloc(FB_SIZE, MALLOC_CAP_SPIRAM);
  ringPx = (RingPx*)heap_caps_malloc(MAX_RING * sizeof(RingPx), MALLOC_CAP_SPIRAM);
  if (!pushBuf || !bgLayer || !uMap || !vMap || !lvMap || !edgeMap || !ringPx) {
    Serial.println("PSRAM ALLOC FAILED"); while (1) delay(1000);
  }
  Serial.printf("prism imaging: flip=%d (1 = horizontal mirror), warp=%d%%, shift=%d\n",
                (int)flipMode, (int)prismWarp, (int)prismShift);
  Serial.printf("sphere: lambert 0.95 + limb darkening + specular %.2f, tex cap 205 (no overexposure)\n",
                (double)PLANETS[curPlanet].spec);
  Serial.println("pixel format: fb little-endian RGB565 -> frameOut() bswap16 -> SPI.writeBytes()");
  Serial.printf("framebuffer in %s, free heap %u, free psram %u\n", inInternal ? "IRAM" : "PSRAM",
                (unsigned)heap_caps_get_free_size(MALLOC_CAP_INTERNAL),
                (unsigned)heap_caps_get_free_size(MALLOC_CAP_SPIRAM));

  buildShadeLut();
  buildBackground();
  uint32_t t0 = millis();
  rebuildSphere();
  Serial.printf("sphere cache rebuilt in %u ms, ring px %d\n", millis() - t0, ringCount);

  WiFi.mode(WIFI_AP);
  WiFi.softAP(AP_SSID);
  server.on("/", handleRoot);
  server.on("/a", handleAction);
  server.on("/s", handleStatus);
  server.begin();
  Serial.print("AP IP: "); Serial.println(WiFi.softAPIP());
  Serial.println("Planetarium ready: http://192.168.4.1");
}

static uint32_t lastFrameMs = 0;
static bool prevBoot = false;

void loop() {
  server.handleClient();

  uint32_t ms = millis();
  float dt = (float)(ms - lastFrameMs) / 1000.0f;
  lastFrameMs = ms;
  if (dt > 0.1f) dt = 0.1f;
  if (autoRotate) rotAngle += PLANETS[curPlanet].spin * dt;
  if (rotAngle > 2 * PI_F) rotAngle -= 2 * PI_F;

  // BOOT 键：短按切下一颗星球，长按切换自转
  bool boot = digitalRead(PIN_BOOT) == LOW;
  static uint32_t bootDown = 0;
  if (boot && !prevBoot) bootDown = ms;
  if (!boot && prevBoot) {
    if (ms - bootDown < 1000) selectPlanet((curPlanet + 1) % 4);
    else { autoRotate = !autoRotate; setNotice(autoRotate ? "AUTO SPIN ON" : "AUTO SPIN OFF"); }
  }
  prevBoot = boot;

  render(ms);

  tft.startWrite();
  tft.setAddrWindow(0, 0, TFT_W, TFT_H);
  tft.writePixels(frameOut(), (uint32_t)FB_SIZE, true, true);
  tft.endWrite();

  fpsCount++;
  if (ms - fpsMs >= 1000) { fpsValue = fpsCount; fpsCount = 0; fpsMs = ms; }

  uint32_t used = millis() - ms;
  if (used < FRAME_MS) delay(FRAME_MS - used);
}
