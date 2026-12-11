# -*- coding: utf-8 -*-
"""ART-PASS v20261212 —— 把分镜集的美术规格落进 index.html 的美术层。
可复跑：每次都从 git HEAD 的原始 index.html 开始（见 run 方式），逐条断言命中，输出 changes_log.json。
不改：剧情文本、结局与信任值逻辑、房间拓扑与热点语义、5.4cm 标注、授权声明、画心垫图、降级与减弱动效、零外部请求。"""
import colorsys, json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "index.html")
LOG = []

# ── 色板 token（分镜集十色）+ 纸色阶 ────────────────────────────────
PAL = {"c-night": (7, 8, 10), "c-gold": (201, 162, 94), "c-gold-d": (138, 113, 64), "c-warm": (224, 184, 119),
       "c-cold": (139, 178, 210), "c-glass": (176, 206, 232), "c-silent": (136, 146, 160), "c-crack": (180, 82, 63),
       "c-uv": (89, 42, 214), "c-wall": (31, 58, 46)}
NEUT = {"t-paper": (231, 226, 215), "t-ink": (166, 160, 148), "t-dim": (109, 105, 95), "t-dim2": (78, 75, 68)}

def to_lab(c):
    def f(v):
        v /= 255.0
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = [f(x) for x in c]
    x = (r * 0.4124 + g * 0.3576 + b * 0.1805) / 0.95047
    y = (r * 0.2126 + g * 0.7152 + b * 0.0722)
    z = (r * 0.0193 + g * 0.1192 + b * 0.9505) / 1.08883
    g2 = lambda t: t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116
    fx, fy, fz = g2(x), g2(y), g2(z)
    return (116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz))

def dist(a, b):
    la, lb = to_lab(a), to_lab(b)
    return sum((x - y) ** 2 for x, y in zip(la, lb)) * (1.0 if False else 1.0)

def classify(r, g, b):
    """返回 (token 名, 是否夜底)。暗面→夜底；低饱和/极亮→纸色阶；其余按 Lab 最近邻归入十色。"""
    V = max(r, g, b) / 255.0
    if V < 0.19:
        return "c-night"
    _, la, lb = to_lab((r, g, b))
    pool = NEUT if (la * la + lb * lb) ** 0.5 < 12 else {k: v for k, v in PAL.items() if k != "c-night"}
    return min(pool, key=lambda k: dist((r, g, b), pool[k]))

def num(x):
    return ("%.3f" % x).rstrip("0").rstrip(".") if x < 1 else "1"

HEX = re.compile(r"#([0-9a-fA-F]{3,8})\b")
RGBA = re.compile(r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*(?:,\s*([\d.]+)\s*)?\)")

def map_css_block(css, where, note="色板 token 化"):
    """对一段 CSS / cssText 做字面量→token 映射。data-URI 内部不能使用 var()，只换数值。"""
    out, i, spans = [], 0, []
    for m in re.finditer(r'url\("data:[^"]*"\)', css):
        spans.append((m.start(), m.end()))
    def in_uri(pos):
        return any(a <= pos < b for a, b in spans)
    def selector_of(pos):
        head = css[:pos]
        j = head.rfind("{")
        if j < 0:
            return "(root)"
        k = max(head.rfind("}", 0, j), head.rfind(";", 0, j))
        return re.sub(r"\s+", " ", head[k + 1:j]).strip()[:70]
    events = [(m.start(), m.end(), "hex", m) for m in HEX.finditer(css)] + [(m.start(), m.end(), "rgb", m) for m in RGBA.finditer(css)]
    events.sort(key=lambda e: e[0])
    last_end = 0
    for st, en, kind, m in events:
        if st < last_end or css[en:en + 1] == "{":
            continue
        if kind == "hex":
            h = m.group(1)
            if len(h) in (3, 4):
                h = "".join(ch * 2 for ch in h)
            if len(h) not in (6, 8):
                continue
            r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
            a = int(h[6:8], 16) / 255.0 if len(h) == 8 else 1.0
            atext = None
        else:
            r, g, b = int(m.group(1)), int(m.group(2)), int(m.group(3))
            a = float(m.group(4)) if m.group(4) is not None else 1.0
            atext = m.group(4)
        tok = classify(r, g, b)
        if in_uri(st):
            pr, pg, pb = PAL.get(tok) or NEUT[tok]
            new = "#%02x%02x%02x" % (pr, pg, pb)
        elif (r, g, b) == (176, 206, 232) and abs(a - 0.10) < 1e-9:
            new = "var(--c-glass-veil)"
        elif a >= 1.0 and kind == "hex":
            new = "var(--%s)" % tok
        else:
            at = atext if atext is not None else num(a)
            new = "rgba(var(--%s-rgb),%s)" % (tok, at)
        out.append(css[last_end:st]); out.append(new); last_end = en
        LOG.append({"file": "index.html", "where": where + " › " + selector_of(st), "old": m.group(0), "new": new, "spec": note})
    out.append(css[last_end:])
    return "".join(out)

# ── 逐条精确替换（必须恰好命中 count 次）────────────────────────────
def rep(s, old, new, where, spec, count=1):
    n = s.count(old)
    assert n == count, "命中 %d 次（期望 %d）：%s" % (n, count, old[:90])
    LOG.append({"file": "index.html", "where": where, "old": old.strip()[:300], "new": new.strip()[:300], "spec": spec})
    return s.replace(old, new)

def section(s, start, end, new, where, spec):
    i = s.index(start); assert s.count(start) == 1, start
    j = s.index(end, i); assert s.count(end) == 1, end
    LOG.append({"file": "index.html", "where": where, "old": s[i:j].strip()[:420], "new": new.strip()[:420], "spec": spec})
    return s[:i] + new + s[j:]

def tokens_block():
    L = []
    L.append("  /* ══ ART-PASS v20261212 · 色板 token（分镜集十色，全站唯一真值）═══════════════")
    L.append     ("     用法：实色 var(--c-gold)；带透明度 rgba(var(--c-gold-rgb),.3)。")
    L.append     ("     纸色阶 = 暖光同色相(40°)去饱和的文字色阶，只用于正文与弱化文字。 */")
    for k, (r, g, b) in PAL.items():
        L.append("  --%s:#%02x%02x%02x; --%s-rgb:%d,%d,%d;" % (k, r, g, b, k, r, g, b))
    L.append("  --c-glass-veil:rgba(176,206,232,.10);            /* 玻璃青 */")
    for k, (r, g, b) in NEUT.items():
        L.append("  --%s:#%02x%02x%02x; --%s-rgb:%d,%d,%d;" % (k, r, g, b, k, r, g, b))
    L.append("  /* 色温阶梯状态变量（六档，由 pushStage 写入）*/")
    L.append("  --st-warm:.88;   /* 主光 · 暖占比 */")
    L.append("  --st-cold:.12;   /* 轮廓 · 冷蓝占比 */")
    L.append("  --st-lift:.10;   /* 暗部抬升量 */")
    L.append("  --st-lift-c:var(--c-warm);")
    L.append("  --st-grain-px:96px;   /* 颗粒尺度：96 细 → 220 粗 */")
    L.append("  /* 兼容别名：旧变量名全部指向 token */")
    L.append("  --bg:var(--c-night);")
    L.append("  --bg2:var(--c-night);")
    L.append("  --panel:rgba(var(--c-night-rgb),.72);")
    L.append("  --panel2:rgba(var(--c-night-rgb),.86);")
    L.append("  --ink:var(--t-paper);")
    L.append("  --ink2:var(--t-ink);")
    L.append("  --dim:var(--t-dim);")
    L.append("  --dim2:var(--t-dim2);")
    L.append("  --gold:var(--c-gold);")
    L.append("  --gold2:var(--c-gold-d);")
    L.append("  --warm:var(--c-warm);")
    L.append("  --cold:var(--c-cold);")
    L.append("  --silent:var(--c-silent);")
    L.append("  --crack:var(--c-crack);")
    L.append("  --line:rgba(var(--c-gold-rgb),.18);")
    L.append("  --glass:var(--c-glass-veil);")
    return "\n".join(L) + "\n"

CSS_LAYERS = '''/* ══ ART-PASS v20261212 · 色温阶梯三件套（分镜集六档）═══════════════
   全部 static，只被 opacity 驱动（遵守 V-1）。
   #st-lift  暗部抬升：黑位抬到能看见墙面转折，不许压成纯黑
   #st-key   主光：钨丝暖光，自上偏左，随阶梯退暖
   #st-rim   冷蓝应急灯：只勾地脚线与两侧边棱，不做均匀补光、不做顶光平铺 */
#st-lift{
  position:absolute;inset:0;pointer-events:none;mix-blend-mode:screen;
  background:var(--st-lift-c,var(--c-warm));
  opacity:var(--st-lift,.10);
}
#st-key{
  position:absolute;inset:0;pointer-events:none;mix-blend-mode:soft-light;
  background:radial-gradient(82% 70% at 42% 16%,rgba(var(--c-warm-rgb),.62) 0%,rgba(var(--c-warm-rgb),.22) 46%,transparent 78%);
  opacity:var(--st-warm,.88);
  transform:translate3d(calc(var(--px,0px) * .72), calc(var(--py,0px) * .72), -110px) scale(1.122);
}
#st-rim{
  position:absolute;inset:0;pointer-events:none;mix-blend-mode:screen;
  background:
    linear-gradient(0deg,rgba(var(--c-cold-rgb),.34) 0%,rgba(var(--c-cold-rgb),.12) 3.4%,transparent 8%),
    linear-gradient(90deg,rgba(var(--c-cold-rgb),.18) 0%,transparent 10%),
    linear-gradient(270deg,rgba(var(--c-cold-rgb),.13) 0%,transparent 9%);
  opacity:var(--st-cold,.12);
  transform:translate3d(calc(var(--px,0px) * .72), calc(var(--py,0px) * .72), -110px) scale(1.122);
}
#st-lift,#st-key,#st-rim{transition:opacity var(--stage-dur,1200ms) ease}
'''

JS_TEMP = '''/* ── ART-PASS v20261212 · 色温阶梯（分镜集六档）────────────────────────
   2700K 暖黄 → 3400K 暖灰 → 4300K 青灰 → 5000K 冷灰 → 5600K 铅灰 → 熄灯。
   每档五项：主光色温 k、暖冷占比 warm/cold、暗部抬升 lift、颗粒 grain/gpx、浮尘 dust。
   熄灯档 warm=0，主光归零，不残留暖光。 */
var TEMP = {
  K0:{name:'2700K 暖黄',k:2700,warm:.88,cold:.12,lift:.10,grain:.10,gpx:96, dust:.12},
  K1:{name:'3400K 暖灰',k:3400,warm:.66,cold:.34,lift:.12,grain:.20,gpx:120,dust:.24},
  K2:{name:'4300K 青灰',k:4300,warm:.44,cold:.56,lift:.14,grain:.34,gpx:150,dust:.38},
  K3:{name:'5000K 冷灰',k:5000,warm:.24,cold:.76,lift:.16,grain:.44,gpx:180,dust:.30},
  K4:{name:'5600K 铅灰',k:5600,warm:.08,cold:.92,lift:.18,grain:.54,gpx:220,dust:0},
  OFF:{name:'熄灯',k:0,warm:0,cold:1,lift:.05,grain:.34,gpx:180,dust:0,liftCold:true}
};
var VFX_TEMP = 'K0';
function detectTemp(s){
  var T = 'K0';
  if(s === 'S3' || (stageEl && stageEl.classList.contains('dark'))) T = 'OFF';   /* 熄灯进行中 / 用「熄灯」提问 */
  else if(s === 'S5') T = 'K4';                               /* 落笔之后 */
  else if(s === 'S4' || s === 'S2') T = 'K3';                 /* 对质 / 玻璃加厚 */
  else { var n = (S && S.steps) || 0; T = (n >= 16) ? 'K2' : ((n >= 8 || s === 'S1') ? 'K1' : 'K0'); }
  return T;
}
'''

JS_ART = open(os.path.join(HERE, 'art_r3_block.js'), encoding='utf-8').read()
JS_BUILD = r'''function buildScene(){
  R.scene=new THREE.Scene();
  R.scene.background=new THREE.Color(0x07080a);
  R.scene.fog=new THREE.FogExp2(0x07080a,0.024);
  /* ART-PASS v20261212 · 光位（分镜集：低照度钨丝暖光打底 + 冷蓝应急灯只勾轮廓）
     · 补光：冷蓝环境光，低强度，只负责把暗部抬到能看见墙面转折，不铺面。
     · 主光：每间一盏钨丝射灯，从「上偏西」斜打，不再是顶光平铺。
     · 轮廓：一盏低角度冷蓝平行光（应急灯方向），只勾肩线、地脚线、器物边棱。 */
  var amb=new THREE.AmbientLight(0x8bb2d2,0.18); R.scene.add(amb); R.lights={amb:amb};
  var hemi=new THREE.HemisphereLight(0x8bb2d2,0x1f3a2e,0.12); R.scene.add(hemi); R.lights.hemi=hemi;
  var rim=new THREE.DirectionalLight(0x8bb2d2,0.26);
  rim.position.set(-0.55,0.22,1); R.scene.add(rim); R.lights.rim=rim;
  Object.keys(ROOMS).forEach(function(k){
    var info=ROOMS[k];
    var s=new THREE.SpotLight(0xe0b877,2.6,18,Math.PI/3.4,.72,1.0);
    s.position.set(info.x-1.5,3.15,info.z-1.1);
    s.target.position.set(info.x+0.25,0.8,info.z-0.5);
    R.scene.add(s); R.scene.add(s.target); R.lights[k]=s;
  });
  /* 画灯：轨道上那组钨丝射灯，只照画心 —— 玻璃透光，画心必须透出来（分镜：第三组轨道灯照着画） */
  var pic=new THREE.SpotLight(0xe0b877,1.5,6,Math.PI/7,.6,1.0);
  pic.position.set(0,2.84,-2.55); pic.target.position.set(0,1.72,-2.79);
  R.scene.add(pic); R.scene.add(pic.target); R.lights.pic=pic;
  buildHotspots();
}
'''

JS_LIGHT = r'''/* ---------- 阶段灯光联动（ART-PASS：按色温阶梯六档）---------- */
var _artWarm = new THREE.Color(0xe0b877), _artCold = new THREE.Color(0x8bb2d2);
function applyStageLight(){
  if(!R.ready||!R.lights) return;
  try{ artTierLite(); }catch(e){}                   /* ART-PASS：降级档位变化时卸掉 / 恢复法线与粗糙度贴图（随原有钩子触发） */
  var warm=0.88,cold=0.12,lift=0.10, dark=false;
  try{
    var cs=getComputedStyle(document.documentElement), f=function(k,d){ var v=parseFloat(cs.getPropertyValue(k)); return isNaN(v)?d:v; };
    warm=f('--st-warm',.88); cold=f('--st-cold',.12); lift=f('--st-lift',.10);
  }catch(e){}
  var dark=document.body.classList.contains('lightsout')||
           document.getElementById('stage').classList.contains('blackout')||
           document.getElementById('stage').classList.contains('dark');       /* ART-PASS：熄灯提问同样不留暖光 */
  var kc=_artWarm.clone().lerp(_artCold,cold);           /* 主光色温随阶梯偏冷 */
  Object.keys(ROOMS).forEach(function(k){
    var s=R.lights[k]; if(!s) return;
    s.intensity=dark?0:Math.max(0.15,warm*2.6);           /* 熄灯档主光归零，不残留暖光 */
    s.color.copy(kc);
  });
  if(R.lights.rim) R.lights.rim.intensity=dark?0.30:(0.20+cold*0.50);
  if(R.lights.pic){ R.lights.pic.intensity=dark?0:(0.6+warm*1.3); R.lights.pic.color.copy(kc); }   /* 画灯随色温，熄灯归零 */
  R.lights.amb.intensity=dark?0.06:(0.11+lift*1.0);       /* 暗部抬升量：只抬黑位，不铺面 */
  R.lights.hemi.intensity=dark?0.04:0.12;
  R.scene.fog.density=dark?0.05:0.024;
  if(ART.glass){
    var e=dark?0.62:(0.34+cold*0.26), i;
    for(i=0;i<ART.glass.edge.length;i++) ART.glass.edge[i].material.opacity=e;
    ART.glass.self.material.opacity=dark?0.18:(0.26+cold*0.14);
    if(ART.glass.ilya) ART.glass.ilya.traverse(function(o){ if(o.isMesh) o.material.opacity=dark?0.08:0.15; });
  }
}

'''

def run():
    s = open(SRC, encoding="utf-8").read()
    orig_len = len(s)

    # ── 0. 先整体做 CSS 字面量映射（:root 旧变量随后整块替换，不受影响）────
    i = s.index("<style>"); j = s.index("</style>", i)
    css = s[i:j]
    s = s[:i] + map_css_block(css, "<style>") + s[j:]

    # ── 1. 色板 token 化：:root ──────────────────────────────────────
    i = s.index("  --bg:var(--c-night);"); j = s.index("  --serif:", i)
    old_root = s[i:j]
    s = s[:i] + tokens_block() + s[j:]
    LOG.append({"file": "index.html", "where": "<style> › :root", "old": re.sub(r"\s+", " ", old_root.strip())[:420],
                "new": "十色 token + 纸色阶 + --st-* 状态变量 + 兼容别名", "spec": "index.html（分镜集）色卡十色"})

    # ── 2. 标记：新增三个光效层 ─────────────────────────────────────
    s = rep(s, '<div id="st-tint"></div>',
            '<div id="st-tint"></div>\n  <div id="st-lift" aria-hidden="true"></div>\n  <div id="st-key" aria-hidden="true"></div>', "#depth 标记", "色温阶梯：暗部抬升层 + 主光层")
    s = rep(s, '<div id="st-fx"   aria-hidden="true"></div>',
            '<div id="st-fx"   aria-hidden="true"></div>\n  <div id="st-rim"  aria-hidden="true"></div>', "#depth 标记", "光照逻辑：冷蓝应急灯轮廓层")

    # ── 3. CSS：六档色温层 / 玻璃 / 颗粒 / 暗部 / 光点 / 转场 ─────────
    s = rep(s, "#st-tint.silent{opacity:0}\n", "#st-tint.silent{opacity:0}\n" + CSS_LAYERS, "#st-lift / #st-key / #st-rim",
            "色温阶梯六档 + 光照逻辑（钨丝打底、冷蓝勾轮廓）+ 暗部保留线脚")
    s = rep(s, "  background-size:120px 120px;background-repeat:repeat;\n  opacity:var(--stage-grain,0);",
            "  background-size:var(--st-grain-px,120px) var(--st-grain-px,120px);background-repeat:repeat;\n  opacity:var(--stage-grain,0);", "#st-fx::after",
            "后期：分档颗粒（细 96px → 粗 220px）")
    s = rep(s, """    radial-gradient(120% 92% at 50% 42%,transparent 26%,rgba(var(--c-night-rgb),.62) 72%,rgba(var(--c-night-rgb),.93) 100%),
    linear-gradient(180deg,rgba(var(--c-night-rgb),.86) 0%,rgba(var(--c-night-rgb),.30) 22%,rgba(var(--c-night-rgb),.40) 52%,rgba(var(--c-night-rgb),.90) 88%);""",
            """    linear-gradient(90deg,rgba(var(--c-crack-rgb),.05) 0%,transparent 1.6%,transparent 98.4%,rgba(var(--c-cold-rgb),.05) 100%),
    radial-gradient(120% 92% at 50% 42%,transparent 30%,rgba(var(--c-night-rgb),.50) 74%,rgba(var(--c-night-rgb),.84) 100%),
    linear-gradient(180deg,rgba(var(--c-night-rgb),.86) 0%,rgba(var(--c-night-rgb),.30) 22%,rgba(var(--c-night-rgb),.40) 52%,rgba(var(--c-night-rgb),.90) 88%);""",
            "#st-vig", "后期：轻微暗角 + 克制的色差（左右边缘 5% 暖红/冷蓝错位）")
    s = rep(s, "html.lowfx #st-tint{mix-blend-mode:normal;opacity:.34}\n",
            "html.lowfx #st-tint{mix-blend-mode:normal;opacity:.34}\n"
            "/* ART-PASS：L3 简合成 —— 新增三层同样摘掉混合模式并压低不透明度；L5 静态化摘掉纵深 */\n"
            "html.lowfx #st-key{mix-blend-mode:normal;opacity:calc(var(--st-warm,.88) * .26)}\n"
            "html.lowfx #st-rim{mix-blend-mode:normal;opacity:calc(var(--st-cold,.12) * .6)}\n"
            "html.lowfx #st-lift{mix-blend-mode:normal;opacity:calc(var(--st-lift,.10) * .22)}\n"
            "html.fx-l5 #st-key,html.fx-l5 #st-rim{transform:none!important}\n",
            "html.lowfx / html.fx-l5", "禁改项保护：六级降级对新图层同样生效")
    s = rep(s, "  background:rgba(var(--c-night-rgb),.985);\n  border-color:transparent;border-radius:0;box-shadow:none;",
            "  background:rgba(var(--c-night-rgb),.945);   /* ART-PASS：熄灯也保留一线线脚，不压成纯黑 */\n  border-color:transparent;border-radius:0;box-shadow:none;",
            "#scene.nolight", "暗部保留可辨识的建筑线脚，不许压成纯黑")
    # 玻璃母题
    s = rep(s, """  background:
    linear-gradient(118deg,
      rgba(var(--c-glass-rgb),.055) 0%,
      rgba(var(--c-glass-rgb),0) 14%,
      rgba(var(--t-paper-rgb),.028) 33%,
      rgba(var(--c-glass-rgb),0) 47%,
      rgba(var(--c-glass-rgb),.05) 78%,
      rgba(var(--t-paper-rgb),.02) 100%);
}""",
            """  background:
    linear-gradient(118deg,
      rgba(var(--c-glass-rgb),.055) 0%,
      rgba(var(--c-glass-rgb),0) 14%,
      rgba(var(--t-paper-rgb),.028) 33%,
      rgba(var(--c-glass-rgb),0) 47%,
      rgba(var(--c-glass-rgb),.05) 78%,
      rgba(var(--t-paper-rgb),.02) 100%),
    radial-gradient(46% 13% at 40% 31%,rgba(var(--c-glass-rgb),.07),rgba(var(--c-glass-rgb),0) 72%),
    linear-gradient(173deg,transparent 61.6%,rgba(var(--c-glass-rgb),.055) 62%,transparent 62.6%),
    linear-gradient(64deg,transparent 22%,rgba(var(--c-glass-rgb),.03) 22.4%,transparent 23.4%);
    /* ART-PASS：多层反光 + 内侧痕迹分层（拇指印雾痕 / 下沿旧痕 / 斜向旧划痕） */
}""", "#pane", "玻璃母题：多层反光、内侧痕迹分层")
    s = rep(s, "  box-shadow:inset 0 0 190px rgba(var(--c-cold-rgb),.09), inset 0 0 60px rgba(var(--c-night-rgb),.35);",
            "  box-shadow:\n    inset 0 0 0 1px rgba(var(--c-glass-rgb),.34),\n    inset 0 1px 0 rgba(var(--c-glass-rgb),.46),\n    inset 0 -1px 0 rgba(var(--c-glass-rgb),.16),\n    inset 0 0 190px rgba(var(--c-cold-rgb),.10), inset 0 0 60px rgba(var(--c-night-rgb),.35);",
            "#pane::after", "玻璃母题：边缘高光")
    # 光点呼吸放慢
    s = rep(s, "  animation:hs-pulse 3.4s ease-in-out infinite;", "  animation:hs-pulse 5.8s ease-in-out infinite;", ".hs::before", "UI 不抢画面：可点光点呼吸节奏放慢")
    s = rep(s, "  0%,100%{transform:scale(.86);opacity:.42}\n  50%{transform:scale(1.12);opacity:.92}",
            "  0%,100%{transform:scale(.90);opacity:.50}\n  50%{transform:scale(1.08);opacity:.82}", "@keyframes hs-pulse", "UI 不抢画面：呼吸幅度收窄")
    # 转场光带
    s = rep(s, "  position:fixed;top:0;bottom:0;width:18%;background:var(--c-night);opacity:0;",
            "  position:fixed;top:0;bottom:0;width:22%;opacity:0;\n"
            "  /* ART-PASS：门框暗带改成「暗带 + 一道鎏金光带」——房间之间用门洞与光带切转 */\n"
            "  background:linear-gradient(90deg,rgba(var(--c-night-rgb),0) 0%,rgba(var(--c-night-rgb),.55) 34%,rgba(var(--c-night-rgb),.94) 78%,rgba(var(--c-gold-rgb),.22) 95%,rgba(var(--c-gold-rgb),0) 100%);",
            "#doorbar", "转场的光带实现")
    # 标题：衬线 + 暗金强调
    s = rep(s, "  background:linear-gradient(180deg,var(--t-paper) 0%,var(--c-warm) 62%,var(--c-gold-d) 100%);",
            "  background:linear-gradient(180deg,var(--t-paper) 0%,var(--c-warm) 52%,var(--c-gold-d) 100%);", ".tt-main",
            "排版与 UI：标题走衬线、强调色用暗金")
    s = rep(s, "*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}\n",
            "*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}\n"
            "/* ART-PASS：标题层级统一衬线（h1–h4 及卡名），界面文字保持无衬线小字，不抢画面 */\n"
            "h1,h2,h3,h4{font-family:var(--serif);font-weight:600;letter-spacing:.04em;color:var(--t-paper)}\n"
            "h1 b,h2 b,h3 b,h4 b,em.gold{color:var(--c-gold)}\n", "h1–h4", "排版与 UI：标题走衬线、强调色用暗金")
    # 视差：更慢更稳
    s = rep(s, "  transition:transform 140ms linear;\n}\n.st-img{", "  transition:transform 240ms linear;   /* ART-PASS：环视更慢更稳 */\n}\n.st-img{", "#depth", "镜头语言：缓慢推拉与横向滑轨")
    s = rep(s, "transition:transform 140ms linear;      /* 与 #depth 同参数，两者同步转动 */", "transition:transform 240ms linear;      /* ART-PASS：与 #depth 同参数，两者同步转动 */", ".hs-layer", "镜头语言：缓慢推拉与横向滑轨")

    # ── 4. JS：六档色温状态机 ───────────────────────────────────────
    s = section(s, "var STAGECSS = {", "var VFX_CUR = 'S0', VFX_PREV = 'S0';",
                JS_TEMP + "var STAGECSS = {\n"
                "  S0:{dim:0,   bloom:0,   dust:.12, grain:.10, hue:.08, pane:1.00},\n"
                "  S1:{dim:.06, bloom:.05, dust:.24, grain:.20, hue:.14, pane:1.06},\n"
                "  S2:{dim:.14, bloom:.22, dust:.30, grain:.44, hue:.26, pane:1.22},\n"
                "  S3:{dim:0,   bloom:0,   dust:0,   grain:.34, hue:0,   pane:null},\n"
                "  S4:{dim:.05, bloom:.06, dust:.30, grain:.44, hue:.20, pane:1.16},\n"
                "  S5:{dim:0,   bloom:.28, dust:0,   grain:.54, hue:.10, pane:1.30}\n"
                "};\n", "STAGECSS + TEMP", "色温阶梯六档（overview.md 四幕 + index.html 六档）")
    s = rep(s, "  var gBase = c.grain, pBase = (c.pane == null) ? VFX_MAX.pane : c.pane;",
            "  var T = detectTemp(s), tC = TEMP[T];\n"
            "  var gBase = Math.max(c.grain, tC.grain), pBase = (c.pane == null) ? VFX_MAX.pane : c.pane;",
            "pushStage()", "色温阶梯：颗粒强度按档取值")
    s = rep(s, "  if(!force && !changed && Math.abs(prog01 - VFX_LAST.prog) < 0.02\n            && Math.abs(sil01 - VFX_LAST.sil) < 0.02) return;",
            "  if(!force && !changed && T === VFX_TEMP && Math.abs(prog01 - VFX_LAST.prog) < 0.02\n            && Math.abs(sil01 - VFX_LAST.sil) < 0.02) return;\n  VFX_TEMP = T;",
            "pushStage()", "色温阶梯：档位变化也触发重绘")
    s = rep(s, "  r.setProperty('--stage-dust',  (c.dust  * (1 - 0.45 * sil01)).toFixed(3));",
            "  r.setProperty('--stage-dust',  (tC.dust * (1 - 0.45 * sil01)).toFixed(3));   /* 浮尘密度按档 */",
            "pushStage()", "色温阶梯：浮尘密度按档")
    s = rep(s, "  r.setProperty('--stage-pane',  VFX_MAX.pane.toFixed(3));",
            "  r.setProperty('--stage-pane',  VFX_MAX.pane.toFixed(3));\n"
            "  /* ART-PASS：色温阶梯六档 —— 主光色温、暖冷占比、暗部抬升、颗粒尺度一并写入 */\n"
            "  r.setProperty('--st-warm',     tC.warm.toFixed(3));\n"
            "  r.setProperty('--st-cold',     tC.cold.toFixed(3));\n"
            "  r.setProperty('--st-lift',     tC.lift.toFixed(3));\n"
            "  r.setProperty('--st-lift-c',   tC.liftCold ? 'var(--c-cold)' : 'var(--c-warm)');\n"
            "  r.setProperty('--st-grain-px', tC.gpx + 'px');\n"
            "  document.documentElement.setAttribute('data-temp', tC.name);",
            "pushStage()", "色温阶梯：五项同时改")
    s = rep(s, "  stageEl.classList.toggle('dark', light === 'silent');\n}",
            "  stageEl.classList.toggle('dark', light === 'silent');\n  try{ pushStageSched(false, false); }catch(e){}   /* ART-PASS：换光后重算色温档（熄灯不留暖光） */\n}",
            "applyLight()", "色温阶梯：熄灯提问也进入熄灯档")
    s = rep(s, "  reduced: function(){ return MOTION_REDUCED; }\n};",
            "  reduced: function(){ return MOTION_REDUCED; },\n  temp: function(){ return VFX_TEMP; },          /* ART-PASS：当前色温档 K0–K4 / OFF */\n  kelvin: function(){ return TEMP[VFX_TEMP]; }\n};",
            "window.__FX", "验收接口：读当前色温档")

    # ── 5. JS：三维灯光 / 材质 / 玻璃 ───────────────────────────────
    s = section(s, "function buildScene(){", "function buildHotspots(){", JS_BUILD, "r3engine › buildScene()", "光照逻辑：斜打主光 + 冷蓝轮廓光，不顶光平铺")
    s = section(s, "/* ---------- 阶段灯光联动 ---------- */", "/* ---------- 行走 / 碰撞 ---------- */", JS_LIGHT, "r3engine › applyStageLight()", "色温阶梯：三维灯光按六档同步")
    s = rep(s, "      R.model.traverse(function(o){\n        if(o.isMesh && o.material){",
            "      artTextures();                                   /* ART-PASS：载入内嵌 CC0 扫描材质 */\n      R.model.traverse(function(o){\n        if(o.isMesh && o.material){",
            "r3engine › loadModel()", "材质：载入 7 组 CC0 扫描贴图（零外部请求）")
    s = rep(s, "          o.material.envMapIntensity = 0.5;\n",
            "          o.material.envMapIntensity = 0.5;\n          try{ artMaterials(o); }catch(err){}      /* ART-PASS：真实扫描材质 + 真实尺度贴图坐标 */\n",
            "r3engine › loadModel()", "材质：反照率 / 法线 / 粗糙度三张贴图，盒式坐标按米铺")
    s = rep(s, "      cb(true);\n    }, function(err){ console.warn('GLB parse failed',err); cb(false); });",
            "      try{ artGlass(R); }catch(err){}\n      cb(true);\n    }, function(err){ console.warn('GLB parse failed',err); cb(false); });",
            "r3engine › loadModel()", "玻璃母题：边棱高光 / 内侧痕迹 / 人物倒影")
    s = rep(s, "new THREE.MeshBasicMaterial({color:0x9fd8ff,transparent:true,opacity:.92,depthTest:false})",
            "new THREE.MeshBasicMaterial({color:0xb0cee8,transparent:true,opacity:.80,depthTest:false})", "r3engine › buildHotspots()", "色板 token 化：玻璃青")
    s = rep(s, "    m.material.color.setHex(seen?0x8a7140:0x9fd8ff);\n    m.material.opacity=seen?.55:.92;",
            "    m.material.color.setHex(seen?0x8a7140:0xb0cee8);\n    m.material.opacity=seen?.55:.80;", "r3engine › syncSeen()", "色板 token 化：玻璃青 / 暗金暗部")
    s = rep(s, "    m.userData.t+=dt*2.4;\n    m.scale.setScalar(1+Math.sin(m.userData.t)*0.16);",
            "    m.userData.t+=dt*1.05;                           /* ART-PASS：呼吸放慢、幅度收窄 */\n    m.scale.setScalar(1+Math.sin(m.userData.t)*0.08);",
            "r3engine › loop()", "UI 不抢画面：可点光点呼吸节奏放慢")
    s = rep(s, "  updateCamera(dt);\n  R.hotspots.forEach(function(m){",
            "  updateCamera(dt);\n  if(R.frame%20===0) artPollStage();             /* ART-PASS：色温阶梯 → 三维灯光 */\n  try{ artUpdateGlass(R); }catch(e){}          /* ART-PASS：玻璃里的人物倒影 */\n  R.hotspots.forEach(function(m){",
            "r3engine › loop()", "玻璃母题：倒影随视点 / 色温阶梯同步")
    s = rep(s, "window.R3={\n", JS_ART + "window.R3={\n", "r3engine › 新增 ART 段", "材质包浆 / 玻璃母题 / 分档灯光")

    # ── 6. JS 其余颜色字面量 ────────────────────────────────────────
    s = rep(s, 'stroke="rgba(210,110,86,.9)"', 'stroke="#b4523f"', "app › 信任裂纹 SVG", "色板 token 化：裂纹红")
    s = rep(s, 'stroke="rgba(210,110,86,.6)"', 'stroke="#b4523f" stroke-opacity=".6"', "app › 信任裂纹 SVG", "色板 token 化：裂纹红")
    s = rep(s, "background:rgba(10,12,15,.95);border:1px solid rgba(201,162,94,.5);color:#e7e2d7;",
            "background:rgba(var(--c-night-rgb),.95);border:1px solid rgba(var(--c-gold-rgb),.5);color:var(--t-paper);",
            "r3hook › cssText", "色板 token 化")

    s = rep(s, "  debugInfo:function(){return {monaMesh:R.debug.monaMesh||null,monaTextured:!!R.debug.monaTextured,monaErr:R.debug.monaErr||null,on:R.on,ready:R.ready};},",
            "  debugInfo:function(){return {monaMesh:R.debug.monaMesh||null,monaTextured:!!R.debug.monaTextured,monaErr:R.debug.monaErr||null,on:R.on,ready:R.ready};},\n"
            "  /* ART-PASS：只读验收探针 —— 玻璃层与分档灯光的当前状态 */\n"
            "  art:function(){return {glass:!!ART.glass,edges:ART.glass?ART.glass.edge.length:0,ilya:!!(ART.glass&&ART.glass.ilya),selfVisible:!!(ART.glass&&ART.glass.self.visible),texLoaded:ART.n,texTotal:(ART.raw?Object.keys(ART.raw).length*4:0),mats:ART.mats,lite:ART.lite};},\n"
            "  lights:function(){var o={};Object.keys(R.lights||{}).forEach(function(k){var l=R.lights[k];o[k]=[+l.intensity.toFixed(3),l.color.getHexString()];});return o;},",
            "r3engine › window.R3", "验收探针（只读）")

    # ── 6b. 内嵌 CC0 扫描材质（零外部请求）+ 在素材来源清单里追加声明
    tex = open(os.path.join(HERE, "art_tex.json"), encoding="utf-8").read().strip()
    assert "<" not in tex
    s = rep(s, "</body>\n</html>", '<script type="application/json" id="art-tex">' + tex + '</script>\n</body>\n</html>', "index.html › <script id=\"art-tex\">", "材质：7 组 CC0 扫描贴图内嵌（ambientCG，CC0 1.0）")
    s = rep(s, "          <li>四名角色立绘 · AI 生成影像 · 虚构人物，不指涉真实个人</li>\n",
            "          <li>四名角色立绘 · AI 生成影像 · 虚构人物，不指涉真实个人</li>\n"
            "          <li>三维展厅材质 · 7 组扫描材质（ambientCG，CC0 1.0 公有领域贡献，无需署名）：WoodFloor064 / PaintedPlaster017 / Wood051 / Metal007 / Metal042B / Paper003 / Fabric019 · 已内嵌，页面不向外部请求</li>\n",
            "素材来源与授权清单", "材质授权声明：新增 7 组 CC0 材质（原声明逐字保留）")

    # ── 7. 版本戳（让用户一眼判定新旧）────────────────────────────
    s = rep(s, '<span class="ver">v20261210</span>', '<span class="ver">v20261212b</span>', ".brand .ver", "版本戳")
    s = rep(s, "v20261210 · 史实订正 · 六级降级", "v20261212b · 夜巡分镜美术对位 · 扫描材质 · 史实订正 · 六级降级", ".tt-ver", "版本戳")

    open(SRC, "w", encoding="utf-8").write(s)
    json.dump(LOG, open(os.path.join(HERE, "changes_log.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("art-pass done: %d 条改动记录，%d → %d 字节" % (len(LOG), orig_len, len(s)))

if __name__ == "__main__":
    run()
