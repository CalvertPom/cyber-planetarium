#pragma once
// 手机网页 · 分棱镜星图控制台：连热点 Planetarium 后打开 http://192.168.4.1
// canvas 显示的是「经分棱镜成像后」看到的画面（板子 LCD 上按 flip 做了反向补偿）。
// v2：一次反射式分棱镜 = 水平（左右）镜像，默认 flip=1；多色相真实卫星纹理，
// 球面加强朗伯 + 临边昏暗 + 镜面太阳反光，立体感与真实配色都和固件一致。
static const char WEB_HTML[] PROGMEM = R"rawliteral(
<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no">
<title>星球 · 分棱镜星图观测台</title>
<style>
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
body{margin:0;color:#cfeaff;font-family:-apple-system,"PingFang SC","Microsoft YaHei",sans-serif;
  background:#03070d;background-image:
   radial-gradient(circle at 20% 12%,rgba(18,86,120,.30),transparent 45%),
   radial-gradient(circle at 85% 72%,rgba(64,30,96,.26),transparent 45%),
   linear-gradient(rgba(20,90,120,.055) 1px,transparent 1px),
   linear-gradient(90deg,rgba(20,90,120,.055) 1px,transparent 1px);
  background-size:auto,auto,30px 30px,30px 30px;min-height:100vh;padding:12px 12px 26px}
.mono{font-family:"SFMono-Regular",Consolas,"Liberation Mono",monospace}
.wrap{max-width:460px;margin:0 auto}
header{position:relative;border:1px solid #1d5a75;background:rgba(4,16,26,.82);
  padding:10px 14px;margin-bottom:12px;box-shadow:0 0 22px rgba(20,120,170,.18) inset}
header:before,header:after{content:"";position:absolute;width:12px;height:12px;border:2px solid #ffb454}
header:before{left:-1px;top:-1px;border-right:0;border-bottom:0}
header:after{right:-1px;bottom:-1px;border-left:0;border-top:0}
h1{margin:0;font-size:17px;letter-spacing:3px;color:#eafcff;font-weight:600}
.sub{font-size:10px;letter-spacing:2px;color:#5f9db4;margin-top:4px}
.online{position:absolute;right:12px;top:12px;font-size:9px;color:#4ce0b0;letter-spacing:1px}
.online i{display:inline-block;width:6px;height:6px;border-radius:50%;background:#4ce0b0;
  box-shadow:0 0 8px #4ce0b0;margin-right:5px;animation:bl 1.6s infinite}
@keyframes bl{50%{opacity:.35}}
.chart{position:relative;border:1px solid #1d5a75;background:#02060c;padding:8px;
  box-shadow:0 0 30px rgba(20,120,170,.20),0 0 30px rgba(20,120,170,.10) inset}
canvas{display:block;width:100%;height:auto;image-rendering:auto}
.tag{position:absolute;font-size:9px;letter-spacing:1px;color:#ffb454;
  background:rgba(3,12,20,.78);padding:3px 7px;border:1px solid #6b5326}
.tag.tl{left:8px;top:8px}.tag.tr{right:8px;top:8px;color:#4ce0b0;border-color:#1d6b58}
.tag.bl{left:8px;bottom:8px;color:#7fb6cf;border-color:#1d5a75}
.bar{display:flex;justify-content:space-between;font-size:10px;color:#6f9db4;
  letter-spacing:1px;margin:8px 2px 14px}
.bar b{color:#4ce0b0;font-weight:500}
.sec{font-size:10px;letter-spacing:3px;color:#5f9db4;margin:16px 2px 8px;
  border-left:2px solid #ffb454;padding-left:8px}
.targets{display:grid;grid-template-columns:repeat(4,1fr);gap:7px}
.tgt{position:relative;border:1px solid #1d5a75;background:rgba(6,20,32,.8);
  padding:10px 2px 9px;text-align:center;cursor:pointer;transition:.15s;overflow:hidden}
.tgt .no{font-size:9px;color:#4a7c94;letter-spacing:1px}
.tgt .cn{font-size:15px;color:#dff4ff;margin:5px 0 3px;letter-spacing:2px}
.tgt .en{font-size:8px;color:#5f9db4;letter-spacing:1px}
.tgt.on{border-color:#ffb454;background:rgba(60,38,10,.55);box-shadow:0 0 16px rgba(255,180,84,.28)}
.tgt.on .cn{color:#ffd08a}.tgt.on:before{content:"";position:absolute;left:0;top:0;
  width:100%;height:2px;background:#ffb454}
.row{display:flex;gap:8px;align-items:center;margin-top:10px}
button{flex:1;border:1px solid #1d5a75;background:rgba(6,24,36,.9);color:#bfe9ff;
  font-size:13px;padding:11px 4px;letter-spacing:1px;cursor:pointer;transition:.12s}
button:active,button.hit{background:rgba(40,140,180,.45);border-color:#4ce0ff}
button.amber{border-color:#6b5326;color:#ffc678}
button.sm{flex:0 0 52px;font-size:17px;padding:9px 0}
button.tog{flex:1;font-size:11px;padding:9px 2px}
button.tog.off{color:#5f7f92;border-color:#17394a}
.zoom{display:flex;align-items:center;gap:10px;margin-top:12px;font-size:10px;color:#6f9db4}
input[type=range]{flex:1;-webkit-appearance:none;appearance:none;height:3px;background:#1d5a75;outline:none}
input[type=range]::-webkit-slider-thumb{-webkit-appearance:none;width:16px;height:16px;
  border:2px solid #ffb454;background:#102030;border-radius:0;cursor:pointer}
.zoom .v{font-size:14px;color:#ffc678;min-width:44px;text-align:right}
.hint{font-size:10px;line-height:1.85;color:#5f8ba3;margin-top:16px;
  border-top:1px solid #14384a;padding-top:10px;letter-spacing:.4px}
.hint b{color:#9fd4ea;font-weight:500}
.toast{position:fixed;left:50%;bottom:26px;transform:translateX(-50%);
  background:rgba(8,26,38,.95);border:1px solid #ffb454;color:#ffc678;
  font-size:12px;padding:9px 18px;opacity:0;transition:.25s;pointer-events:none;letter-spacing:1px}
.toast.show{opacity:1}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <h1>星球 · 分棱镜观测台</h1>
    <div class="sub mono">PRISM STAR CHART / PLANETARIUM</div>
    <div class="online mono"><i></i>SYS ONLINE</div>
  </header>

  <div class="chart">
    <canvas id="cv" width="240" height="240"></canvas>
    <div class="tag tl mono">TGT LOCK</div>
    <div class="tag tr mono" id="tagCls">TERRESTRIAL</div>
    <div class="tag bl mono" id="tagRot">ROT 000</div>
  </div>
  <div class="bar mono">
    <span>AP <b>PLANETARIUM</b></span><span id="stZoom">ZOOM x1.7</span><span id="stFps">FPS --</span>
  </div>

  <div class="sec mono">SELECT TARGET / 目标切换</div>
  <div class="targets" id="tgts"></div>

  <div class="sec mono">OPTICAL ZOOM / 光学放大</div>
  <div class="row">
    <button class="sm" onclick="zoom(-1)">-</button>
    <input type="range" id="zr" min="0" max="6" value="3" oninput="setZoom(this.value)">
    <button class="sm" onclick="zoom(1)">+</button>
  </div>
  <div class="zoom mono"><span>WIDE</span><span>拖动滑杆或在板上观察放大</span><span class="v" id="zv">x1.7</span></div>

  <div class="sec mono">PRISM IMAGING / 分棱镜成像</div>
  <div class="row" id="flips"></div>

  <div class="sec mono">PRISM CALIBRATION / 棱镜几何校准</div>
  <div class="row"><span class="mono" style="font-size:10px;color:#5f9db4">垂直拉伸</span>
    <input type="range" id="wr" min="100" max="220" value="100" oninput="setWarp(this.value)">
    <span class="mono v" id="wv" style="font-size:11px;color:#ffb454">100%</span></div>
  <div class="row"><span class="mono" style="font-size:10px;color:#5f9db4">画面上下</span>
    <input type="range" id="sr" min="-60" max="60" value="0" oninput="setShift(this.value)">
    <span class="mono v" id="sv" style="font-size:11px;color:#ffb454">0</span></div>
  <div class="row"><button class="tog amber" onclick="resetCal()">恢复默认校准</button></div>

  <div class="sec mono">SYSTEM / 系统</div>
  <div class="row">
    <button class="tog" id="btnSpin" onclick="toggle('spin')">自转 AUTO</button>
    <button class="tog" id="btnHud" onclick="toggle('hud')">星图 HUD</button>
    <button class="tog amber" onclick="act('act=scan')">扫描</button>
  </div>

  <div class="hint">
    板子自建热点 <b>PLANETARIUM</b>（无密码），浏览器打开 <b>192.168.4.1</b>。<br>
    屏幕<b>纯黑背景</b>在分棱镜里即透明，画面只有一颗立体自转的星球，<b>名字在星球正下方</b>。<br>
    一次反射式分棱镜做的是<b>左右（水平）镜像</b>，所以板子输出前做<b>整帧水平镜像</b>补偿；
    透过棱镜看到的字是正的、名字在星球下方。若字上下颠倒或跑到球上方，说明棱镜装法不同，
    在上方「分棱镜成像」里换一种即可。<br>
    V2.1 修复帧缓冲字节序后<b>直接看 LCD 也是正常配色</b>（此前彩虹油膜色是固件字节错位，不是棱镜色散）；
    V2.2 纹理重做为<b>多色相 64 色调色板 + 真实卫星观感</b>：深蓝海洋、绿棕大陆、白色旋涡云带、
    火星锈红暗区、土星高频条带、月球月海环形山；大气边改成连续柔和衰减，不再有球缘锐利亮线。
    球面有<b>临边昏暗与太阳反光</b>，看起来是从太空看下去的一颗立体球。<br>
    斜着看棱镜会把球体<b>压扁</b>、且像会偏下：用「垂直拉伸」「画面上下」两个滑杆实时校准，
    直到球变正圆、名字落在球下方中央；「恢复默认校准」可一键还原。<br>
    四张卡片切换 <b>地球 / 火星 / 土星 / 月球</b>，滑杆或 +/- <b>放大缩小</b>；
    网页 canvas 显示的是棱镜成像后的画面，与板子同步。<br>
    板子 <b>BOOT</b> 键短按切下一颗星球，长按开关自转。
  </div>
</div>
<div class="toast mono" id="toast"></div>

<script>
var P=[
 {cn:"地球",en:"EARTH",cls:"TERRESTRIAL",tint:[80,170,235]},
 {cn:"火星",en:"MARS",cls:"TERRESTRIAL",tint:[225,120,70]},
 {cn:"土星",en:"SATURN",cls:"GAS GIANT",tint:[235,205,150],ring:true},
 {cn:"月球",en:"MOON",cls:"SATELLITE",tint:[185,190,200]}];
var S={planet:0,zoom:3,radius:72,rot:0,spin:1,hud:0,flip:1,warp:100,shift:0,ring:0,fps:0};
var cv=document.getElementById('cv'),ctx=cv.getContext('2d');
var W=240,H=240,CX=120,CY=106,STEPS=[42,52,62,72,82,92,100];
var FLIPS=['不翻转','水平镜像 ★','180° 翻转','垂直镜像'];
var TEX_W=256,TEX_H=128,tex=null,texFor=-1,shade=null;
var img=ctx.createImageData(W,H);
var stars=[];
(function(){var s=20261229;function r(){s=(s*1103515245+12345)>>>0;return s;}
 for(var i=0;i<130;i++)stars.push([r()%W,r()%H,1+(r()%6)]);})();

function show(t){var e=document.getElementById('toast');e.textContent=t;e.classList.add('show');
 clearTimeout(show.t);show.t=setTimeout(function(){e.classList.remove('show')},1200);}
function act(q){fetch('/a?'+q).then(function(r){return r.text()}).then(function(t){
 if(t!=='ok')show(t);});}
function poll(){fetch('/s').then(function(r){return r.json()}).then(function(d){
 for(var k in d)S[k]=d[k];sync();}).catch(function(){});}

// ---- 与固件同构的程序化球面纹理（生成一次缓存） ----
function h2(ix,iy,s){var n=(ix*374761393+iy*668265263+s*1442695041)|0;
 n=((n^(n>>>13))*1274126177)|0;return ((n^(n>>>16))&65535)/65535;}
function vn(u,v,gw,gh,s){var x=u*gw,y=v*gh,x0=Math.floor(x),y0=Math.floor(y),
 fx=x-x0,fy=y-y0;fx=fx*fx*(3-2*fx);fy=fy*fy*(3-2*fy);
 var xa=((x0%gw)+gw)%gw,xb=(x0+1)%gw,ya=Math.max(0,Math.min(y0,gh)),yb=Math.max(0,Math.min(y0+1,gh));
 var a=h2(xa,ya,s),b=h2(xb,ya,s),c=h2(xa,yb,s),d=h2(xb,yb,s);
 return (a+(b-a)*fx)*(1-fy)+(c+(d-c)*fx)*fy;}
function fb(u,v,oc,bg,bh,s){var t=0,amp=.5,tot=0;
 for(var k=0;k<oc;k++){t+=amp*vn(u,v,bg*(1<<k),bh*(1<<k),s+k*37);tot+=amp;amp*=.5;}return t/tot;}
var CR=[];(function(){var s=7919;function r(){s=(s*1103515245+12345)>>>0;return s/4294967296;}
 for(var i=0;i<64;i++)CR.push([r(),.06+r()*.88,.012+r()*.043,.38*(.55+r()*.45)]);
 for(var i=0;i<10;i++)CR.push([r(),.06+r()*.88,.055+r()*.050,.44*(.55+r()*.45)]);})();
// v3 纹理：多色相真实卫星观感（与 gen_textures.py 同算法）
var CAP=240,CLD=[232,238,242],ICE=[224,234,240],MICE=[226,216,206],STORM=[240,228,198];
function cp3(r,g,b){return [Math.max(0,Math.min(CAP,r)),Math.max(0,Math.min(CAP,g)),Math.max(0,Math.min(CAP,b))];}
function cl1(v){return Math.max(0,Math.min(1,v));}
function buildTex(p){
 var a=new Uint8Array(TEX_W*TEX_H*3);
 for(var y=0;y<TEX_H;y++)for(var x=0;x<TEX_W;x++){
  var u=x/TEX_W,v=(y+.5)/TEX_H,lat=90-v*180,r,g,b,c;
  var ice=cl1((Math.abs(lat)-68)/16);
  if(p===0){
   var cont=fb(u,v,4,3,2,11)+.14*fb(u,v,3,7,5,91),
    land=cl1((cont-.478)*9),d=cl1((.505-cont)*3.4),
    oc=(fb(u,v,4,10,6,131)-.5)*.22,
    or=(6+28*(1-d))*(1+oc),og=(30+78*(1-d))*(1+oc),ob=(80+106*(1-d))*(1+oc),
    dry=cl1((fb(u,v,3,5,4,211)-.43)*2.6+cl1((Math.abs(lat)-16)/48)*.55),
    lr=52*(1-dry)+190*dry,lg=104*(1-dry)+126*dry,lb=62*(1-dry)+80*dry,
    ridge=cl1((fb(u,v,4,9,7,307)-.56)*3.2);
   lr*=1+ridge*.30;lg*=1+ridge*.30;lb*=1+ridge*.30;
   r=or*(1-land)+lr*land;g=og*(1-land)+lg*land;b=ob*(1-land)+lb*land;
   var cloud=(fb(u,v,4,6,11,401)+.30*fb(u,v,3,12,20,433))/1.30,
    band=.06*Math.sin(lat*Math.PI/19+2.2*fb(u,v,2,4,3,461)),
    cw=cl1((cloud+band-.525)*5.0);
   cw*=(.68+.32*Math.pow(Math.cos(lat*Math.PI/180),2));
   r=r*(1-cw)+CLD[0]*cw;g=g*(1-cw)+CLD[1]*cw;b=b*(1-cw)+CLD[2]*cw;
   r=r*(1-ice)+ICE[0]*ice;g=g*(1-ice)+ICE[1]*ice;b=b*(1-ice)+ICE[2]*ice;
  }else if(p===1){
   var h=fb(u,v,4,4,2,57),h2v=fb(u,v,3,7,4,133),
    dk=cl1((.50-h2v)*3.2)*.52;
   r=(146+76*h)*(1-dk);g=(68+56*h)*(1-dk);b=(40+36*h)*(1-dk);
   var cl=Math.max(Math.cos((.5-v)*Math.PI),.18),cr=0,rm=0;
   for(var i=0;i<22;i++){var q=[((i*37)%101)/101,.06+((i*53)%89)/89*.88,.016+((i*17)%40)/1000,.28];
    var du=Math.min(Math.abs(u-q[0]),1-Math.abs(u-q[0]))*cl,dv=v-q[1],
     dd=Math.sqrt(du*du+dv*dv)/q[2];if(dd>1.35)continue;
    if(dd<.72)cr-=q[3]*(1-dd/.72)*.85;if(dd>=.72&&dd<1.12)rm+=q[3]*(1-Math.abs(dd-.92)/.2)*.9;
    if(dd<.16)cr+=q[3]*.35;}
   r+=cr*175+rm*82;g+=cr*175+rm*82;b+=cr*175+rm*82;
   var ic=cl1((Math.abs(lat)-76)/10)*(.75+.25*h);
   r=r*(1-ic)+MICE[0]*ic;g=g*(1-ic)+MICE[1]*ic;b=b*(1-ic)+MICE[2]*ic;
  }else if(p===2){
   var wob=(fb(u,v,3,4,2,401)-.5)*.024,
    ss=Math.sin((v+wob)*Math.PI*13)+.50*Math.sin((v+wob)*Math.PI*27+.8)
     +.25*Math.sin((v+wob)*Math.PI*47+1.7)+(fb(u,v,3,6,3,503)-.5)*.42,
    t=cl1(.5+ss*.27);
   if(t<.34){r=116+40*t;g=92+34*t;b=60+26*t;}
   else if(t<.60){r=166+44*t;g=142+40*t;b=100+32*t;}
   else{r=212+34*t;g=194+30*t;b=148+34*t;}
   var du2=Math.min(Math.abs(u-.31),1-Math.abs(u-.31)),
    d2=Math.sqrt(Math.pow(du2/.055,2)+Math.pow((v-.40)/.030,2));
   if(d2<1){var wq=Math.pow(1-d2,1.2);r=r*(1-wq)+STORM[0]*wq;g=g*(1-wq)+STORM[1]*wq;b=b*(1-wq)+STORM[2]*wq;}
   var pole=cl1((Math.abs(lat)-74)/16)*.34;
   r*=1-pole*.30;g*=1-pole*.30;b*=1-pole*.30;
  }else{
   var hh=fb(u,v,4,4,2,71),base=92+116*hh,
    mare=cl1((.46-fb(u,v,3,3,2,211))*3.0);base*=1-.36*mare;
   var cl2=Math.max(Math.cos((.5-v)*Math.PI),.18),cr2=0,rm2=0;
   for(var j=0;j<CR.length;j++){var q2=CR[j],du3=Math.min(Math.abs(u-q2[0]),1-Math.abs(u-q2[0]))*cl2,
    dv3=v-q2[1],dd3=Math.sqrt(du3*du3+dv3*dv3)/q2[2];if(dd3>1.35)continue;
    if(dd3<.72)cr2-=q2[3]*(1-dd3/.72)*.85;
    if(dd3>=.72&&dd3<1.12)rm2+=q2[3]*(1-Math.abs(dd3-.92)/.2)*.9;
    if(dd3<.16)cr2+=q2[3]*.35;}
   var gg=Math.max(0,Math.min(255,base+cr2*165+rm2*100));
   r=gg*.94;g=gg*.97;b=gg;
  }
  c=cp3(r,g,b);
  var o=(y*TEX_W+x)*3;a[o]=c[0];a[o+1]=c[1];a[o+2]=c[2];
 }
 tex=a;texFor=p;}

function sync(){
 document.getElementById('zr').value=S.zoom;
 var z=(1+S.zoom*.22).toFixed(1);
 document.getElementById('zv').textContent='x'+z;
 document.getElementById('stZoom').textContent='ZOOM x'+z;
 document.getElementById('stFps').textContent='FPS '+S.fps;
 document.getElementById('tagCls').textContent=P[S.planet].cls;
 document.getElementById('tagRot').textContent='ROT '+('00'+S.rot).slice(-3);
 document.getElementById('btnSpin').textContent='自转 '+(S.spin?'AUTO':'OFF');
 document.getElementById('btnSpin').className='tog'+(S.spin?'':' off');
 document.getElementById('btnHud').textContent='星图 HUD '+(S.hud?'ON':'OFF');
 document.getElementById('btnHud').className='tog'+(S.hud?'':' off');
 var fs=document.querySelectorAll('#flips button');
 for(var j=0;j<fs.length;j++)fs[j].className='tog'+(j===S.flip?' amber':'');
 document.getElementById('wr').value=S.warp;
 document.getElementById('wv').textContent=S.warp+'%';
 document.getElementById('sr').value=S.shift;
 document.getElementById('sv').textContent=S.shift;
 var tg=document.querySelectorAll('.tag');
 for(var t=0;t<tg.length;t++)tg[t].style.display=S.hud?'':'none';
 var ts=document.querySelectorAll('.tgt');
 for(var i=0;i<ts.length;i++)ts[i].className='tgt'+(i===S.planet?' on':'');
 if(texFor!==S.planet)buildTex(S.planet);
}
function sel(i){S.planet=i;act('act=planet&id='+i);sync();show('目标锁定 '+P[i].cn);}
function setZoom(v){S.zoom=+v;act('act=zoom&v='+v);sync();}
function zoom(d){setZoom(Math.max(0,Math.min(6,S.zoom+d)));}
function toggle(k){S[k==='spin'?'spin':'hud']=S[k==='spin'?'spin':'hud']?0:1;
 act('act='+k+'&on='+S[k==='spin'?'spin':'hud']);sync();}

(function(){var h='';for(var i=0;i<4;i++)h+='<div class="tgt" onclick="sel('+i+')">'+
 '<div class="no mono">0'+(i+1)+'</div><div class="cn">'+P[i].cn+'</div>'+
 '<div class="en mono">'+P[i].en+'</div></div>';document.getElementById('tgts').innerHTML=h;
 var g='';for(var j=0;j<4;j++)g+='<button class="tog" onclick="setFlip('+j+')">'+FLIPS[j]+'</button>';
 document.getElementById('flips').innerHTML=g;})();
function setFlip(v){S.flip=v;act('act=flip&v='+v);sync();show('成像 '+FLIPS[v]);}
function setWarp(v){S.warp=+v;act('act=warp&v='+v);sync();}
function setShift(v){S.shift=+v;act('act=shift&v='+v);sync();}
function resetCal(){S.flip=1;S.warp=100;S.shift=0;act('act=cal');sync();show('棱镜校准已复位');}

// ---- 星图绘制（与板子同一套 3D 球面 + 战术 HUD） ----
// 与固件一致：球面映射/光照/大气只随缩放与轴倾角变化，缓存后每帧仅查表
var cache=null,cacheKey='';
function buildCache(){
 var R=STEPS[S.zoom],tilt=[-.30,-.26,-.44,-.12][S.planet],
  ct=Math.cos(tilt),st=Math.sin(tilt),
  specA=[.24,.08,.10,.03][S.planet],atmoA=[8,5,6,2][S.planet]/8,
  uM=new Uint8Array(W*H),vM=new Uint8Array(W*H),lvM=new Uint8Array(W*H),
  eM=new Uint8Array(W*H),hM=new Uint8Array(W*H),bgB=new Uint8Array(W*H);
 for(var y=0;y<H;y++)for(var x=0;x<W;x++){
  var i=y*W+x,nx=(x-CX)/R,ny=(y-CY)/R,r2=nx*nx+ny*ny,
   dp=nx*(-.38)+ny*(-.30);
  var dd=Math.sqrt((x-CX)*(x-CX)+(y-CY)*(y-CY))/170;
  bgB[i]=Math.floor(3+6*(1-Math.min(1,dd)));
  if(r2>=1){lvM[i]=255;
   var rq=Math.sqrt(r2),fall=1-(rq-1)/.11,
    side=.30+.70*Math.max(0,Math.min(1,.5+dp/rq/.8));
   hM[i]=fall>0?Math.floor(fall*fall*side*4*atmoA):0;
   continue;}
  var nz=Math.sqrt(1-r2),ay=ny*ct+nz*st,az=-ny*st+nz*ct,
   lat=Math.asin(Math.max(-1,Math.min(1,ay))),
   v=Math.max(0,Math.min(TEX_H-1,Math.floor((.5-lat/Math.PI)*TEX_H))),
   lon=Math.atan2(nx,az),
   dot=dp+nz*.87,lit=dot>0?Math.pow(dot,.82):0,
   limbDark=.78+.22*nz,spc=Math.pow(Math.max(0,Math.min(1,dot)),26)*specA;
  uM[i]=(Math.floor((lon/(2*Math.PI)+.5)*TEX_W))&(TEX_W-1);
  vM[i]=v;
  lvM[i]=Math.floor(Math.max(0,Math.min(1,lit*limbDark+spc))*(40-1));
  var limb=r2>.72?4*Math.pow((r2-.72)/.28,2):0;
  eM[i]=Math.floor(limb*(.25+.75*lit)*atmoA);
 }
 cache={uM:uM,vM:vM,lvM:lvM,eM:eM,hM:hM,bgB:bgB,R:R};
 cacheKey=S.planet+'_'+S.zoom;
}
function draw(ms){
 if(cacheKey!==S.planet+'_'+S.zoom)buildCache();
 var R=cache.R,uOff=Math.floor((S.rot/360)*TEX_W)&(TEX_W-1),
  isRing=P[S.planet].ring,ringA=-.30,ca=Math.cos(ringA),sa=Math.sin(ringA),kk=.30,
  rin=R*1.32,rout=R*2.30,gap=R*1.86,gw=R*.075,
  uM=cache.uM,vM=cache.vM,lvM=cache.lvM,eM=cache.eM,hM=cache.hM,bgB=cache.bgB,
  d=img.data,ton=S.hud;
 for(var y=0;y<H;y++)for(var x=0;x<W;x++){
  var o=(y*W+x)*4,i=y*W+x,
   rr=ton?1*(1-(bgB[i]-3)/6*.4):0,gg=ton?1:0,bb=ton?bgB[i]:0;
  // 环（远侧）
  var du=x-CX,dv=y-CY,ru=du*ca+dv*sa,rv=-du*sa+dv*ca,
   rrad=Math.sqrt(ru*ru+(rv/kk)*(rv/kk)),inRing=isRing&&rrad>=rin&&rrad<=rout&&Math.abs(rrad-gap)>=gw,
   lum=0,near=rv>0;
  if(inRing){var t=(rrad-rin)/(rout-rin);lum=t<.18?42:(t<.53?92:70);
   lum*= .82+.18*Math.sin(rrad*1.3);if(ru>=0)lum*=.86;
   if(!near){rr=230*lum/100;gg=200*lum/100;bb=140*lum/100;}}
  // 球
  var lv=lvM[i];
  if(lv===255){ // 球外迎光侧大气光晕
   var hh=hM[i]/16;
   if(hh){var th=P[S.planet].tint;rr=rr*(1-hh)+th[0]*hh;gg=gg*(1-hh)+th[1]*hh;bb=bb*(1-hh)+th[2]*hh;}
  }else{
   var uu=(uM[i]+uOff)&(TEX_W-1),to=(vM[i]*TEX_W+uu)*3,
   f=.06+lv/(40-1)*1.30,
   tr=tex[to]*f,tg=tex[to+1]*f,tb=tex[to+2]*f;
   var e=eM[i]/16;
   if(e){var tc=P[S.planet].tint;tr=tr*(1-e)+tc[0]*e;tg=tg*(1-e)+tc[1]*e;tb=tb*(1-e)+tc[2]*e;}
   rr=tr;gg=tg;bb=tb;
  }
  // 环（近侧）
  if(inRing&&near){rr=230*lum/100;gg=200*lum/100;bb=140*lum/100;}
  d[o]=rr;d[o+1]=gg;d[o+2]=bb;d[o+3]=255;
 }
 ctx.putImageData(img,0,0);
 if(ton){
  // 星点
  for(var i=0;i<stars.length;i++){var q=stars[i],br=(q[2]>4?255:(q[2]>2?200:110));
   ctx.fillStyle='rgba('+br+','+Math.min(255,br+20)+',255,'+(.25+q[2]*.10)+')';
   ctx.fillRect(q[0],q[1],q[2]>5?2:1,q[2]>5?2:1);}
  // 网格
  ctx.strokeStyle='rgba(30,105,135,.20)';ctx.lineWidth=1;
  ctx.beginPath();for(var g=0;g<W;g+=30){ctx.moveTo(g+.5,0);ctx.lineTo(g+.5,H);ctx.moveTo(0,g+.5);ctx.lineTo(W,g+.5);}ctx.stroke();
  // 同心轨道虚线圆
  ctx.strokeStyle='rgba(70,170,205,.34)';ctx.setLineDash([3,7]);
  for(var k=0;k<3;k++){ctx.beginPath();ctx.arc(CX,CY,58+k*28,0,2*Math.PI);ctx.stroke();}
  ctx.setLineDash([]);
  // 方位刻度
  ctx.strokeStyle='#2d9fbf';
  for(var a=0;a<360;a+=15){var th=(a-90)*Math.PI/180,ln=(a%45===0?7:3);
   ctx.beginPath();ctx.moveTo(CX+112*Math.cos(th),CY+112*Math.sin(th));
   ctx.lineTo(CX+(112+ln)*Math.cos(th),CY+(112+ln)*Math.sin(th));ctx.stroke();}
  // 扫掠线
  var ang=(ms%6000)*.0010472;
  ctx.strokeStyle='rgba(70,200,235,.40)';ctx.beginPath();ctx.moveTo(CX,CY);
  ctx.lineTo(CX+108*Math.cos(ang),CY+108*Math.sin(ang));ctx.stroke();
  // 锁定四角括号
  var RR=R+10,L=12;ctx.strokeStyle='#ffb454';ctx.lineWidth=1.6;ctx.beginPath();
  for(var q2=0;q2<4;q2++){var sx=(q2===0||q2===3)?-1:1,sy2=(q2<2)?-1:1,
   bx=CX+sx*RR,by=CY+sy2*RR;ctx.moveTo(bx,by);ctx.lineTo(bx-sx*L,by);
   ctx.moveTo(bx,by);ctx.lineTo(bx,by-sy2*L);}ctx.stroke();ctx.lineWidth=1;
  // 十字准星
  ctx.strokeStyle='#7fe6ff';ctx.beginPath();
  ctx.moveTo(CX-8,CY);ctx.lineTo(CX-4,CY);ctx.moveTo(CX+4,CY);ctx.lineTo(CX+8,CY);
  ctx.moveTo(CX,CY-8);ctx.lineTo(CX,CY-4);ctx.moveTo(CX,CY+4);ctx.lineTo(CX,CY+8);ctx.stroke();
  // 扫描线 + 标题栏
  var sy=(ms/14)%H;ctx.fillStyle='rgba(80,205,240,.16)';ctx.fillRect(0,sy,W,1);
  ctx.fillStyle='rgba(3,12,20,.72)';ctx.fillRect(0,0,W,22);
  ctx.fillStyle='#2d9fbf';ctx.fillRect(0,21,W,1);
  ctx.font='9px monospace';ctx.fillStyle='#8fe4ff';ctx.fillText('STAR CHART / ',8,14);
  ctx.fillStyle='#eafcff';ctx.font='12px sans-serif';ctx.fillText('星球观测台',86,15);
  ctx.font='9px monospace';ctx.fillStyle='#4ce0b0';ctx.fillText(S.spin?'AUTO SPIN':'SPIN OFF',183,14);
 }
 // 星球名字：居中显示在球体正下方（与板子同一套位置逻辑）
 var top=CY+R+7,avail=H-top,sc=avail>=40?2:(avail>=20?1:0);
 if(sc>0){
  ctx.textAlign='center';ctx.textBaseline='top';
  ctx.font=(16*sc)+'px "PingFang SC","Microsoft YaHei",sans-serif';
  ctx.fillStyle='#eafcff';ctx.fillText(P[S.planet].cn,CX,top);
  var ey=top+16*sc+3,es=(ey+14<=H)?2:1;
  ctx.font=(7*es)+'px monospace';ctx.fillStyle='#5fcfef';ctx.fillText(P[S.planet].en,CX,ey);
  ctx.textAlign='left';ctx.textBaseline='alphabetic';
 }
}
var last=0;
function frame(ms){if(ms-last>42){last=ms;draw(ms);}requestAnimationFrame(frame);}
sync();poll();setInterval(poll,700);requestAnimationFrame(frame);
</script>
</body>
</html>
)rawliteral";
