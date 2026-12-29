# -*- coding: utf-8 -*-
"""生成《星球：从买到玩》图文说明（离线 HTML，图片走相对路径 界面图/）。"""
import os

OUTS = [r"E:\单片机项目\星球\星球-从买到玩.html",
        r"E:\单片机项目\星球\星球-一键包\星球-从买到玩.html"]

CSS = """
body{max-width:980px;margin:36px auto;padding:0 22px 60px;color:#1f2937;background:#fff;font:16px/1.85 system-ui,-apple-system,"Microsoft YaHei","PingFang SC",sans-serif}
h1{font-size:31px;line-height:1.35;margin-bottom:6px;color:#0f2438}
h2{margin-top:38px;border-top:1px solid #dbe4ec;padding-top:20px;font-size:22px;color:#0f2438}
h3{margin-top:26px;font-size:17.5px;color:#163a5a}
h4{font-size:15.5px;margin:18px 0 8px;color:#163a5a}
p{margin:12px 0}
table{border-collapse:collapse;width:100%;margin:16px 0;font-size:14.5px}
th,td{border:1px solid #c3d1dd;padding:8px 10px;text-align:left;vertical-align:top}
th{background:#e8f1f7;color:#12314d}
tr:nth-child(even) td{background:#fafcfe}
code,pre{background:#f1f5f9;font-family:"DejaVu Sans Mono",Consolas,"Courier New",monospace}
code{padding:2px 5px;border-radius:3px;font-size:13.5px}
pre{padding:14px;white-space:pre-wrap;overflow-wrap:anywhere;border-radius:8px;border:1px solid #dbe4ec}
.note{background:#f1f8fc;border-left:4px solid #1f7a9c;padding:12px 18px;margin:16px 0;border-radius:0 8px 8px 0}
.warn{background:#fff7ec;border-left:4px solid #d98b2b;padding:12px 18px;margin:16px 0;border-radius:0 8px 8px 0}
.danger{background:#fff1ee;border-left:4px solid #d95330;padding:12px 18px;margin:16px 0;border-radius:0 8px 8px 0}
.good{background:#f0fbf5;border-left:4px solid #1f9d68;padding:12px 18px;margin:16px 0;border-radius:0 8px 8px 0}
li{margin:7px 0}
a{color:#154886}
figure{margin:18px 0 8px;text-align:center}
figure img{max-width:100%;border-radius:12px;border:1px solid #d7dde5;box-shadow:0 6px 24px rgba(15,35,60,.12);background:#f4f8fb}
figcaption{font-size:13.5px;color:#5c6675;margin-top:8px;line-height:1.65;text-align:left}
.shots{display:flex;gap:16px;align-items:flex-start;margin:16px 0}
.shots figure{flex:1;margin:0}
.toc{background:#f7fafc;border:1px solid #dbe4ec;border-radius:10px;padding:12px 18px;margin:18px 0;font-size:14.5px}
.toc a{margin-right:14px;white-space:nowrap}
.tag{display:inline-block;padding:1px 8px;border-radius:10px;font-size:12.5px;font-weight:700;margin-right:6px;vertical-align:1px}
.tag.a{background:#e3f4ec;color:#146c43}.tag.b{background:#e8f0fb;color:#1d4f91}
@media(max-width:720px){.shots{flex-direction:column}}
@media print{body{margin:0;max-width:none;font-size:12.5px}h2{break-after:avoid}table,.note,.warn,.danger,.good,figure{break-inside:avoid}a{color:inherit}.toc{display:none}}
"""

BODY = r"""
<h1>星球 · 分棱镜星图观测台：从买到玩</h1>
<p>版本：V2.3 · 适用于 <b>ESP32-S3 N16R8（16MB Flash + 8MB PSRAM）+ 1.54 英寸 ST7789 240×240 SPI 屏</b>，
透过<b>分棱镜</b>观察。屏幕<b>纯黑背景在棱镜里就是透明</b>，所以画面里只有一颗会自然自转的<b>立体 3D 星球</b>，
<b>星球名字居中显示在球体正下方</b>。球面贴图改用 <b>NASA / USGS / ESA 真实行星测绘数据</b>，再叠加强朗伯明暗 + 临边昏暗 + 镜面太阳反光；球外一律纯黑（棱镜里即透明），夜面近黑、土星环前后遮挡与卡西尼缝。
手机连热点可切换四颗星球、放大缩小、开关自转，并按棱镜装法选择<b>成像翻转</b>。
本指引与全部图片都在本地，双击即可离线阅读。</p>

<div class="note">
<b>关于分棱镜成像（本次修复重点）：</b>一次反射式分棱镜做的是<b>左右（水平）镜像</b>，
既不是 180° 旋转、也不是上下镜像。180° 旋转等于「水平镜像 + 垂直镜像」两次镜像，而一次反射只能做其中一次。
上一版误判成上下镜像、按<b>垂直镜像</b>补偿，两次镜像叠加正好等于 180°（H∘V = 180°），
于是实拍里名字跑到球<b>上方</b>、字整个<b>倒过来</b>。
本版板子在推屏前只做<b>整帧水平镜像补偿</b>（默认 <code>flip=1</code>）：LCD 上字左右相反但上下正常、名字仍在下方，
透过棱镜看到的就是<b>字正、名字在星球正下方</b>。若你的棱镜装法不同（比如确实是上下镜像），
在手机网页「PRISM IMAGING / 分棱镜成像」里换成 <b>不翻转 / 180° 翻转 / 垂直镜像</b> 即可。
手机网页 canvas 显示的是「棱镜成像后」的画面，方便对照。
</div>

<div class="note">
<b>关于颜色（V2.1 真正的根因，与分棱镜无关）：</b>之前实拍的彩虹油膜色<b>不是分光板色散</b>，
直接看 LCD 也是彩虹、其他项目却都正常，说明是固件自己的颜色管线错了：<br>
其他项目的 <code>config.h</code> 有 <code>BSWAP16</code>，帧缓冲里存的是<b>大端 RGB565</b>；
本项目所有颜色常量是<b>标准小端 RGB565</b>，但推屏用了 <code>tft.writePixels(..., true, true)</code>，
Adafruit_GFX 在 ESP32 硬 SPI 上走 <code>SPI.writeBytes()</code> <b>不做字节交换</b>。
于是整帧每像素高低字节互换，亮度级的低位被搬到 R/G 高位，原本平滑的<b>明暗渐变被旋成色相渐变</b>——
这就是同心彩虹环、油膜色、名字青绿带黄边的来历。<br>
V2.1 在 <code>frameOut()</code> 写推屏缓冲时统一做 <code>__builtin_bswap16</code>，
与既有项目完全一致；纹理、调色板、光照数值一概没动。用 Python 把正确帧做一次字节互换能<b>逐像素复现实拍彩虹球</b>，
对照见 <code>界面图/字节序故障复现.png</code> 与第 8 节。
</div>

<div class="note">
<b>关于「球缘一圈像坏线的亮边」和「洲海不分」（V2.2 修复）：</b>两个问题都在固件侧。<br>
① <b>亮边</b>：球外大气光晕峰值 7、球内临边大气峰值 9，在 r2=1 两侧叠加出一圈锐利亮青描边；
再叠上夜面城市灯光点沿球面弧线排列，看起来就像屏幕坏线。v3 把球内外大气改成<b>连续、平滑、峰值只有 4</b>
的柔和衰减，并去掉城市灯光弧点，边缘只剩真实照片里那种淡蓝大气渐变。<br>
② <b>洲海不分</b>：旧调色板是「按亮度排序取 32 个分位数」的<b>一维亮度轴</b>，
蓝海、绿陆、白云、棕沙漠在亮度上相近，量化后全被压成同一片蓝；
再加上纹理低频、通道上限 205 且乘 0.95，颜色自然暗淡。v3 换成<b>每星球 64 色的 RGB 空间 k-means 多色相聚类</b>，
加大陆边缘/洋流/云带高频细节、通道上限 240、提亮朗伯光照并减弱临边昏暗、光源更正面。<br>
现在地球是<b>深蓝海洋 + 绿棕大陆 + 白色旋涡云带</b>，火星锈红暗区与极冠、土星高频米黄条带与卡西尼缝、
月球月海与环形山都清晰可辨；球面仍保留<b>强朗伯明暗 + 临边昏暗 + 镜面太阳反光</b>的立体感。详见第 8、9 节。
</div>
<div class="note">
<b>关于「外围一圈多余的光」和「颜色别乱画」（V2.3 本次修复）：</b><br>
① <b>光晕</b>：V2.2 虽然在球缘做了柔化，但<b>球外仍然画了一圈大气光晕</b>（黑底上的青蓝辉光）。
真实太空照片里，行星轮廓之外就是黑的，不会有发光圆环；实拍视频中球外围那一圈多余的青蓝光正是它。
V2.3 把 <code>r2 ≥ 1</code> 的球外区域全部设为纯黑，只保留球内 <code>r2 &gt; 0.90</code> 的极薄临边大气
（约半径 1% 厚，符合真实大气层比例），月球几乎没有。<br>
② <b>贴图</b>：V2.2 及之前的纹理是<b>程序化噪声「画」出来的</b>，颜色再调也只是像，不是真实地理。
V2.3 改成<b>权威机构实测贴图</b>：Solar System Scope 整理的 <b>NASA / USGS / ESA 公开测绘成果</b>（CC BY 4.0），
2048×1024 等距圆柱投影重采样到 256×128、每星球 64 色 MEDIANCUT 量化。
地球 = NASA Blue Marble 陆海冰真彩色 + NASA 云层掩膜（能看到非洲、阿拉伯半岛、纬向旋涡云带），
火星 = 全球彩色镶嵌（锈红暗区与极冠）、土星 = Cassini 纬向条带、月球 = LRO / Clementine 反照率（月海与环形山）。
手机网页 canvas 用同一份数据的 128×64 精简版，预览与实屏一致。<br>
贴图来源与授权见 <code>源码/贴图来源说明.txt</code> 与第 9 节。
</div>

<div class="note">
<b>两条烧录路线，任选一条，效果完全一样：</b><br>
<span class="tag a">路线 A</span> <b>双击 一键烧录.bat</b>：最省事，包内自带 esptool.exe 和合并镜像，不用装任何东西，约 1 分钟。<br>
<span class="tag b">路线 B</span> <b>用乐鑫官方 Flash Download Tool 3.9.11 普通烧录</b>：想用官方图形工具时用，见 <a href="#flash">第 5 节</a>。<br>
<b>两条路线用的是同一份固件</b>，不用两个都烧。
</div>

<div class="danger">
<b>先记住最容易踩的坑：Type-C 线分「传数据版」和「普通充电版」。</b>充电线插上后板子灯会亮，但电脑永远认不到 COM 口 ——
<b>灯亮 ≠ 能烧录</b>。至少准备一根明确标注「支持数据传输 / USB 2.0」的线。
</div>

<div class="toc">
<b>快速目录：</b>
<a href="#bag">0 包里有什么</a><a href="#buy">1 买什么</a><a href="#wire">2 接线</a>
<a href="#com">3 找 COM 口</a><a href="#oneshot">4 一键烧录</a><a href="#flash">5 普通烧录</a>
<a href="#play">6 开机与手机连接</a><a href="#ctrl">7 手机怎么操作</a><a href="#look">8 画面与分棱镜成像</a>
<a href="#tech">9 技术说明</a><a href="#trouble">10 故障速查</a>
</div>

<h2 id="bag">0 包里有什么</h2>
<table><tr><th>文件 / 目录</th><th>作用</th></tr>
<tr><td><code>一键烧录.bat</code></td><td>双击即可烧录，会问你 COM 口（直接回车用 COM3）。中文用 GBK 编码、任意解压路径都能跑</td></tr>
<tr><td><code>planetarium-merged-16MB.bin</code></td><td>整片 16MB 合并镜像，一键包烧的就是它（写 <code>0x0</code>）</td></tr>
<tr><td><code>firmware/</code></td><td>四段固件 + SHA256 + 烧录地址说明，给 Flash Download Tool 用</td></tr>
<tr><td><code>esptool.exe</code></td><td>乐鑫官方烧录工具，已放在包里，不用另外装</td></tr>
<tr><td><code>界面图/</code></td><td>四颗星球实际屏幕画面、放大/缩小对比、总览图、手机控制台示意、NASA 贴图展开图、V2.1 字节序故障复现对照</td></tr>
<tr><td><code>源码/</code></td><td>完整 Arduino 工程与纹理/字模/预览生成脚本，可自行改星球、配色与 HUD</td></tr>
<tr><td><code>星球-从买到玩.html</code></td><td>本说明</td></tr>
<tr><td><code>工具下载/</code></td><td>Flash Download Tool 官方/镜像、VC 运行库、串口驱动网址</td></tr>
</table>

<figure><img src="界面图/ui-overview.png" alt="四颗星球实际画面总览与分棱镜成像对照">
<figcaption>四颗星球透过分棱镜看到的画面（纯黑透明背景、只有星球与下方名字），以及底部「LCD 原始输出水平镜像 / 棱镜成像后」的成像对照。</figcaption></figure>

<h2 id="buy">1 买什么</h2>
<table><tr><th>配件</th><th>规格</th><th>说明</th></tr>
<tr><td>主控板</td><td>ESP32-S3-N16R8</td><td>16MB Flash + 8MB OPI PSRAM，必须带 PSRAM：整帧缓冲和球面映射缓存放 PSRAM</td></tr>
<tr><td>屏幕</td><td>1.54 寸 ST7789 240×240 SPI</td><td>无触摸版本即可，本项目的操作全在手机网页上</td></tr>
<tr><td>Type-C 线</td><td><b>必须支持数据传输</b></td><td>充电专用线认不到 COM 口</td></tr>
<tr><td>杜邦线</td><td>母对母 7 根左右</td><td>接 SCK / MOSI / CS / DC / RST / VCC / GND</td></tr>
</table>
<div class="note">板子上的 BOOT 键也能用：短按切下一颗星球，长按开关自转。所以不接手机也能看，但切换和放大主要靠手机。</div>

<h2 id="wire">2 接线</h2>
<table><tr><th>屏幕引脚</th><th>ESP32-S3 GPIO</th><th>备注</th></tr>
<tr><td>SCK / SCL</td><td>12</td><td>SPI 时钟</td></tr>
<tr><td>MOSI / SDA</td><td>11</td><td>SPI 数据</td></tr>
<tr><td>CS</td><td>10</td><td>片选</td></tr>
<tr><td>DC</td><td>9</td><td>数据/命令</td></tr>
<tr><td>RST / RES</td><td>8</td><td>复位</td></tr>
<tr><td>BL</td><td>3V3</td><td>背光直接接 3V3 常亮（固件里 BL = -1）</td></tr>
<tr><td>VCC</td><td>3V3</td><td>供电</td></tr>
<tr><td>GND</td><td>GND</td><td>共地</td></tr>
</table>
<figure><img src="界面图/wiring.svg" alt="接线示意"><figcaption>通用 ESP32-S3 + ST7789 240×240 接法，接好这 7 根线即可。</figcaption></figure>

<h2 id="com">3 找 COM 口</h2>
<p>插上数据线后，Windows「设备管理器 → 端口 (COM 和 LPT)」会出现类似 <code>USB-Enhanced-SERIAL CH343 (COM3)</code> 的设备，记住括号里的 COM 号。
若完全没有端口，先装 <code>工具下载/</code> 里的 CH343 / CH340 驱动，再换一根确认能传数据的 Type-C 线。</p>

<h2 id="oneshot">4 一键烧录（推荐）</h2>
<ol>
<li>把整个 <b>星球-一键包</b> 文件夹解压出来，放在任意位置（中文名、带空格的路径都行）。</li>
<li>双击 <code>一键烧录.bat</code>，按提示输入 COM 口，直接回车默认 <code>COM3</code>。</li>
<li>等它跑完，出现 <code>Hash of data verified</code> 就是成功，约 1 分钟。</li>
</ol>
<div class="good">bat 已按中文 Windows 处理：GBK(ANSI) 编码 + CRLF 换行 + <code>chcp 936</code> + <code>%~dp0</code> 相对自身路径，所以不会出现中文乱码，也不要求解压到 C 盘。</div>

<h2 id="flash">5 Flash Download Tool 普通烧录</h2>
<p>装好 Flash Download Tool 3.9.11（<code>工具下载/</code> 里有官方与国内镜像地址），选 <b>ESP32-S3</b>、
<b>Develop 模式</b>、SPI SPEED 80MHz、SPI MODE DIO、Flash Size 16MB，按下表把四段固件填进去并全部勾选：</p>
<table><tr><th>地址</th><th>文件</th></tr>
<tr><td><code>0x0</code></td><td><code>firmware/bootloader.bin</code></td></tr>
<tr><td><code>0x8000</code></td><td><code>firmware/partitions.bin</code></td></tr>
<tr><td><code>0xe000</code></td><td><code>firmware/boot_app0.bin</code></td></tr>
<tr><td><code>0x10000</code></td><td><code>firmware/planetarium.bin</code></td></tr>
</table>
<p>也可以只勾第一行、把文件换成根目录的 <code>planetarium-merged-16MB.bin</code>（地址 <code>0x0</code>），与一键包完全等价。
<code>firmware/SHA256SUMS.txt</code> 可用于核对固件完整性。</p>
<figure><img src="界面图/flash-tool.svg" alt="Flash Download Tool 设置示意"><figcaption>官方图形工具的填写示意：四段地址一次填好，波特率可用 460800。</figcaption></figure>

<h2 id="play">6 开机与手机连接</h2>
<ol>
<li>烧录完成板子自动重启，屏幕是<b>纯黑背景</b>（透过分棱镜即透明），中央悬浮一颗会自转的<b>地球</b>，球体正下方是「地球 / EARTH」。</li>
<li>打开手机 WiFi，连热点 <b>Planetarium</b>（无密码）。手机可能提示「此网络无互联网」，选<b>保持连接</b>。</li>
<li>浏览器打开 <b>http://192.168.4.1</b>，就是「星图指挥台」控制台。</li>
</ol>
<div class="warn">手机连的是板子的局域热点，没有外网，网页里所有资源都在板子上，离线也能用。用完想上网，把 WiFi 切回家里/手机热点即可。</div>

<h2 id="ctrl">7 手机怎么操作</h2>
<table><tr><th>位置</th><th>操作</th><th>效果</th></tr>
<tr><td>目标卡片</td><td>点 <b>地球 / 火星 / 土星 / 月球</b></td><td>切换目标，板子重新烘焙球面纹理与光照，土星会显示前后遮挡的环系</td></tr>
<tr><td>光学放大</td><td>拖滑杆，或按 <b>- / +</b></td><td>7 档缩放（半径 42~100px，x1.0~x2.3），板子与手机星图同步放大</td></tr>
<tr><td>分棱镜成像</td><td><b>不翻转 / 水平镜像 / 180° 翻转 / 垂直镜像</b></td><td>默认 <b>水平镜像 ★</b>：一次反射式棱镜做左右（水平）镜像，板子输出前整帧水平镜像补偿，透过棱镜看到的字是正的、名字在星球下方。棱镜装法不同时换一种即可</td></tr>
<tr><td>棱镜几何校准</td><td><b>垂直拉伸</b> 100~220%、<b>画面上下</b> -60~+60px、<b>恢复默认校准</b></td><td>斜着看棱镜会把球体压成椭圆、像会偏下：拉伸滑杆在 LCD 上预先把画面垂直拉长，反射压缩后变回正圆；上下滑杆把虚像挪进棱镜窗口中央</td></tr>
<tr><td>系统</td><td><b>自转 AUTO</b></td><td>自然状态下持续自转；关掉可定住观察某一面</td></tr>
<tr><td>系统</td><td><b>星图 HUD</b></td><td>默认关闭以保持纯黑透明；打开后才显示深空星图、方位刻度、同心轨道、雷达扫掠与锁定括号</td></tr>
<tr><td>系统</td><td><b>扫描</b></td><td>触发一次「SCANNING」提示</td></tr>
<tr><td>板子 BOOT 键</td><td>短按 / 长按</td><td>短按切下一颗星球；长按开关自转</td></tr>
</table>
<figure><img src="界面图/web-ui.png" alt="手机控制台示意">
<figcaption>手机网页控制台：上方 canvas 显示棱镜成像后的画面（同一套 3D 球面算法），下方是四张目标卡片、光学放大滑杆、分棱镜成像翻转、棱镜几何校准与系统开关。</figcaption></figure>

<h2 id="look">8 画面与分棱镜成像</h2>
<p>默认是<b>纯黑背景</b>——分棱镜里黑色不发光，看起来就是<b>透明</b>，于是只有星球悬浮在空中。
星球按「在太空看下来」的实拍观感渲染：光源在左上前方，<b>柔和晨昏线</b>把昼面与近黑的夜面分开，
迎光侧球内只有<b>极薄一层大气辉光</b>，球外一律纯黑（V2.3 起不再画光晕），边缘做<b>临边昏暗</b>；
土星环先画远侧、被球遮住、再画近侧，<b>卡西尼缝</b>与前后遮挡都保留。
<b>中文名 + 英文名居中显示在球体正下方</b>，随放大倍数自适应点阵大小，永远不会压到球。</p>
<div class="note"><b>实拍里为什么会出现「两个球、下面那个压扁、还有彩虹边」：</b>
这套装置是典型的<b>一次反射 / 分光板</b>光路：竖直 LCD 经 45° 斜板反射成一个<b>上下颠倒且被透视压扁</b>的虚像，
所以下方那个球是倒立椭圆；LCD 本身若没被遮住，就会同时看到一个正立的屏像，形成重影；
斜板前后两个表面还会各自反射一次，出现更淡的第二层像。<b>V2.1 之前的彩虹油膜色则是固件帧缓冲字节序错位</b>
（不是色散），已在 <code>frameOut()</code> 里补上 <code>bswap16</code> 修复，见下方复现对照；
剩下极轻微的彩边才可能来自半透半反膜色散与手机拍 LCD 的摩尔纹。
固件侧能修的是<b>成像方向（水平镜像）、像素字节序、纹理数据与几何预畸变（垂直拉伸 / 上下平移）</b>；
重影、色散与背光漏光属于光路，需要遮光框、单面镀膜分光片或偏振片处理，详见第 10 节。</div>
<div class="shots">
<figure><img src="界面图/字节序故障复现.png" alt="字节序错位故障复现对照"><figcaption>V2.1 根因复现：左为修复后的正确蓝色地球，右为把同一帧做一次字节互换的结果——同心彩虹环、油膜色、青绿带黄边的名字，与实拍一致。</figcaption></figure>
</div>
<div class="shots">
<figure><img src="界面图/screen-lcd-hmirror.png" alt="LCD 原始输出 水平镜像"><figcaption>板子 LCD 的原始输出：整帧水平镜像补偿，字左右相反但上下正常、名字仍在下方。</figcaption></figure>
<figure><img src="界面图/screen-earth.png" alt="分棱镜成像后"><figcaption>透过分棱镜看到的最终画面：字是正的，名字在星球正下方，背景透明。</figcaption></figure>
</div>
<div class="shots">
<figure><img src="界面图/screen-saturn-zoom.png" alt="土星放大"><figcaption>土星放大到 x2.3：环系超出画面边缘，卡西尼缝与前后遮挡清晰可见。</figcaption></figure>
<figure><img src="界面图/screen-earth-wide.png" alt="地球缩小"><figcaption>缩小到 x1.0：星球变小，名字跟着下移，背景仍是纯黑。</figcaption></figure>
</div>
<figure><img src="界面图/screen-hud.png" alt="可选星图 HUD">
<figcaption>可选的「战舰指挥官」星图 HUD（默认关闭）：深空星云、闪烁恒星、星座连线、战术网格、方位刻度、同心轨道、锁定括号、雷达扫掠与扫描线。</figcaption></figure>
<figure><img src="界面图/球面纹理-展开图.png" alt="球面纹理展开图">
<figcaption>四颗星球 256×128 等距圆柱投影贴图展开图（NASA / USGS / ESA 实测数据，经度无缝）：地球 Blue Marble 陆海冰 + 云层、火星全球彩色镶嵌、Cassini 土星纬向条带、LRO 月面反照率。已量化为每星球 64 色。</figcaption></figure>

<h2 id="tech">9 技术说明</h2>
<table><tr><th>项目</th><th>实现</th></tr>
<tr><td>3D 球面</td><td>逐像素求球面法线 → 逆轴倾角 → 等距圆柱投影取真实贴图 → 朗伯余弦取 0.82 次幂的强明暗 + 临边昏暗 + 镜面太阳反光 → 球内极薄临边大气（r2&gt;0.90）；球外纯黑、夜面近黑，不再画光晕</td></tr>
<tr><td>球面贴图（V2.3）</td><td>Solar System Scope Textures（CC BY 4.0）整理的 <b>NASA / USGS / ESA 公开行星测绘成果</b>：Blue Marble 陆海冰真彩色 + 云层掩膜、火星全球彩色镶嵌、Cassini 土星条带、LRO/Clementine 月面反照率。2048×1024 等距圆柱 → 256×128 → 每星球 64 色 MEDIANCUT 量化（共 256 色）；网页 canvas 用同数据源 128×64 精简版。详见 <code>源码/贴图来源说明.txt</code></td></tr>
<tr><td>自转</td><td>光源固定在观察坐标系，自转等价于经度平移；球面映射、光照、大气全部预缓存，每帧只做 <code>u = uMap + 自转偏移</code> 查表</td></tr>
<tr><td>土星环</td><td>倾斜椭圆环带（C/B/A 环 + 卡西尼缝），先画远侧环、再画球遮住、最后画近侧环，形成真实前后遮挡</td></tr>
<tr><td>分棱镜成像</td><td>纯黑背景 = 棱镜透明；逻辑画面（棱镜成像后所见）在推屏前按 <code>flipMode</code> 做整帧补偿：0 不翻转 / 1 水平镜像（默认，对应一次反射式棱镜）/ 2 180° / 3 垂直镜像。名字与星球一起翻转，所以最终位置与朝向都正确</td></tr>
<tr><td>棱镜几何校准</td><td>轴对齐变换用 <code>xLut/yLut</code> 预计算查表实现，每帧只做一次采样；<code>prismWarp</code>(100~220%) 做垂直预拉伸抵消斜板压缩，<code>prismShift</code>(-60~60px) 垂直平移虚像位置，接口 <code>/a?act=warp&v=</code>、<code>/a?act=shift&v=</code>、<code>/a?act=cal</code> 复位。校准到 220% 仍稳定 24 FPS</td></tr>
<tr><td>星球名字</td><td>16×16 中文点阵 + 5×7 英文字模，居中画在球体正下方；按剩余高度自动选 1×/2× 点阵，放大到最大也不越界</td></tr>
<tr><td>性能</td><td>240×240 RGB565 整帧缓冲在内部 RAM，翻转缓冲/可选星图底纹/映射缓存放 PSRAM；纯黑模式实测 23~25 FPS，切星球/缩放时重建缓存约 150ms</td></tr>
<tr><td>固件</td><td>Arduino-ESP32 3.2.1-cn，<code>FlashSize=16M, PSRAM=opi, PartitionScheme=huge_app</code>；合并镜像写 <code>0x0</code></td></tr>
<tr><td>接口</td><td><code>/</code> 控制台、<code>/s</code> 状态 JSON（含 <code>flip/warp/shift</code>）、<code>/a?act=planet&id=</code>、<code>/a?act=zoom&v=</code>、<code>/a?act=spin&on=</code>、<code>/a?act=hud&on=</code>、<code>/a?act=flip&v=0..3</code>、<code>/a?act=warp&v=100..220</code>、<code>/a?act=shift&v=-60..60</code>、<code>/a?act=cal</code>、<code>/a?act=scan</code></td></tr>
<tr><td>纹理与字模</td><td><code>gen_textures.py</code> 生成 4 张索引纹理 + 128 色调色板；<code>gen_font.py</code> 生成 5×7 ASCII 与 16×16 中文点阵；<code>gen_preview.py</code> 与固件同算法重算屏幕画面</td></tr>
</table>

<h2 id="trouble">10 故障速查</h2>
<table><tr><th>现象</th><th>处理</th></tr>
<tr><td>电脑认不到 COM 口</td><td>换明确支持数据传输的 Type-C 线；装 CH343/CH340 驱动；换一个 USB 口</td></tr>
<tr><td>一键 bat 中文乱码</td><td>不要把它拖进编辑器另存为 UTF-8；包内是 GBK + CRLF，直接双击即可</td></tr>
<tr><td>屏幕全黑 / 白屏</td><td>核对第 2 节接线，尤其 BL 与 VCC 都要接 3V3；重新上电</td></tr>
<tr><td>手机连上热点打不开网页</td><td>确认连的是 <code>Planetarium</code> 且选择「保持连接」；地址写 <code>192.168.4.1</code>（不要加 https）</td></tr>
<tr><td>透过棱镜字是反的 / 倒的</td><td>网页「PRISM IMAGING / 分棱镜成像」里换一种翻转：默认「水平镜像 ★」（一次反射式棱镜做左右镜像）；若字上下颠倒说明棱镜是上下镜像，改选「垂直镜像」；若确实转了 180° 就选「180° 翻转」</td></tr>
<tr><td>球被压扁成椭圆、像偏下</td><td>斜着看 45° 分光板会有透视压缩，属光路几何；用「PRISM CALIBRATION」的垂直拉伸滑杆（先试 150%）把球拉回正圆，再用画面上下滑杆把像挪进窗口中央</td></tr>
<tr><td>出现两个球 / 底下还有一个淡淡的</td><td>LCD 没被遮住时既能<b>直接看到屏</b>、又能看到<b>棱镜反射虚像</b>；板子的前后两个表面还会各自反射一次形成第二层淡影。用黑色卡纸/遮光罩挡住 LCD 直射视线、只留棱镜窗口，或把板换成单面镀膜分光片</td></tr>
<tr><td>字整个倒过来、还跑到球上方</td><td>这就是上一版按「垂直镜像」补偿的后果：棱镜本身是水平镜像 H，再叠一次垂直镜像 V，H∘V = 180°，字既倒又反、名字从下方翻到上方。本版默认已改成「水平镜像 ★」，并按 <b>H∘H = 原样</b> 让字正、名字在下方；若你的设备仍是倒的，在网页里换「不翻转」或「垂直镜像」试一次即可</td></tr>
<tr><td>星球发彩虹色 / 颜色不像图例（V2.1 已修复）</td><td><b>不是分光板色散，是固件帧缓冲字节序错位</b>：本项目颜色常量是标准小端 RGB565，推屏却用了 <code>writePixels(..., true, true)</code> 的不交换分支（ESP32 硬 SPI 走 <code>SPI.writeBytes()</code>），其他项目则用 <code>BSWAP16</code> 存大端。整帧字节互换后亮度低位跑到 R/G 高位，明暗渐变变成色相旋转，才有同心彩虹环与青绿带黄边的名字。V2.1 在 <code>frameOut()</code> 统一 <code>__builtin_bswap16</code> 修复，直接看 LCD 也应是正常蓝色地球；若烧录后仍是彩虹，说明屏上还是旧固件，请重新烧录一键包内的 16MB 镜像</td></tr>
<tr><td>球外围还有一圈多余的青蓝光（V2.3 已修）</td><td>不是棱镜色散，是 V2.2 及之前固件在 <code>r2 ≥ 1</code> 的球外区域画的<b>大气光晕</b>。真实太空照片中轮廓之外就是黑的。V2.3 把球外全部设为纯黑，只保留球内 r2&gt;0.90 的极薄临边大气（峰值 2.4）。若烧录后仍有光圈，说明屏上还是旧固件，请重新烧录一键包内 16MB 镜像；棱镜反射产生的重影/灰底属光路，见下方几行</td></tr>
<tr><td>颜色不像真实星球、像随便画的颜色（V2.3 已修）</td><td>V2.2 及之前的纹理是<b>程序化噪声生成</b>的，不是真实地理。V2.3 换成 <b>NASA / USGS / ESA 实测等距圆柱贴图</b>（Earth = Blue Marble + 云层、Mars 全球镶嵌、Cassini 土星条带、LRO 月面），可辨认非洲大陆、纬向云带、火星暗区与月海环形山；贴图来源与 CC BY 4.0 授权见 <code>源码/贴图来源说明.txt</code></td></tr>
<tr><td>球边缘有一圈亮线 / 像屏幕坏了</td><td>V2.2 已修：旧版球外光晕峰值 7 + 球内临边大气峰值 9 在球缘叠出锐利亮青描边，夜面城市灯光点还沿弧线排成一串。V2.2 起球内外大气连续平滑并去掉城市灯光，V2.3 更进一步把球外光晕整体删除；若仍看到彩色细线，那是分光板/摩尔纹，见下一行</td></tr>
<tr><td>颜色暗淡、洲和海分不出来</td><td>V2.2 先把一维亮度轴调色板换成 64 色多色相量化，V2.3 再换成 NASA 真实贴图彻底解决。现每星球 64 色 MEDIANCUT 量化、通道上限 240、朗伯指数 0.82、临边昏暗 0.78 起、光源更正面，陆海云层对比明显</td></tr>
<tr><td>球看起来是平的、没有立体感</td><td>球面光照是<b>强朗伯明暗（0.82 次幂）+ 柔和临边昏暗 + 镜面太阳反光</b>，还有迎光侧蓝色大气辉光；土星环前后遮挡、卡西尼缝也在。若透过棱镜仍觉得平，多半是重影/压扁造成，先用「垂直拉伸」校准几何</td></tr>
<tr><td>只剩很淡的一圈彩边</td><td>整球彩虹是字节序问题（见上一行，V2.1 已修）；若修复后边缘仍有极淡彩边，才是半透半反膜 / 亚克力应力双折射的色散与手机拍 LCD 的摩尔纹，最亮的大气辉光边缘最明显。可换低色散光学玻璃 / 贴偏振片、降低屏亮度、关掉「星图 HUD」</td></tr>
<tr><td>黑底在棱镜里发灰、不够透明</td><td>ST7789 是常亮背光 LCD，黑色像素仍有背光漏光（BL 接 3V3 无法软件关断）。纯黑已是最暗，要真正「只剩星球」需在屏与棱镜之间加黑色遮光框，只露出球与名字区域</td></tr>
<tr><td>背景不透明、能看到一整块屏</td><td>确认「星图 HUD」是关闭的：默认纯黑才是棱镜透明；打开 HUD 会出现深空星图底纹</td></tr>
<tr><td>切换星球时顿一下</td><td>正常现象：重新烘焙球面映射与光照缓存约 150ms，之后恢复 25 FPS</td></tr>
<tr><td>想自己改星球 / 配色 / HUD</td><td>看 <code>源码/</code>，改完用 <code>源码/编译烧录说明.txt</code> 里的命令重编译</td></tr>
</table>
"""

HTML = ('<!doctype html><html lang="zh-CN"><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        '<title>星球 · 分棱镜星图观测台：从买到玩（一键烧录 / 普通烧录）</title>'
        '<style>' + CSS + '</style>' + BODY + '</html>')

for p in OUTS:
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w", encoding="utf-8", newline="\n").write(HTML)
    print("wrote", p, len(HTML))
