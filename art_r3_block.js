/* ==========================================================================
   ART-PASS v20261212b —— 三维侧美术：真实扫描材质 / 玻璃反射 / 分档灯光同步
   只改绘制与灯光，不碰模型几何、热点语义、行走与叙事。
   材质：7 组 CC0 扫描材质（ambientCG），反照率 / 法线(或凹凸) / 粗糙度三张贴图，
         内嵌在 <script id="art-tex"> 里，零外部请求；按真实尺度做盒式贴图坐标。
   ========================================================================== */
var ART = {glass:null, sig:'', tex:{}, raw:null, n:0, lite:null, mats:0};
var ART_C = {warm:0xe0b877, cold:0x8bb2d2, glass:0xb0cee8, night:0x07080a, goldD:0x8a7140, wall:0x1f3a2e, uv:0x592ad6, silent:0x8892a0};

/* 材质规格：t = 贴图组，s = 一张贴图铺多少米（真实尺度），tint/tintK = 染色（只用色板十色），
   rough = 粗糙度基数（再乘粗糙度贴图），metal = 金属度，bump = 法线太平，改用凹凸贴图 */
var ART_TEX_SPEC = {
  stone_floor:  {t:'floor',   s:1.8,  tint:0xffffff,    rough:.85, metal:0,  bump:.010},
  wall_plaster: {t:'plaster', s:2.2,  tint:0x1f3a2e,    rough:.94, metal:0},
  ceiling:      {t:'plaster', s:2.2,  tint:0x8892a0, tintK:.22, rough:1, metal:0},
  dark_wood:    {t:'wood',    s:.7,   tint:0xe0b877,    rough:.70, metal:0},
  door:         {t:'wood',    s:.9,   tint:0x8a7140, tintK:.55, rough:.72, metal:0},
  gold_trim:    {t:'gold',    s:.35,  tint:0xffffff,    rough:.55, metal:.92, bump:.0015},
  brushed_metal:{t:'brass',   s:.3,   tint:0xffffff,    rough:.50, metal:.85},
  paper:        {t:'paper',   s:.3,   tint:0xe0b877, tintK:.60, rough:.92, metal:0},
  chair_fabric: {t:'fabric',  s:.4,   tint:0xe0b877, tintK:.16, rough:1,   metal:0}
};

/* 按部件覆盖：修复台面是木头的，不是金属；摄像头 / 灯架 / 轨道 / 监视器外框只要一点铜色，不要镜面 */
var ART_NODE_SPEC = {
  lab_top:{t:'wood', s:.7, tint:0xe0b877, tintK:.62, rough:.5, metal:0},
  camera:{t:'brass', s:.2, tint:0x8a7140, tintK:.7, rough:.6, metal:.45},
  lamp_rod:{t:'brass', s:.2, tint:0x8a7140, tintK:.8, rough:.6, metal:.5},
  rail:{t:'brass', s:.3, tint:0x8a7140, tintK:.8, rough:.6, metal:.5},
  monitor_frame:{t:'wood', s:.5, tint:0xffffff, rough:.7, metal:0}
};

/* 环境反射：程序生成的等距柱状图——暖光在上偏左、冷蓝在下偏右，与片子光位一致；只给金属用 */
function artEnv(){
  if(ART.env) return ART.env;
  var c = document.createElement('canvas'); c.width = 256; c.height = 128; var g = c.getContext('2d');
  g.fillStyle = '#07080a'; g.fillRect(0,0,256,128);                       /* 夜底 */
  var gr = g.createLinearGradient(0,0,0,128); gr.addColorStop(0,'rgba(224,184,119,.22)'); gr.addColorStop(.5,'rgba(139,178,210,.07)'); gr.addColorStop(1,'rgba(7,8,10,0)');
  g.fillStyle = gr; g.fillRect(0,0,256,128);
  var w = g.createRadialGradient(70,30,2,70,30,70); w.addColorStop(0,'rgba(224,184,119,.95)'); w.addColorStop(1,'rgba(224,184,119,0)'); g.fillStyle = w; g.fillRect(0,0,256,128);
  var k = g.createRadialGradient(200,60,2,200,60,60); k.addColorStop(0,'rgba(139,178,210,.45)'); k.addColorStop(1,'rgba(139,178,210,0)'); g.fillStyle = k; g.fillRect(0,0,256,128);
  var t = new THREE.CanvasTexture(c); t.mapping = THREE.EquirectangularReflectionMapping; ART.env = t; return t;
}

/* 载入内嵌贴图（data: URL，不产生网络请求） */
function artTextures(){
  if(ART.tex.__loaded) return;
  var el = document.getElementById('art-tex'); if(!el) return;
  try{ ART.raw = JSON.parse(el.textContent); }catch(e){ return; }
  var L = new THREE.TextureLoader();
  Object.keys(ART.raw).forEach(function(k){
    var t = {};
    ['map','nrm','rgh','bmp'].forEach(function(p){
      if(!ART.raw[k][p]) return;
      var tex = L.load('data:image/jpeg;base64,' + ART.raw[k][p], function(){ ART.n++; });
      tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
      if(p === 'map') tex.encoding = THREE.sRGBEncoding;
      tex.anisotropy = 2;
      t[p] = tex;
    });
    ART.tex[k] = t;
  });
  ART.tex.__loaded = true;
}

/* 盒式贴图坐标：按三角面朝向选投影面，用米做单位，纹理在每件家具 / 每面墙 / 地面上都是真实尺度 */
function artUV(o, s){
  var g = o.geometry, pos0 = g.attributes.position;
  if(!pos0 || !g.attributes.uv) return;
  var ng = (g.index && g.index.count) ? g.toNonIndexed() : g.clone();
  var p = ng.attributes.position, uv = ng.attributes.uv, i, j;
  for(i = 0; i < p.count; i += 3){
    var ax=p.getX(i),ay=p.getY(i),az=p.getZ(i), bx=p.getX(i+1),by=p.getY(i+1),bz=p.getZ(i+1), cx=p.getX(i+2),cy=p.getY(i+2),cz=p.getZ(i+2);
    var X=Math.abs((by-ay)*(cz-az)-(bz-az)*(cy-ay)), Y=Math.abs((bz-az)*(cx-ax)-(bx-ax)*(cz-az)), Z=Math.abs((bx-ax)*(cy-ay)-(by-ay)*(cx-ax));
    for(j = 0; j < 3; j++){
      var x=p.getX(i+j), y=p.getY(i+j), z=p.getZ(i+j);
      if(X >= Y && X >= Z) uv.setXY(i+j, z/s, y/s); else if(Y >= Z) uv.setXY(i+j, x/s, z/s); else uv.setXY(i+j, x/s, y/s);
    }
  }
  uv.needsUpdate = true; o.geometry = ng;
}

/* 画心贴图坐标：建模时画心是个方盒，UV 是盒体展开图，正面只落到垫图的一个碎片上，
   原版因此看不到《蒙娜丽莎》。这里只把 +Z 那一格的 UV 修成整幅图，垫图与材质原样（C2RMF 公有领域扫描件）。 */
function artMonaUV(o){
  var g = o.geometry, pos = g.attributes.position, nor = g.attributes.normal, uv = g.attributes.uv;
  if(!pos || !nor || !uv) return;
  g.computeBoundingBox();
  var b = g.boundingBox, w = b.max.x - b.min.x, h = b.max.y - b.min.y;
  for(var i = 0; i < pos.count; i++){
    if(nor.getZ(i) > 0.9) uv.setXY(i, (pos.getX(i) - b.min.x) / w, (pos.getY(i) - b.min.y) / h);
    else uv.setXY(i, 0.002, 0.002);
  }
  uv.needsUpdate = true;
  /* 画心位置：建模时内框 mona_frame_in 是个实心木盒（z ±0.06），把画心（z ±0.015）整个包在里面，
     原版露出来的一直是木盒正面。热点 mona 的坐标标在 z=-2.72 —— 作者本意画心就在那个面上，
     这里把画心节点前移到该面（只动一个节点的位移，不动几何、热点与叙事）。 */
  if(!o.userData.artMonaMoved){
    o.position.z += 0.077;
    o.userData.artMonaMoved = true;
  }
}

function artMaterials(o){
  var m = o.material, n = (m && m.name) || '';
  if(!m || !n) return;
  if(n === 'mona_canvas'){ artMonaUV(o); return; }         /* 画心：垫图与材质原样，只修 UV 与位置 */
  if(!m.isMeshStandardMaterial) return;
  if(n === 'lamp_glow'){ m.emissive.setHex(ART_C.warm); m.needsUpdate = true; return; }     /* 钨丝灯 */
  if(n === 'screen'){ m.emissive.setHex(ART_C.cold); m.emissiveIntensity = .42; m.needsUpdate = true; return; }   /* 老式监视器冷光 */
  if(n === 'uv_lamp'){ m.emissive.setHex(ART_C.uv); m.needsUpdate = true; return; }         /* 紫外灯管 */
  var sp = ART_TEX_SPEC[n], T = ART.tex[sp && sp.t];
  if(!sp || !T || !T.map) return;
  if(ART_NODE_SPEC[o.name]){
    /* 多个部件共用同一个材质对象：按部件覆盖时必须克隆，否则后赋的会覆盖先赋的 */
    m = o.material = m.clone(); sp = ART_NODE_SPEC[o.name];
  }
  T = ART.tex[sp.t]; if(!T || !T.map) return;
  artUV(o, sp.s);
  if(sp.metal){ m.envMap = artEnv(); m.envMapIntensity = .85; } else { m.envMap = null; }
  m.map = T.map;
  /* 染色：规格色是 sRGB，渲染器按线性空间解释 —— 先转线性，墙才真是 #1f3a2e 那么深 */
  m.color.setHex(sp.tint).convertSRGBToLinear(); if(sp.tintK) m.color.multiplyScalar(sp.tintK);
  m.metalness = sp.metal;
  m.roughness = sp.rough;
  m.roughnessMap = T.rgh || null;
  if(sp.bump && (T.bmp || T.map)){ m.bumpMap = (T.bmp && T.map !== T.bmp) ? T.bmp : T.map; m.bumpScale = sp.bump; m.normalMap = null; }
  else { m.normalMap = T.nrm || null; m.normalScale.set(.55,.55); m.bumpMap = null; }
  m.needsUpdate = true;
  o.userData.artMat = n; o.userData.artMaps = {nrm:m.normalMap, rgh:m.roughnessMap, bmp:m.bumpMap};
  ART.mats++;
}

/* 性能降级联动：L3 起（简合成 / 简滤镜 / 静态）卸掉法线 / 凹凸 / 粗糙度贴图，只留反照率；回到低档自动恢复 */
function artTierLite(){
  var lite = (typeof FX_TIER !== 'undefined') && FX_TIER >= 3;
  if(ART.lite === lite || !R.model) return;
  ART.lite = lite;
  R.model.traverse(function(o){
    var m = o.material, k = o.userData && o.userData.artMaps;
    if(!m || !m.isMeshStandardMaterial || !k) return;
    m.normalMap = lite ? null : k.nrm; m.bumpMap = lite ? null : k.bmp; m.roughnessMap = lite ? null : k.rgh;
    m.roughness = lite ? (ART_TEX_SPEC[o.userData.artMat] ? Math.min(1, ART_TEX_SPEC[o.userData.artMat].rough * 1.6) : .8) : ART_TEX_SPEC[o.userData.artMat].rough;
    m.needsUpdate = true;
  });
}

/* 玻璃母题：同一块玻璃既「反射人物」又「透出画心」。
   ① 边棱高光：每块玻璃板的棱线（冷青色 LineSegments）
   ② 内侧痕迹：贴在前面板画侧的一层——拇指印脊线 + 下沿旧痕
   ③ 调查者自己的影子：头肩剪影（无五官），站在画前就压在她脸上
   ④ 伊利亚的倒影：按镜面几何把他的人形镜像到玻璃后面，只在视线确实穿过玻璃板时出现 */
function artGlass(R){
  if(ART.glass || !R.model) return;
  var G = {edge:[], self:null, ilya:null, gz:-1.81};
  R.model.traverse(function(o){
    if(!o.isMesh || !o.material || o.material.name !== 'glass') return;
    var m = o.material;
    m.opacity = .085; m.roughness = .04; m.metalness = .28; m.needsUpdate = true;      /* 板体减薄：玻璃感交给边棱 / 痕迹 / 倒影，画心必须透出来 */
    var ln = new THREE.LineSegments(new THREE.EdgesGeometry(o.geometry, 20),
      new THREE.LineBasicMaterial({color:ART_C.glass, transparent:true, opacity:.40}));
    ln.renderOrder = 3; o.add(ln); G.edge.push(ln);
  });
  /* ② 内侧痕迹 */
  var mc = document.createElement('canvas'); mc.width = 256; mc.height = 384;
  var g = mc.getContext('2d');
  g.clearRect(0,0,256,384);
  var sm = g.createRadialGradient(150,104,4,150,104,62); sm.addColorStop(0,'rgba(255,255,255,.13)'); sm.addColorStop(1,'rgba(255,255,255,0)');
  g.fillStyle = sm; g.fillRect(0,0,256,384);
  g.strokeStyle = 'rgba(255,255,255,.34)'; g.lineWidth = 1.3;
  for(var r = 4; r <= 40; r += 4.2){ g.beginPath(); g.ellipse(150,104,r * .78,r,0.18,0,Math.PI * 2); g.stroke(); }
  g.strokeStyle = 'rgba(255,255,255,.13)'; g.lineWidth = 2.4; g.beginPath();
  for(var x = 0; x <= 256; x += 8){ var y = 296 + Math.sin(x * .11) * 2.2; if(x === 0) g.moveTo(x,y); else g.lineTo(x,y); }
  g.stroke();
  g.strokeStyle = 'rgba(255,255,255,.09)'; g.lineWidth = 1.1;
  g.beginPath(); g.moveTo(30,60); g.lineTo(96,210); g.stroke();
  g.beginPath(); g.moveTo(214,40); g.lineTo(176,150); g.stroke();
  var marks = new THREE.Mesh(new THREE.PlaneGeometry(.5,.75),
    new THREE.MeshBasicMaterial({map:new THREE.CanvasTexture(mc), color:ART_C.glass, transparent:true, opacity:.22, depthWrite:false, side:THREE.DoubleSide}));   /* 痕迹只做提示，画心必须透出来 */
  marks.position.set(.08,1.66,G.gz - 0.006); marks.renderOrder = 2; R.scene.add(marks);
  /* ③ 调查者的影子（头肩剪影，不露正脸） */
  var sc = document.createElement('canvas'); sc.width = 128; sc.height = 192;
  var s = sc.getContext('2d');
  var hd = s.createRadialGradient(64,58,6,64,58,30); hd.addColorStop(0,'rgba(255,255,255,.92)'); hd.addColorStop(1,'rgba(255,255,255,0)');
  s.fillStyle = hd; s.fillRect(0,0,128,140);
  s.save(); s.translate(64,176); s.scale(1,.56);
  var sh = s.createRadialGradient(0,0,10,0,0,64); sh.addColorStop(0,'rgba(255,255,255,.95)'); sh.addColorStop(1,'rgba(255,255,255,0)');
  s.fillStyle = sh; s.fillRect(-70,-70,140,140); s.restore();
  var self = new THREE.Mesh(new THREE.PlaneGeometry(1,1.5),
    new THREE.MeshBasicMaterial({map:new THREE.CanvasTexture(sc), color:ART_C.night, transparent:true, opacity:.34, depthWrite:false}));
  self.renderOrder = 4; self.visible = false; R.scene.add(self);
  /* ④ 伊利亚的倒影（镜面几何：z' = 2g − z，z 向取反） */
  var src = R.scene.getObjectByName('figure_ilya');
  if(src){
    var cl = src.clone(true); cl.name = 'art_ilya_reflection';
    cl.traverse(function(o){ if(o.isMesh){ o.material = new THREE.MeshBasicMaterial({color:ART_C.glass, transparent:true, opacity:.15, depthWrite:false, side:THREE.DoubleSide}); o.renderOrder = 5; } });
    cl.visible = false; R.scene.add(cl); G.ilya = cl;
  }
  G.self = self; G.marks = marks; ART.glass = G;
}

function artUpdateGlass(R){
  var G = ART.glass; if(!G || !R.on) return;
  var p = R.camera.position, gz = G.gz, d = p.z - gz;
  var facing = Math.cos(R.yaw) > 0.25;                       /* 面向画墙 */
  var vis = facing && d > 0.25 && d < 6 && Math.abs(p.x) < 1.7;
  G.self.visible = vis;
  if(vis){
    /* 镜像几何：影子落在玻璃面上的尺寸 = 身宽 × d/(2d)，恒为半身宽，不随距离放大 */
    var w = 0.26;
    G.self.position.set(Math.max(-.62,Math.min(.62,p.x)), p.y + 0.05 - 0.445 * w, gz + 0.004);
    G.self.scale.set(w, w, 1);
  }
  var src = R.scene.getObjectByName('figure_ilya');
  if(G.ilya && src){
    G.ilya.position.set(src.position.x, src.position.y, 2 * gz - src.position.z);
    G.ilya.scale.set(src.scale.x, src.scale.y, -src.scale.z);
    G.ilya.rotation.y = -src.rotation.y;
    var qz = 2 * gz - src.position.z, show = false;
    if(facing && src.position.z > gz && (qz - p.z) < -0.001){
      var t = (gz - p.z) / (qz - p.z), xh = p.x + t * (src.position.x - p.x);
      show = t > 0 && t < 1 && Math.abs(xh) < 0.62;
    }
    G.ilya.visible = show && src.visible;
  }
}

/* 色温阶梯变量变化 → 同步三维灯光（每 20 帧读一次，几乎无开销） */
function artPollStage(){
  var sig = '';
  try{
    var cs = getComputedStyle(document.documentElement);
    sig = [cs.getPropertyValue('--st-warm'), cs.getPropertyValue('--st-cold'), cs.getPropertyValue('--st-lift'),
           document.body.classList.contains('lightsout') ? 1 : 0,
           document.getElementById('stage').classList.contains('blackout') ? 1 : 0,
           (typeof FX_TIER !== 'undefined') ? FX_TIER : 0].join('|');
  }catch(e){}
  if(sig !== ART.sig){ ART.sig = sig; artTierLite(); applyStageLight(); }
}

