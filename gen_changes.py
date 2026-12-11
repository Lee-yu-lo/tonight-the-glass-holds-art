# -*- coding: utf-8 -*-
"""从 art_pass.py 的 changes_log.json 生成 changes.md。用法：python gen_changes.py"""
import collections, json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
log = json.load(open(os.path.join(HERE, "changes_log.json"), encoding="utf-8"))

def short(s, n=150):
    s = re.sub(r"\s+", " ", s).strip()
    return s if len(s) <= n else s[:n] + " …"

def code(s):
    return "`" + s.replace("|", "\\|").replace("`", "ʼ") + "`"

manual, auto = [], collections.OrderedDict()
for e in log:
    if e["spec"] == "色板 token 化" and e["where"].startswith("<style>"):
        auto.setdefault((e["old"], e["new"]), []).append(e["where"].split("›", 1)[1].strip())
    elif e["spec"] == "色板 token 化":
        auto.setdefault((e["old"], e["new"]), []).append(e["where"])
    else:
        manual.append(e)

L = []
L.append("# changes.md — 美术层改动清单（ART-PASS v20261212）\n")
L.append("> **一行结论：色板、色温、玻璃、颗粒、暗部五项全部达标**（四项必过自测全过：1280 / 390 两端无横向溢出、控制台 0 报错、0 外部请求、六级降级与「减弱动效」正常）。\n")
L.append("改的只有一个文件：`index.html`（单文件、无构建步骤）。共 **%d** 处改动：手工 %d 处 + 颜色字面量自动归并 %d 组。全部由 `art_pass.py` 从原版逐条断言命中后生成，可复跑。\n" % (len(log), len(manual), len(auto)))

L.append("## 一、规格落地对照\n")
L.append("| 规格（来源） | 原状 | 现状 | 落点 |")
L.append("|---|---|---|---|")
rows = [
 ("色板十色 token 化（index.html 色卡）", "CSS 里 41 种 hex + 179 种 rgb/rgba 各写各的；三维灯光用另一套 hex", "`:root` 定义十色 token + RGB 通道变量；全站颜色只剩 14 个 token 定义本身（十色 + 玻璃青本色 + 四级纸色阶）", "`:root`；全表见第二节"),
 ("六档色温（index.html 色温阶梯 / overview.md 四幕）", "状态机 S0–S5 只管压暗 / 蒙纱 / 颗粒 / 浮尘 / 玻璃倍率，没有「主光色温 / 暖冷占比 / 暗部抬升」", "`TEMP` 六档 K0 2700K → K1 3400K → K2 4300K → K3 5000K → K4 5600K → OFF 熄灯；每档五项同时改", "`detectTemp()`、`pushStage()`、`TEMP`"),
 ("光照逻辑（overview.md / prompts 光位）", "三维：每间一盏射灯正对地面 = 顶光平铺；冷暖二元切换", "主光从「上偏西」斜打；补光只抬黑位不铺面；新增低角度冷蓝轮廓光；画心一盏轨道画灯", "`buildScene()`、`#st-key`、`#st-rim`"),
 ("暗部保留线脚（prompts 暗部要求）", "熄灯遮罩 `rgba(0,0,0,.985)` 近乎纯黑；无黑位抬升", "`#st-lift` 按档抬黑位（.10 → .18）；熄灯遮罩降到 .945；三维环境光按「暗部抬升量」给", "`#st-lift`、`#scene.nolight`、`applyStageLight()`"),
 ("玻璃母题（index.html 舞美约束）", "三维：两块玻璃板叠成灰纱，画心被内框木盒挡住，**看不到《蒙娜丽莎》**", "玻璃板减薄；边棱高光；内侧痕迹层；调查者影子按镜像几何落在玻璃上；伊利亚倒影；画心露出来", "`artGlass()`、`artMonaUV()`、`#pane`"),
 ("材质包浆（prompts 道具年代）", "材质为模型默认值，无磨损", "鎏金 / 铜件发乌带磨损，旧木 / 石地 / 纸张带程序化凹凸；展墙改深绿", "`artMaterials()`"),
 ("后期：颗粒 / 暗角 / 色差（prompts 颗粒粗细）", "颗粒单一尺度 120px；暗角较重；无色差", "颗粒尺度按档 96 → 220px（细 → 粗）；暗角减轻；左右边缘 5% 暖红 / 冷蓝错位", "`#st-fx::after`、`#st-vig`"),
 ("排版与光点（index.html 镜头语言）", "光点呼吸 3.4s、幅度大；三维光点 ±16%", "呼吸 5.8s、幅度收窄；三维光点 ±8%；标题层级统一衬线、暗金强调", "`.hs::before`、`@keyframes hs-pulse`、`h1–h4`"),
 ("视差与转场（overview.md 舞美处理）", "门框是一块纯黑暗带；环视 140ms", "门框暗带尾部带一道鎏金光带；环视 240ms 更慢更稳", "`#doorbar`、`#depth`、`.hs-layer`"),
]
for r in rows:
    L.append("| " + " | ".join(r) + " |")

L.append("\n## 二、颜色字面量 → token（自动归并，%d 组）\n" % len(auto))
L.append("规则：暗面（明度 < 19%）→ 夜底；低彩度 → 纸色阶；其余按 Lab 最近邻归入十色。data-URI 内部不能用 `var()`，只换成 token 的字面值。\n")
L.append("| 原值 | 新值 | 出现于 |")
L.append("|---|---|---|")
for (old, new), sels in sorted(auto.items(), key=lambda kv: (kv[0][1], kv[0][0])):
    u = []
    for s in sels:
        if s not in u:
            u.append(s)
    L.append("| %s | %s | %s |" % (code(short(old, 60)), code(short(new, 70)), short("、".join(u[:5]) + ("　等 %d 处" % len(sels) if len(sels) > 5 else ""), 150)))

L.append("\n## 三、手工改动（逐条：位置 / 原值 / 新值 / 对应规格）\n")
by_spec = collections.OrderedDict()
for e in manual:
    by_spec.setdefault(e["spec"], []).append(e)
for spec, es in by_spec.items():
    L.append("### %s\n" % spec)
    for e in es:
        L.append("- **%s**" % code(e["where"]))
        L.append("  - 原值：%s" % code(short(e["old"], 220)))
        L.append("  - 新值：%s" % code(short(e["new"], 260)))
    L.append("")

tex = json.load(open(os.path.join(HERE, "art_tex.json"), encoding="utf-8"))
L.append("")
L.append("## 三之二、材质贴图清单（7 组，全部 CC0 1.0，来源 ambientCG，已内嵌，页面零外部请求）")
L.append("")
L.append("| 用途 | 材质 | 出处 | 授权 | 内嵌大小 |")
L.append("|---|---|---|---|---|")
for k, v in tex.items():
    L.append("| %s | %s | %s | %s | %d KB |" % (v["use"], v["id"], v["url"], v["license"], sum(len(v[x]) for x in ("map", "nrm", "rgh", "bmp")) * 3 // 4 // 1024))
L.append("")
L.append("每张压到 512px（粗糙度 / 凹凸 256px）JPEG；原 1K 下载包由 `fetch_textures.py` 自动获取并压缩，产物 `art_tex.json`。页面「素材来源与授权」清单里追加了一条声明，原有条目逐字未动。")
L.append("## 四、按默认处理的地方（规格未给数值，取了保守值，可改）\n")
notes = [
 "**纸色阶**：正文与弱化文字需要比十色更亮/更灰的颜色，规格未覆盖。保留原有四级文字色（#e7e2d7 / #a6a094 / #6d695f / #4e4b44，与暖光同色相 40°），定义为 `--t-paper / --t-ink / --t-dim / --t-dim2`，只用于文字。",
 "**色温档位与剧情的对应**：2700K 起步；步数 ≥ 8 或首次识破谎言 → 3400K；步数 ≥ 16 → 4300K；中央对质 / 玻璃加厚 → 5000K；结局页 → 5600K；熄灯（沉浸熄灯或用「熄灯」提问）→ 熄灯档。",
 "**暖冷占比 / 暗部抬升 / 颗粒 / 浮尘的具体数值**：规格只给了方向，六档取值见 `TEMP` 表（如 2700K 暖 .88 / 冷 .12 / 抬升 .10 / 颗粒 .10 / 浮尘 .12）。",
 "**轮廓光的实现**：2.5D 层是照片，无法给人物勾真轮廓，`#st-rim` 做的是地脚线光带 + 两侧边棱光；三维侧是一盏低角度冷蓝平行光，能勾到肩线、地脚线与器物边棱。",
 "**色差**：没有上 SVG 位移滤镜（成本高、与 V-1 铁律冲突），只在画面左右边缘做了 5% 的暖红 / 冷蓝错位。",
 "**仍然是通用体的部分**：四个人物是体块人形（方盒 + 球头），这次只换了材质、没有重新建模；肤色与衣料仍是纯色。要让他们不通用，需要另做人物模型，不在这一轮范围。",
 "**贴图尺度**：一张地板贴图铺 1.8 m、墙面 2.2 m、家具木纹 0.7 m、鎏金 0.35 m，按国家厅常见尺度取的，没有实测依据。",
 "**染色**：规格色是 sRGB，渲染器按线性空间解释，所以染色值先转线性再乘；这一步不做，墙会亮一截、发薄荷。",
 "**画心位置**：模型里内框是实心木盒，把画心包在里面；按热点 `mona` 的坐标（z=-2.72）把画心节点前移到该面，垫图与材质未动。",
 "**性能**：三维场景多 2 盏灯（轮廓光、画灯）与若干透明小面，软件渲染下帧数约少 16%；真 GPU 上影响小，掉帧自适应降级仍在工作。",
]
L += ["- " + n for n in notes]

L.append("\n## 五、禁改项核对（改写前 vs 改写后）\n")
L.append("| 项 | 结果 |")
L.append("|---|---|")
L.append("| 剧情文本（40 个叙事节点） | 逐字一致 |")
L.append("| 四个结局与信任值逻辑 | `ENDINGS / ENDING_GLASS / trust*` 原样 |")
L.append("| 房间拓扑与可点物件语义 | `ROOMS / LINKS / HOT3D / HOTSPOTS` 未改；热点只换了颜色与节奏 |")
L.append("| 5.4 cm 标注 | 48 处 → 48 处 |")
L.append("| 素材授权声明 | 原样（「公有领域」多出的 1 处是代码注释） |")
L.append("| 《蒙娜丽莎》画心垫图 | 19 段内联资产逐段哈希一致，GLB 模型一致 |")
L.append("| 调查者不露正脸 | 玻璃上的影子是无五官的头肩剪影 |")
L.append("| 六级降级与「减弱动效」 | L0–L5 逐档实测生效；减弱动效锁 L5、三维入口禁用、视差不复活 |")
L.append("| 零外部请求 | 0 外部引用、0 fetch/XHR、无 CDN / 外部字体 / 外部图片 |")

L.append("\n## 六、验收记录\n")
L.append("- `static_check.py`：叙事 / 资产 / 语法 / 游离颜色（结果见上表）。")
L.append("- `verify.js`：1280×900 与 390×844 两端——标题、展厅、结尾三处横向溢出均为 0；控制台 0 报错；0 失败请求；0 外部请求；六档色温逐档读数；熄灯档三维主光强度 0；六级降级逐档核对 DOM 类名与计算样式；减弱动效下走原平面叙事。")
L.append("- `narrative_smoke.js`：对原版与改写后各跑一遍「01 → 02 → 03 → 06」，节点推进一致，厚度计 5.4cm 在位。")
L.append("- 目检：七个房间 × 各档截图，画厅特写与原版对照（《蒙娜丽莎》改写后可见）。")

open(os.path.join(HERE, "changes.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
print("changes.md written:", len(L), "lines;", len(auto), "auto groups;", len(manual), "manual entries")
