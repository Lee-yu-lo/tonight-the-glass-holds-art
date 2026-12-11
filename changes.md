# changes.md — 美术层改动清单（ART-PASS v20261212）

> **一行结论：色板、色温、玻璃、颗粒、暗部五项全部达标**（四项必过自测全过：1280 / 390 两端无横向溢出、控制台 0 报错、0 外部请求、六级降级与「减弱动效」正常）。

改的只有一个文件：`index.html`（单文件、无构建步骤）。共 **350** 处改动：手工 41 处 + 颜色字面量自动归并 221 组。全部由 `art_pass.py` 从原版逐条断言命中后生成，可复跑。

## 一、规格落地对照

| 规格（来源） | 原状 | 现状 | 落点 |
|---|---|---|---|
| 色板十色 token 化（index.html 色卡） | CSS 里 41 种 hex + 179 种 rgb/rgba 各写各的；三维灯光用另一套 hex | `:root` 定义十色 token + RGB 通道变量；全站颜色只剩 14 个 token 定义本身（十色 + 玻璃青本色 + 四级纸色阶） | `:root`；全表见第二节 |
| 六档色温（index.html 色温阶梯 / overview.md 四幕） | 状态机 S0–S5 只管压暗 / 蒙纱 / 颗粒 / 浮尘 / 玻璃倍率，没有「主光色温 / 暖冷占比 / 暗部抬升」 | `TEMP` 六档 K0 2700K → K1 3400K → K2 4300K → K3 5000K → K4 5600K → OFF 熄灯；每档五项同时改 | `detectTemp()`、`pushStage()`、`TEMP` |
| 光照逻辑（overview.md / prompts 光位） | 三维：每间一盏射灯正对地面 = 顶光平铺；冷暖二元切换 | 主光从「上偏西」斜打；补光只抬黑位不铺面；新增低角度冷蓝轮廓光；画心一盏轨道画灯 | `buildScene()`、`#st-key`、`#st-rim` |
| 暗部保留线脚（prompts 暗部要求） | 熄灯遮罩 `rgba(0,0,0,.985)` 近乎纯黑；无黑位抬升 | `#st-lift` 按档抬黑位（.10 → .18）；熄灯遮罩降到 .945；三维环境光按「暗部抬升量」给 | `#st-lift`、`#scene.nolight`、`applyStageLight()` |
| 玻璃母题（index.html 舞美约束） | 三维：两块玻璃板叠成灰纱，画心被内框木盒挡住，**看不到《蒙娜丽莎》** | 玻璃板减薄；边棱高光；内侧痕迹层；调查者影子按镜像几何落在玻璃上；伊利亚倒影；画心露出来 | `artGlass()`、`artMonaUV()`、`#pane` |
| 材质包浆（prompts 道具年代） | 材质为模型默认值，无磨损 | 鎏金 / 铜件发乌带磨损，旧木 / 石地 / 纸张带程序化凹凸；展墙改深绿 | `artMaterials()` |
| 后期：颗粒 / 暗角 / 色差（prompts 颗粒粗细） | 颗粒单一尺度 120px；暗角较重；无色差 | 颗粒尺度按档 96 → 220px（细 → 粗）；暗角减轻；左右边缘 5% 暖红 / 冷蓝错位 | `#st-fx::after`、`#st-vig` |
| 排版与光点（index.html 镜头语言） | 光点呼吸 3.4s、幅度大；三维光点 ±16% | 呼吸 5.8s、幅度收窄；三维光点 ±8%；标题层级统一衬线、暗金强调 | `.hs::before`、`@keyframes hs-pulse`、`h1–h4` |
| 视差与转场（overview.md 舞美处理） | 门框是一块纯黑暗带；环视 140ms | 门框暗带尾部带一道鎏金光带；环视 240ms 更慢更稳 | `#doorbar`、`#depth`、`.hs-layer` |

## 二、颜色字面量 → token（自动归并，221 组）

规则：暗面（明度 < 19%）→ 夜底；低彩度 → 纸色阶；其余按 Lab 最近邻归入十色。data-URI 内部不能用 `var()`，只换成 token 的字面值。

| 原值 | 新值 | 出现于 |
|---|---|---|
| `rgba(210,110,86,.6)` | `#b4523f` | .blk.miss.cracked::after、/* 信任为负：同一条 path、同一个色 —— 全场唯一允许的红色 */ .vfx-sh.neg::after |
| `rgba(210,110,86,.9)` | `#b4523f` | .blk.miss.cracked::after、/* 信任为负：同一条 path、同一个色 —— 全场唯一允许的红色 */ .vfx-sh.neg::after |
| `background:rgba(10,12,15,.95);border:1px solid rgba(201,162, …` | `background:rgba(var(--c-night-rgb),.95);border:1px solid rgba(var(--c- …` | r3hook › cssText |
| `rgba(139,178,210,.08)` | `rgba(var(--c-cold-rgb),.08)` | .act.m-cold:hover |
| `rgba(120,170,215,.09)` | `rgba(var(--c-cold-rgb),.09)` | #pane::after |
| `rgba(139,178,210,.09)` | `rgba(var(--c-cold-rgb),.09)` | .act.m-cold:hover |
| `rgba(139,178,210,.10)` | `rgba(var(--c-cold-rgb),.10)` | .act.m-cold .tag |
| `rgba(126,176,214,.20)` | `rgba(var(--c-cold-rgb),.20)` | .vfx-cctv .live |
| `rgba(139,178,210,.24)` | `rgba(var(--c-cold-rgb),.24)` | .act.m-cold .tag |
| `rgba(139,178,210,.26)` | `rgba(var(--c-cold-rgb),.26)` | .d-ask i:nth-child(2) |
| `rgba(150,190,225,.34)` | `rgba(var(--c-cold-rgb),.34)` | .gm-panes span.on |
| `rgba(139,178,210,.4)` | `rgba(var(--c-cold-rgb),.4)` | .d-look .ring |
| `rgba(126,176,214,.40)` | `rgba(var(--c-cold-rgb),.40)` | #st-tint.cold |
| `rgba(139,178,210,.45)` | `rgba(var(--c-cold-rgb),.45)` | #plan .cam、/* 冷 */ .act.m-cold |
| `rgba(139,178,210,.6)` | `rgba(var(--c-cold-rgb),.6)` | .d-ask i:nth-child(2)、#r3-lights button[data-l="cold"]、.sn-light[data-k="cold"] |
| `rgba(180,82,63,.10)` | `rgba(var(--c-crack-rgb),.10)` | .act.m-verdict .tag |
| `rgba(180,82,63,.24)` | `rgba(var(--c-crack-rgb),.24)` | .act.m-verdict .tag |
| `rgba(180,82,63,.3)` | `rgba(var(--c-crack-rgb),.3)` | .tl.neg .col i |
| `rgba(180,82,63,.45)` | `rgba(var(--c-crack-rgb),.45)` | /* 落笔 */ .act.m-verdict |
| `rgba(180,82,63,.5)` | `rgba(var(--c-crack-rgb),.5)` | .tl.neg .col |
| `rgba(180,82,63,.6)` | `rgba(var(--c-crack-rgb),.6)` | .tt-frame .alarm |
| `rgba(186,214,240,.045)` | `rgba(var(--c-glass-rgb),.045)` | .tt-frame .gp |
| `rgba(186,214,240,.05)` | `rgba(var(--c-glass-rgb),.05)` | /* ============ 玻璃层（随厚度加深） ============ */ #pane、.endglass .lyr |
| `rgba(186,214,240,.055)` | `rgba(var(--c-glass-rgb),.055)` | /* ============ 玻璃层（随厚度加深） ============ */ #pane |
| `rgba(186,214,240,.075)` | `rgba(var(--c-glass-rgb),.075)` | .tt-frame .gp |
| `rgba(186,214,240,.08)` | `rgba(var(--c-glass-rgb),.08)` | .endglass .lyr |
| `rgba(186,214,240,.13)` | `rgba(var(--c-glass-rgb),.13)` | .gm-panes span |
| `rgba(186,214,240,.2)` | `rgba(var(--c-glass-rgb),.2)` | .endglass .lyr |
| `rgba(186,214,240,.22)` | `rgba(var(--c-glass-rgb),.22)` | .tt-frame .gp |
| `rgba(170,210,245,.28)` | `rgba(var(--c-glass-rgb),.28)` | .gm-panes span.on |
| `rgba(186,214,240,.28)` | `rgba(var(--c-glass-rgb),.28)` | /* demo 2 · 看 */ .d-look .sq |
| `rgba(200,226,248,.5)` | `rgba(var(--c-glass-rgb),.5)` | .gm-panes span.on |
| `rgba(196,224,248,.62)` | `rgba(var(--c-glass-rgb),.62)` | .gm-panes span.on |
| `rgba(186,214,240,0)` | `rgba(var(--c-glass-rgb),0)` | /* ============ 玻璃层（随厚度加深） ============ */ #pane、.tt-frame .gp、.endglass .lyr |
| `rgba(160,110,44,.16)` | `rgba(var(--c-gold-d-rgb),.16)` | #st-tint.warm |
| `rgba(150,132,96,.5)` | `rgba(var(--c-gold-d-rgb),.5)` | /* 看过的物件：光晕转为暗金，不再脉冲 —— 玩家能看出「这间房还剩什么没查」 */ .hs.seen::before |
| `rgba(150,132,96,.62)` | `rgba(var(--c-gold-d-rgb),.62)` | .hs.seen::after |
| `rgba(201,162,94,.05)` | `rgba(var(--c-gold-rgb),.05)` | .tt-frame .fr |
| `rgba(201,162,94,.055)` | `rgba(var(--c-gold-rgb),.055)` | .blk.note |
| `rgba(201,162,94,.07)` | `rgba(var(--c-gold-rgb),.07)` | #plan .mona |
| `rgba(201,162,94,.09)` | `rgba(var(--c-gold-rgb),.09)` | .act.m-move:hover |
| `rgba(201,162,94,.1)` | `rgba(var(--c-gold-rgb),.1)` | .tt-frame .fr、.act.m-move:hover |
| `rgba(201,162,94,.10)` | `rgba(var(--c-gold-rgb),.10)` | .tt-frame .fr::before、#plan .room.here rect.rb、#scene.nolight .blk.note、.act.m-move .tag、/* 虚拟摇杆（移动端） */ #r3-stick |
| `rgba(201,162,94,.11)` | `rgba(var(--c-gold-rgb),.11)` | .d-walk .b |
| `rgba(201,162,94,.12)` | `rgba(var(--c-gold-rgb),.12)` | #plan .mona-fill |
| `rgba(201,162,94,.14)` | `rgba(var(--c-gold-rgb),.14)` | .tt-main |
| `rgba(201,162,94,.15)` | `rgba(var(--c-gold-rgb),.15)` | #plan .path |
| `rgba(201,162,94,.16)` | `rgba(var(--c-gold-rgb),.16)` | .tl .col、#plan .room.tap:hover rect.rb、/* 光点脉冲：动画 SVG 的 r 属性 = 每帧重绘。改成 transform:scale() 后落到 A 档（合成器）。 圆心的 cx |
| `rgba(201,162,94,.18)` | `rgba(var(--c-gold-rgb),.18)` | <style> :root |
| `rgba(201,162,94,.2)` | `rgba(var(--c-gold-rgb),.2)` | .btn-main、#plan .shell、#plan .room.vis rect.rb、.sn-light.on |
| `rgba(201,162,94,.20)` | `rgba(var(--c-gold-rgb),.20)` | .tt-frame .fr::before |
| `rgba(201,162,94,.22)` | `rgba(var(--c-gold-rgb),.22)` | .tt-resume、.bf-block h3、/* 顶部：房间名 + 操作提示 */ #r3-bar |
| `rgba(201,162,94,.24)` | `rgba(var(--c-gold-rgb),.24)` | /* ── VFX-05 揭示卡的实体质感（§3.5）── */ .rc-card |
| `rgba(201,162,94,.26)` | `rgba(var(--c-gold-rgb),.26)` | .act.m-move .tag |
| `rgba(201,162,94,.28)` | `rgba(var(--c-gold-rgb),.28)` | .tl .col i、.endglass .num、.rc-card、#r3-nub |
| `rgba(201,162,94,.3)` | `rgba(var(--c-gold-rgb),.3)` | .btn-main:hover、.rl-card、/* demo 1 · 走 */ .d-walk .rm、/* 虚拟摇杆（移动端） */ #r3-stick、/* 空间锚点提示：走近门/物时浮现的一行小字 */ #r3-cue 等 6 处 |
| `rgba(201,162,94,.34)` | `rgba(var(--c-gold-rgb),.34)` | /* 房间代号 */ #st-code |
| `rgba(201,162,94,.35)` | `rgba(var(--c-gold-rgb),.35)` | .d-walk .trk |
| `rgba(201,162,94,.4)` | `rgba(var(--c-gold-rgb),.4)` | #r3-lights button、.sn-light |
| `rgba(201,162,94,.42)` | `rgba(var(--c-gold-rgb),.42)` | .tt-frame .fr、#plan .room.tap rect.rb |
| `rgba(214,163,86,.42)` | `rgba(var(--c-gold-rgb),.42)` | #st-tint.warm |
| `rgba(201,162,94,.5)` | `rgba(var(--c-gold-rgb),.5)` | #plan .mona、/* 模式切换按钮（挂在 HUD 里） */ .hb.r3-btn |
| `rgba(201,162,94,.52)` | `rgba(var(--c-gold-rgb),.52)` | .rc-foot、/* 人物头像小签：常驻在场感 */ .rc-chip |
| `rgba(201,162,94,.55)` | `rgba(var(--c-gold-rgb),.55)` | #plan .path.lit、.rc-dot、/* 走 */ .act.m-move、#r3-nub |
| `rgba(201,162,94,.62)` | `rgba(var(--c-gold-rgb),.62)` | .bf-ul li::before |
| `rgba(201,162,94,.7)` | `rgba(var(--c-gold-rgb),.7)` | .d-walk .dot |
| `rgba(201,162,94,.72)` | `rgba(var(--c-gold-rgb),.72)` | .hs-k |
| `rgba(201,162,94,.74)` | `rgba(var(--c-gold-rgb),.74)` | .rc-k |
| `rgba(201,162,94,.8)` | `rgba(var(--c-gold-rgb),.8)` | .rc-foot i |
| `rgba(201,162,94,0)` | `rgba(var(--c-gold-rgb),0)` | .tt-frame .fr::before、.blk.note |
| `rgba(5,6,8,.30)` | `rgba(var(--c-night-rgb),.30)` | /* 烘焙点 2/6 */ /* 暗角 + 底部压黑，保证文字可读 */ #st-vig |
| `rgba(0,0,0,.35)` | `rgba(var(--c-night-rgb),.35)` | #pane::after |
| `rgba(5,6,8,.40)` | `rgba(var(--c-night-rgb),.40)` | /* 烘焙点 2/6 */ /* 暗角 + 底部压黑，保证文字可读 */ #st-vig |
| `rgba(0,0,0,.42)` | `rgba(var(--c-night-rgb),.42)` | #scene .blk |
| `rgba(10,12,15,.5)` | `rgba(var(--c-night-rgb),.5)` | /* 虚拟摇杆（移动端） */ #r3-stick |
| `rgba(0,0,0,.55)` | `rgba(var(--c-night-rgb),.55)` | /* ── VFX-05 揭示卡的实体质感（§3.5）── */ .rc-card、html.lowfx2 .rc-card |
| `rgba(0,0,0,.62)` | `rgba(var(--c-night-rgb),.62)` | .vfx-sh |
| `rgba(4,5,7,.62)` | `rgba(var(--c-night-rgb),.62)` | /* 热点检视卡 */ #hs-tip |
| `rgba(5,6,8,.62)` | `rgba(var(--c-night-rgb),.62)` | /* 烘焙点 2/6 */ /* 暗角 + 底部压黑，保证文字可读 */ #st-vig、/* 底部字幕：像电影字幕一样浮在视野下沿，不挡画面、不是卡片 */ #r3-sub、#sn-sub,#sn-line |
| `rgba(0,0,0,.7)` | `rgba(var(--c-night-rgb),.7)` | .hs-in、.dlg |
| `rgba(0,0,0,.72)` | `rgba(var(--c-night-rgb),.72)` | /* ── VFX-05 揭示卡的实体质感（§3.5）── */ .rc-card、.rc-card |
| `rgba(10,12,15,.72)` | `rgba(var(--c-night-rgb),.72)` | /* 顶部：房间名 + 操作提示 */ #r3-bar、#r3-lights button、.sn-light |
| `rgba(19,23,29,.72)` | `rgba(var(--c-night-rgb),.72)` | <style> :root |
| `rgba(4,5,7,.76)` | `rgba(var(--c-night-rgb),.76)` | /* ============ 弹窗 ============ */ #mask |
| `rgba(0,0,0,.78)` | `rgba(var(--c-night-rgb),.78)` | #scene .blk |
| `rgba(10,12,15,.78)` | `rgba(var(--c-night-rgb),.78)` | /* 空间锚点提示：走近门/物时浮现的一行小字 */ #r3-cue、/* 沉默倒计时会连续显示 8 秒，放在画面下三分之一处，不挡正中的玻璃罩与画 */ #sn-prompt |
| `rgba(6,8,11,.85)` | `rgba(var(--c-night-rgb),.85)` | /* ── VFX-05 揭示卡的实体质感（§3.5）── */ .rc-card、html.lowfx2 .rc-card |
| `rgba(26,31,38,.86)` | `rgba(var(--c-night-rgb),.86)` | <style> :root |
| `rgba(5,6,8,.86)` | `rgba(var(--c-night-rgb),.86)` | /* 烘焙点 2/6 */ /* 暗角 + 底部压黑，保证文字可读 */ #st-vig |
| `rgba(7,8,10,.86)` | `rgba(var(--c-night-rgb),.86)` | /* 3D 模式下压暗原 HUD 的品牌区，避免遮住 3D 画面 */ body.r3-on #hud |
| `rgba(5,6,8,.88)` | `rgba(var(--c-night-rgb),.88)` | /* 底部字幕：像电影字幕一样浮在视野下沿，不挡画面、不是卡片 */ #r3-sub、#sn-sub,#sn-line |
| `rgba(0,0,0,.9)` | `rgba(var(--c-night-rgb),.9)` | #r3-sub p、#sn-sub p,#sn-who,#sn-text |
| `rgba(11,13,17,.9)` | `rgba(var(--c-night-rgb),.9)` | /* ============ 平面图 ============ */ #planwrap |
| `rgba(17,21,27,.9)` | `rgba(var(--c-night-rgb),.9)` | /* ============ 平面图 ============ */ #planwrap |
| `rgba(7,8,10,.9)` | `rgba(var(--c-night-rgb),.9)` | /* ============ HUD ============ */ #hud |
| `rgba(19,23,29,.90)` | `rgba(var(--c-night-rgb),.90)` | /* 雪花屏是降级阶梯里第一个被关的 */ html.lowfx .panel, html.lowfx #rc |
| `rgba(5,6,8,.90)` | `rgba(var(--c-night-rgb),.90)` | /* 烘焙点 2/6 */ /* 暗角 + 底部压黑，保证文字可读 */ #st-vig |
| `rgba(19,23,29,.92)` | `rgba(var(--c-night-rgb),.92)` | html.fx-l5 .panel,html.fx-l5 #rc |
| `rgba(4,5,7,.92)` | `rgba(var(--c-night-rgb),.92)` | /* ============ 揭示卡：人物立绘 / 历史档案（真实史料） ============ */ #rc |
| `rgba(5,6,8,.93)` | `rgba(var(--c-night-rgb),.93)` | /* 烘焙点 2/6 */ /* 暗角 + 底部压黑，保证文字可读 */ #st-vig、/* ============ 场景 ============ */ .meta |
| `rgba(7,8,10,.94)` | `rgba(var(--c-night-rgb),.94)` | #foot |
| `rgba(12,14,18,.97)` | `rgba(var(--c-night-rgb),.97)` | .hs-in |
| `rgba(19,20,23,.97)` | `rgba(var(--c-night-rgb),.97)` | .rc-card |
| `rgba(22,25,31,.97)` | `rgba(var(--c-night-rgb),.97)` | .hs-in |
| `rgba(0,0,0,.985)` | `rgba(var(--c-night-rgb),.985)` | /* 烘焙点 4/6 */ /* 熄灯：拆掉那张卡片 —— 文字浮在无边的黑里 */ #scene.nolight |
| `rgba(9,10,12,.99)` | `rgba(var(--c-night-rgb),.99)` | .rc-card |
| `rgba(0,0,0,0)` | `rgba(var(--c-night-rgb),0)` | .vfx-sh |
| `rgba(18,22,29,0)` | `rgba(var(--c-night-rgb),0)` | body |
| `rgba(23,28,36,0)` | `rgba(var(--c-night-rgb),0)` | body |
| `rgba(7,8,10,0)` | `rgba(var(--c-night-rgb),0)` | #foot、/* 3D 模式下压暗原 HUD 的品牌区，避免遮住 3D 画面 */ body.r3-on #hud |
| `rgba(70,110,150,.10)` | `rgba(var(--c-silent-rgb),.10)` | .vfx-cctv .live |
| `rgba(70,110,150,.16)` | `rgba(var(--c-silent-rgb),.16)` | #st-tint.cold |
| `rgba(92,106,126,.34)` | `rgba(var(--c-silent-rgb),.34)` | #st-fx |
| `rgba(70,84,102,.18)` | `rgba(var(--c-wall-rgb),.18)` | #st-fx |
| `rgba(224,184,119,.08)` | `rgba(var(--c-warm-rgb),.08)` | .act.m-warm:hover |
| `rgba(224,184,119,.09)` | `rgba(var(--c-warm-rgb),.09)` | .act.m-warm:hover |
| `rgba(224,184,119,.10)` | `rgba(var(--c-warm-rgb),.10)` | .act.m-warm .tag |
| `rgba(214,178,110,.18)` | `rgba(var(--c-warm-rgb),.18)` | .hs-foot |
| `rgba(214,178,110,.22)` | `rgba(var(--c-warm-rgb),.22)` | .hs::after |
| `rgba(224,184,119,.24)` | `rgba(var(--c-warm-rgb),.24)` | .act.m-warm .tag |
| `rgba(224,184,119,.28)` | `rgba(var(--c-warm-rgb),.28)` | .d-ask i:nth-child(1) |
| `rgba(214,178,110,.34)` | `rgba(var(--c-warm-rgb),.34)` | .hs-in |
| `rgba(214,178,110,.4)` | `rgba(var(--c-warm-rgb),.4)` | .hs-foot i |
| `rgba(224,184,119,.4)` | `rgba(var(--c-warm-rgb),.4)` | #plan .brush |
| `rgba(224,184,119,.5)` | `rgba(var(--c-warm-rgb),.5)` | /* 暖 */ .act.m-warm |
| `rgba(214,178,110,.52)` | `rgba(var(--c-warm-rgb),.52)` | .hs::before |
| `rgba(214,178,110,.55)` | `rgba(var(--c-warm-rgb),.55)` | .hs::after |
| `rgba(224,184,119,.6)` | `rgba(var(--c-warm-rgb),.6)` | .d-ask i:nth-child(1)、#r3-lights button[data-l="warm"]、.sn-light[data-k="warm"] |
| `rgba(190,172,140,.62)` | `rgba(var(--c-warm-rgb),.62)` | .hs-foot |
| `rgba(240,214,158,.75)` | `rgba(var(--c-warm-rgb),.75)` | .hs:hover::after,.hs:active::after |
| `rgba(226,196,132,.92)` | `rgba(var(--c-warm-rgb),.92)` | .hs::after |
| `rgba(240,214,158,.95)` | `rgba(var(--c-warm-rgb),.95)` | /* 悬停/聚焦：放大并提亮（桌面 hover + 移动 :active） */ .hs:hover::before,.hs:active: |
| `rgba(38,46,58,.06)` | `rgba(var(--t-dim2-rgb),.06)` | #st-fx |
| `rgba(136,146,160,.09)` | `rgba(var(--t-ink-rgb),.09)` | .act.m-silent .tag |
| `rgba(140,136,128,.14)` | `rgba(var(--t-ink-rgb),.14)` | .tl.zero .col i |
| `rgba(136,146,160,.2)` | `rgba(var(--t-ink-rgb),.2)` | .wring .bg、.act.m-silent .tag |
| `rgba(136,146,160,.34)` | `rgba(var(--t-ink-rgb),.34)` | #breath .orb |
| `rgba(136,146,160,.42)` | `rgba(var(--t-ink-rgb),.42)` | /* 静 */ .act.m-silent |
| `rgba(136,146,160,.5)` | `rgba(var(--t-ink-rgb),.5)` | .d-ask i:nth-child(3) |
| `rgba(140,136,128,.5)` | `rgba(var(--t-ink-rgb),.5)` | .tl.zero .col i |
| `rgba(136,146,160,.55)` | `rgba(var(--t-ink-rgb),.55)` | #r3-lights button[data-l="silent"]、.sn-light[data-k="silent"] |
| `rgba(166,160,148,.62)` | `rgba(var(--t-ink-rgb),.62)` | #r3-movehint |
| `rgba(255,255,255,.012)` | `rgba(var(--t-paper-rgb),.012)` | #planwrap::after |
| `rgba(255,255,255,.02)` | `rgba(var(--t-paper-rgb),.02)` | /* ============ 玻璃层（随厚度加深） ============ */ #pane、.gl li |
| `rgba(255,255,255,.022)` | `rgba(var(--t-paper-rgb),.022)` | .rl-demo |
| `rgba(255,255,255,.026)` | `rgba(var(--t-paper-rgb),.026)` | #plan .room rect.rb |
| `rgba(255,255,255,.028)` | `rgba(var(--t-paper-rgb),.028)` | /* ============ 玻璃层（随厚度加深） ============ */ #pane |
| `rgba(255,255,255,.04)` | `rgba(var(--t-paper-rgb),.04)` | #plan .room.vis rect.rb、/* ── VFX-05 揭示卡的实体质感（§3.5）── */ .rc-card、html.lowfx2 .rc-card |
| `rgba(255,255,255,.045)` | `rgba(var(--t-paper-rgb),.045)` | .act .tag、.spec li |
| `rgba(255,255,255,.05)` | `rgba(var(--t-paper-rgb),.05)` | .tl .col、.rl-card、.rl-demo、.gl li |
| `rgba(255,255,255,.055)` | `rgba(var(--t-paper-rgb),.055)` | .gm-panes span、.act |
| `rgba(220,238,255,.07)` | `rgba(var(--t-paper-rgb),.07)` | #pane::before |
| `rgba(255,255,255,.07)` | `rgba(var(--t-paper-rgb),.07)` | /* ── VFX-05 揭示卡的实体质感（§3.5）── */ .rc-card、html.lowfx2 .rc-card |
| `rgba(255,255,255,.08)` | `rgba(var(--t-paper-rgb),.08)` | .act .tag |
| `rgba(255,255,255,.085)` | `rgba(var(--t-paper-rgb),.085)` | #plan .room rect.rb |
| `rgba(200,214,232,.09)` | `rgba(var(--t-paper-rgb),.09)` | .vfx-lamp |
| `rgba(180,196,214,.11)` | `rgba(var(--t-paper-rgb),.11)` | #st-fx::before |
| `rgba(226,232,240,.14)` | `rgba(var(--t-paper-rgb),.14)` | /* 坏屏拍板第 4 块（设计案 §3.2 为最新权威；三份文档口径打架，见仲裁 §五 ⑥） */ .vfx-cctv .dead |
| `rgba(255,255,255,.14)` | `rgba(var(--t-paper-rgb),.14)` | #plan .desk |
| `rgba(226,232,240,.16)` | `rgba(var(--t-paper-rgb),.16)` | .vfx-cctv .scan |
| `rgba(255,255,255,.16)` | `rgba(var(--t-paper-rgb),.16)` | #plan .room.hid rect.rb、@keyframes vfx-zone-pulse{ 0%、100%、.act |
| `rgba(226,234,244,.20)` | `rgba(var(--t-paper-rgb),.20)` | .vfx-lamp |
| `rgba(206,216,230,.22)` | `rgba(var(--t-paper-rgb),.22)` | #st-fx::before |
| `rgba(226,232,240,.30)` | `rgba(var(--t-paper-rgb),.30)` | /* ── VFX-12 走廊两趟脚印（§3.12）── 一进一出，脚距有差别 */ .vfx-foot |
| `rgba(226,232,240,.40)` | `rgba(var(--t-paper-rgb),.40)` | #st-dust |
| `rgba(226,232,240,.44)` | `rgba(var(--t-paper-rgb),.44)` | #st-dust |
| `rgba(231,226,215,.5)` | `rgba(var(--t-paper-rgb),.5)` | #r3-nub |
| `rgba(255,255,255,.5)` | `rgba(var(--t-paper-rgb),.5)` | #me .dot |
| `rgba(226,232,240,.50)` | `rgba(var(--t-paper-rgb),.50)` | #st-dust |
| `rgba(226,232,240,.55)` | `rgba(var(--t-paper-rgb),.55)` | #st-dust |
| `rgba(226,232,240,.62)` | `rgba(var(--t-paper-rgb),.62)` | #st-dust |
| `rgba(226,232,240,.66)` | `rgba(var(--t-paper-rgb),.66)` | #st-dust |
| `rgba(226,232,240,.70)` | `rgba(var(--t-paper-rgb),.70)` | #st-dust |
| `rgba(226,232,240,.85)` | `rgba(var(--t-paper-rgb),.85)` | #st-dust |
| `rgba(214,206,190,.86)` | `rgba(var(--t-paper-rgb),.86)` | .hs-d |
| `rgba(210,202,186,.88)` | `rgba(var(--t-paper-rgb),.88)` | .bf-ul li |
| `rgba(216,208,192,.9)` | `rgba(var(--t-paper-rgb),.9)` | .bf-block p |
| `rgba(255,255,255,.9)` | `rgba(var(--t-paper-rgb),.9)` | /* 记号：1px 白十字，永久到本局结束。它是唯一的叙事信息，不加 .lowfx 关它 */ .vfx-mk |
| `rgba(255,255,255,.92)` | `rgba(var(--t-paper-rgb),.92)` | 50% |
| `#8bb2d2` | `var(--c-cold)` | <style> :root |
| `#b4523f` | `var(--c-crack)` | <style> :root |
| `#c9714f` | `var(--c-crack)` | .act.m-verdict .tag |
| `rgba(176,206,232,.10)` | `var(--c-glass-veil)` | <style> :root |
| `#c9a25e` | `var(--c-gold)` | <style> :root |
| `#c9a86a` | `var(--c-gold)` | .brand .ver、.src-table summary |
| `#8a7140` | `var(--c-gold-d)` | <style> :root |
| `#9a8f74` | `var(--c-gold-d)` | .tt-main |
| `#000` | `var(--c-night)` | /* 门框暗带：走过一道门 */ #doorbar |
| `#030407` | `var(--c-night)` | #st-dim |
| `#050608` | `var(--c-night)` | /* ============ 房间实景层（装置空间落实到屏幕） ============ */ #stage、.rc-img |
| `#07080a` | `var(--c-night)` | <style> :root、/* ===== ROAM3D inline CSS ===== */ /* =============================== |
| `#0d1014` | `var(--c-night)` | <style> :root |
| `#0e1116` | `var(--c-night)` | .act.m-silent:hover |
| `#12100c` | `var(--c-night)` | body.r3-on .hb.r3-btn |
| `#12151b` | `var(--c-night)` | .dlg |
| `#12161d` | `var(--c-night)` | body |
| `#14150f` | `var(--c-night)` | .btn-main、.btn.solid、.btn.solid:hover |
| `#14181e` | `var(--c-night)` | .act.m-silent:hover |
| `#161a21` | `var(--c-night)` | .act:hover |
| `#171c24` | `var(--c-night)` | body |
| `#1e232c` | `var(--c-night)` | .act:hover |
| `#cbb68e` | `var(--c-warm)` | .blk.hit |
| `#cfc5ae` | `var(--c-warm)` | .tt-main |
| `#dcbb74` | `var(--c-warm)` | .btn-main、.btn.solid:hover |
| `#e0b877` | `var(--c-warm)` | <style> :root |
| `#e6d9bd` | `var(--c-warm)` | .bf-block b、.bf-ul li b |
| `#e8dcc4` | `var(--c-warm)` | .hs-n |
| `#5a5f66` | `var(--t-dim)` | #scene.nolight .blk |
| `#6d695f` | `var(--t-dim)` | <style> :root |
| `#4a4740` | `var(--t-dim2)` | .gl li.lock b、#foot |
| `#4e4b44` | `var(--t-dim2)` | <style> :root |
| `#5a564e` | `var(--t-dim2)` | .gl li.lock |
| `#8892a0` | `var(--t-ink)` | <style> :root |
| `#8a8577` | `var(--t-ink)` | .tt-ver |
| `#8a857a` | `var(--t-ink)` | .rc-name i、.rc-role |
| `#a6a094` | `var(--t-ink)` | <style> :root |
| `#ab9a8d` | `var(--t-ink)` | .blk.miss |
| `#cdc8bc` | `var(--t-paper)` | .rc-cap |
| `#e7e2d7` | `var(--t-paper)` | <style> :root |
| `#f4efe3` | `var(--t-paper)` | .tt-main |
| `#fff` | `var(--t-paper)` | .act:hover |

## 三、手工改动（逐条：位置 / 原值 / 新值 / 对应规格）

### index.html（分镜集）色卡十色

- **`<style> › :root`**
  - 原值：`--bg:var(--c-night); --bg2:var(--c-night); --panel:rgba(var(--c-night-rgb),.72); --panel2:rgba(var(--c-night-rgb),.86); --ink:var(--t-paper); --ink2:var(--t-ink); --dim:var(--t-dim); --dim2:var(--t-dim2); --gold:var(--c- …`
  - 新值：`十色 token + 纸色阶 + --st-* 状态变量 + 兼容别名`

### 色温阶梯：暗部抬升层 + 主光层

- **`#depth 标记`**
  - 原值：`<div id="st-tint"></div>`
  - 新值：`<div id="st-tint"></div> <div id="st-lift" aria-hidden="true"></div> <div id="st-key" aria-hidden="true"></div>`

### 光照逻辑：冷蓝应急灯轮廓层

- **`#depth 标记`**
  - 原值：`<div id="st-fx" aria-hidden="true"></div>`
  - 新值：`<div id="st-fx" aria-hidden="true"></div> <div id="st-rim" aria-hidden="true"></div>`

### 色温阶梯六档 + 光照逻辑（钨丝打底、冷蓝勾轮廓）+ 暗部保留线脚

- **`#st-lift / #st-key / #st-rim`**
  - 原值：`#st-tint.silent{opacity:0}`
  - 新值：`#st-tint.silent{opacity:0} /* ══ ART-PASS v20261212 · 色温阶梯三件套（分镜集六档）═══════════════ 全部 static，只被 opacity 驱动（遵守 V-1）。 #st-lift 暗部抬升：黑位抬到能看见墙面转折，不许压成纯黑 #st-key 主光：钨丝暖光，自上偏左，随阶梯退暖 #st-rim 冷蓝应急灯：只勾地脚线与两侧边棱，不做均匀补光、不做顶光平铺 */ #st-lift{ position:absolute;inset:0;point …`

### 后期：分档颗粒（细 96px → 粗 220px）

- **`#st-fx::after`**
  - 原值：`background-size:120px 120px;background-repeat:repeat; opacity:var(--stage-grain,0);`
  - 新值：`background-size:var(--st-grain-px,120px) var(--st-grain-px,120px);background-repeat:repeat; opacity:var(--stage-grain,0);`

### 后期：轻微暗角 + 克制的色差（左右边缘 5% 暖红/冷蓝错位）

- **`#st-vig`**
  - 原值：`radial-gradient(120% 92% at 50% 42%,transparent 26%,rgba(var(--c-night-rgb),.62) 72%,rgba(var(--c-night-rgb),.93) 100%), linear-gradient(180deg,rgba(var(--c-night-rgb),.86) 0%,rgba(var(--c-night-rgb),.30) 22%,rgba(var(-- …`
  - 新值：`linear-gradient(90deg,rgba(var(--c-crack-rgb),.05) 0%,transparent 1.6%,transparent 98.4%,rgba(var(--c-cold-rgb),.05) 100%), radial-gradient(120% 92% at 50% 42%,transparent 30%,rgba(var(--c-night-rgb),.50) 74%,rgba(var(--c-night-rgb),.84) 100%), linear-gradient …`

### 禁改项保护：六级降级对新图层同样生效

- **`html.lowfx / html.fx-l5`**
  - 原值：`html.lowfx #st-tint{mix-blend-mode:normal;opacity:.34}`
  - 新值：`html.lowfx #st-tint{mix-blend-mode:normal;opacity:.34} /* ART-PASS：L3 简合成 —— 新增三层同样摘掉混合模式并压低不透明度；L5 静态化摘掉纵深 */ html.lowfx #st-key{mix-blend-mode:normal;opacity:calc(var(--st-warm,.88) * .26)} html.lowfx #st-rim{mix-blend-mode:normal;opacity:calc(var(--st-cold, …`

### 暗部保留可辨识的建筑线脚，不许压成纯黑

- **`#scene.nolight`**
  - 原值：`background:rgba(var(--c-night-rgb),.985); border-color:transparent;border-radius:0;box-shadow:none;`
  - 新值：`background:rgba(var(--c-night-rgb),.945); /* ART-PASS：熄灯也保留一线线脚，不压成纯黑 */ border-color:transparent;border-radius:0;box-shadow:none;`

### 玻璃母题：多层反光、内侧痕迹分层

- **`#pane`**
  - 原值：`background: linear-gradient(118deg, rgba(var(--c-glass-rgb),.055) 0%, rgba(var(--c-glass-rgb),0) 14%, rgba(var(--t-paper-rgb),.028) 33%, rgba(var(--c-glass-rgb),0) 47%, rgba(var(--c-glass-rgb),.05) 78%, rgba(var(--t-pape …`
  - 新值：`background: linear-gradient(118deg, rgba(var(--c-glass-rgb),.055) 0%, rgba(var(--c-glass-rgb),0) 14%, rgba(var(--t-paper-rgb),.028) 33%, rgba(var(--c-glass-rgb),0) 47%, rgba(var(--c-glass-rgb),.05) 78%, rgba(var(--t-paper-rgb),.02) 100%), radial-gradient(4`

### 玻璃母题：边缘高光

- **`#pane::after`**
  - 原值：`box-shadow:inset 0 0 190px rgba(var(--c-cold-rgb),.09), inset 0 0 60px rgba(var(--c-night-rgb),.35);`
  - 新值：`box-shadow: inset 0 0 0 1px rgba(var(--c-glass-rgb),.34), inset 0 1px 0 rgba(var(--c-glass-rgb),.46), inset 0 -1px 0 rgba(var(--c-glass-rgb),.16), inset 0 0 190px rgba(var(--c-cold-rgb),.10), inset 0 0 60px rgba(var(--c-night-rgb),.35);`

### UI 不抢画面：可点光点呼吸节奏放慢

- **`.hs::before`**
  - 原值：`animation:hs-pulse 3.4s ease-in-out infinite;`
  - 新值：`animation:hs-pulse 5.8s ease-in-out infinite;`
- **`r3engine › loop()`**
  - 原值：`m.userData.t+=dt*2.4; m.scale.setScalar(1+Math.sin(m.userData.t)*0.16);`
  - 新值：`m.userData.t+=dt*1.05; /* ART-PASS：呼吸放慢、幅度收窄 */ m.scale.setScalar(1+Math.sin(m.userData.t)*0.08);`

### UI 不抢画面：呼吸幅度收窄

- **`@keyframes hs-pulse`**
  - 原值：`0%,100%{transform:scale(.86);opacity:.42} 50%{transform:scale(1.12);opacity:.92}`
  - 新值：`0%,100%{transform:scale(.90);opacity:.50} 50%{transform:scale(1.08);opacity:.82}`

### 转场的光带实现

- **`#doorbar`**
  - 原值：`position:fixed;top:0;bottom:0;width:18%;background:var(--c-night);opacity:0;`
  - 新值：`position:fixed;top:0;bottom:0;width:22%;opacity:0; /* ART-PASS：门框暗带改成「暗带 + 一道鎏金光带」——房间之间用门洞与光带切转 */ background:linear-gradient(90deg,rgba(var(--c-night-rgb),0) 0%,rgba(var(--c-night-rgb),.55) 34%,rgba(var(--c-night-rgb),.94) 78%,rgba(var(--c-gold-rgb),.22) 95% …`

### 排版与 UI：标题走衬线、强调色用暗金

- **`.tt-main`**
  - 原值：`background:linear-gradient(180deg,var(--t-paper) 0%,var(--c-warm) 62%,var(--c-gold-d) 100%);`
  - 新值：`background:linear-gradient(180deg,var(--t-paper) 0%,var(--c-warm) 52%,var(--c-gold-d) 100%);`
- **`h1–h4`**
  - 原值：`*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}`
  - 新值：`*{box-sizing:border-box;-webkit-tap-highlight-color:transparent} /* ART-PASS：标题层级统一衬线（h1–h4 及卡名），界面文字保持无衬线小字，不抢画面 */ h1,h2,h3,h4{font-family:var(--serif);font-weight:600;letter-spacing:.04em;color:var(--t-paper)} h1 b,h2 b,h3 b,h4 b,em.gold{color:var(--c-gold) …`

### 镜头语言：缓慢推拉与横向滑轨

- **`#depth`**
  - 原值：`transition:transform 140ms linear; } .st-img{`
  - 新值：`transition:transform 240ms linear; /* ART-PASS：环视更慢更稳 */ } .st-img{`
- **`.hs-layer`**
  - 原值：`transition:transform 140ms linear; /* 与 #depth 同参数，两者同步转动 */`
  - 新值：`transition:transform 240ms linear; /* ART-PASS：与 #depth 同参数，两者同步转动 */`

### 色温阶梯六档（overview.md 四幕 + index.html 六档）

- **`STAGECSS + TEMP`**
  - 原值：`var STAGECSS = { S0:{dim:0, bloom:0, dust:0, grain:.06, hue:.08, pane:1.00}, S1:{dim:.06, bloom:.05, dust:.22, grain:.18, hue:.14, pane:1.06}, S2:{dim:.14, bloom:.22, dust:.38, grain:.34, hue:.26, pane:1.22}, S3:{dim:0,  …`
  - 新值：`/* ── ART-PASS v20261212 · 色温阶梯（分镜集六档）──────────────────────── 2700K 暖黄 → 3400K 暖灰 → 4300K 青灰 → 5000K 冷灰 → 5600K 铅灰 → 熄灯。 每档五项：主光色温 k、暖冷占比 warm/cold、暗部抬升 lift、颗粒 grain/gpx、浮尘 dust。 熄灯档 warm=0，主光归零，不残留暖光。 */ var TEMP = { K0:{name:'2700K 暖黄',k:2700,warm:.88,cold …`

### 色温阶梯：颗粒强度按档取值

- **`pushStage()`**
  - 原值：`var gBase = c.grain, pBase = (c.pane == null) ? VFX_MAX.pane : c.pane;`
  - 新值：`var T = detectTemp(s), tC = TEMP[T]; var gBase = Math.max(c.grain, tC.grain), pBase = (c.pane == null) ? VFX_MAX.pane : c.pane;`

### 色温阶梯：档位变化也触发重绘

- **`pushStage()`**
  - 原值：`if(!force && !changed && Math.abs(prog01 - VFX_LAST.prog) < 0.02 && Math.abs(sil01 - VFX_LAST.sil) < 0.02) return;`
  - 新值：`if(!force && !changed && T === VFX_TEMP && Math.abs(prog01 - VFX_LAST.prog) < 0.02 && Math.abs(sil01 - VFX_LAST.sil) < 0.02) return; VFX_TEMP = T;`

### 色温阶梯：浮尘密度按档

- **`pushStage()`**
  - 原值：`r.setProperty('--stage-dust', (c.dust * (1 - 0.45 * sil01)).toFixed(3));`
  - 新值：`r.setProperty('--stage-dust', (tC.dust * (1 - 0.45 * sil01)).toFixed(3)); /* 浮尘密度按档 */`

### 色温阶梯：五项同时改

- **`pushStage()`**
  - 原值：`r.setProperty('--stage-pane', VFX_MAX.pane.toFixed(3));`
  - 新值：`r.setProperty('--stage-pane', VFX_MAX.pane.toFixed(3)); /* ART-PASS：色温阶梯六档 —— 主光色温、暖冷占比、暗部抬升、颗粒尺度一并写入 */ r.setProperty('--st-warm', tC.warm.toFixed(3)); r.setProperty('--st-cold', tC.cold.toFixed(3)); r.setProperty('--st-lift', tC.lift.toFixed(3)); r.setProper …`

### 色温阶梯：熄灯提问也进入熄灯档

- **`applyLight()`**
  - 原值：`stageEl.classList.toggle('dark', light === 'silent'); }`
  - 新值：`stageEl.classList.toggle('dark', light === 'silent'); try{ pushStageSched(false, false); }catch(e){} /* ART-PASS：换光后重算色温档（熄灯不留暖光） */ }`

### 验收接口：读当前色温档

- **`window.__FX`**
  - 原值：`reduced: function(){ return MOTION_REDUCED; } };`
  - 新值：`reduced: function(){ return MOTION_REDUCED; }, temp: function(){ return VFX_TEMP; }, /* ART-PASS：当前色温档 K0–K4 / OFF */ kelvin: function(){ return TEMP[VFX_TEMP]; } };`

### 光照逻辑：斜打主光 + 冷蓝轮廓光，不顶光平铺

- **`r3engine › buildScene()`**
  - 原值：`function buildScene(){ R.scene=new THREE.Scene(); R.scene.background=new THREE.Color(0x07080a); R.scene.fog=new THREE.FogExp2(0x07080a,0.024); // 夜展厅灯光：环境弱光 + 每房间暖射灯（随阶段联动） var amb=new THREE.AmbientLight(0x4a5464,0.72);  …`
  - 新值：`function buildScene(){ R.scene=new THREE.Scene(); R.scene.background=new THREE.Color(0x07080a); R.scene.fog=new THREE.FogExp2(0x07080a,0.024); /* ART-PASS v20261212 · 光位（分镜集：低照度钨丝暖光打底 + 冷蓝应急灯只勾轮廓） · 补光：冷蓝环境光，低强度，只负责把暗部抬到能看见墙面转折，不铺面。 · 主光：每间一盏钨丝射灯，从「上偏西」斜打，不再是顶 …`

### 色温阶梯：三维灯光按六档同步

- **`r3engine › applyStageLight()`**
  - 原值：`/* ---------- 阶段灯光联动 ---------- */ function applyStageLight(){ if(!R.ready\|\|!R.lights) return; var dim=0,hue=0; try{ var cs=getComputedStyle(document.documentElement); dim=parseFloat(cs.getPropertyValue('--stage-dim'))\|\| …`
  - 新值：`/* ---------- 阶段灯光联动（ART-PASS：按色温阶梯六档）---------- */ var _artWarm = new THREE.Color(0xe0b877), _artCold = new THREE.Color(0x8bb2d2); function applyStageLight(){ if(!R.ready\|\|!R.lights) return; try{ artTierLite(); }catch(e){} /* ART-PASS：降级档位变化时卸掉 / 恢复法线与粗糙度贴图（随 …`

### 材质：载入 7 组 CC0 扫描贴图（零外部请求）

- **`r3engine › loadModel()`**
  - 原值：`R.model.traverse(function(o){ if(o.isMesh && o.material){`
  - 新值：`artTextures(); /* ART-PASS：载入内嵌 CC0 扫描材质 */ R.model.traverse(function(o){ if(o.isMesh && o.material){`

### 材质：反照率 / 法线 / 粗糙度三张贴图，盒式坐标按米铺

- **`r3engine › loadModel()`**
  - 原值：`o.material.envMapIntensity = 0.5;`
  - 新值：`o.material.envMapIntensity = 0.5; try{ artMaterials(o); }catch(err){} /* ART-PASS：真实扫描材质 + 真实尺度贴图坐标 */`

### 玻璃母题：边棱高光 / 内侧痕迹 / 人物倒影

- **`r3engine › loadModel()`**
  - 原值：`cb(true); }, function(err){ console.warn('GLB parse failed',err); cb(false); });`
  - 新值：`try{ artGlass(R); }catch(err){} cb(true); }, function(err){ console.warn('GLB parse failed',err); cb(false); });`

### 色板 token 化：玻璃青

- **`r3engine › buildHotspots()`**
  - 原值：`new THREE.MeshBasicMaterial({color:0x9fd8ff,transparent:true,opacity:.92,depthTest:false})`
  - 新值：`new THREE.MeshBasicMaterial({color:0xb0cee8,transparent:true,opacity:.80,depthTest:false})`

### 色板 token 化：玻璃青 / 暗金暗部

- **`r3engine › syncSeen()`**
  - 原值：`m.material.color.setHex(seen?0x8a7140:0x9fd8ff); m.material.opacity=seen?.55:.92;`
  - 新值：`m.material.color.setHex(seen?0x8a7140:0xb0cee8); m.material.opacity=seen?.55:.80;`

### 玻璃母题：倒影随视点 / 色温阶梯同步

- **`r3engine › loop()`**
  - 原值：`updateCamera(dt); R.hotspots.forEach(function(m){`
  - 新值：`updateCamera(dt); if(R.frame%20===0) artPollStage(); /* ART-PASS：色温阶梯 → 三维灯光 */ try{ artUpdateGlass(R); }catch(e){} /* ART-PASS：玻璃里的人物倒影 */ R.hotspots.forEach(function(m){`

### 材质包浆 / 玻璃母题 / 分档灯光

- **`r3engine › 新增 ART 段`**
  - 原值：`window.R3={`
  - 新值：`/* ========================================================================== ART-PASS v20261212b —— 三维侧美术：真实扫描材质 / 玻璃反射 / 分档灯光同步 只改绘制与灯光，不碰模型几何、热点语义、行走与叙事。 材质：7 组 CC0 扫描材质（ambientCG），反照率 / 法线(或凹凸) / 粗糙度三张贴图， 内嵌在 <script id="art-tex"> 里，零外部请求；按真实尺度做盒式贴图坐标。 === …`

### 色板 token 化：裂纹红

- **`app › 信任裂纹 SVG`**
  - 原值：`stroke="rgba(210,110,86,.9)"`
  - 新值：`stroke="#b4523f"`
- **`app › 信任裂纹 SVG`**
  - 原值：`stroke="rgba(210,110,86,.6)"`
  - 新值：`stroke="#b4523f" stroke-opacity=".6"`

### 验收探针（只读）

- **`r3engine › window.R3`**
  - 原值：`debugInfo:function(){return {monaMesh:R.debug.monaMesh\|\|null,monaTextured:!!R.debug.monaTextured,monaErr:R.debug.monaErr\|\|null,on:R.on,ready:R.ready};},`
  - 新值：`debugInfo:function(){return {monaMesh:R.debug.monaMesh\|\|null,monaTextured:!!R.debug.monaTextured,monaErr:R.debug.monaErr\|\|null,on:R.on,ready:R.ready};}, /* ART-PASS：只读验收探针 —— 玻璃层与分档灯光的当前状态 */ art:function(){return {glass:!!ART.glass,edges:ART.glass?ART.glass.e …`

### 材质：7 组 CC0 扫描贴图内嵌（ambientCG，CC0 1.0）

- **`index.html › <script id="art-tex">`**
  - 原值：`</body> </html>`
  - 新值：`<script type="application/json" id="art-tex">{"floor": {"id": "WoodFloor064", "use": "深色拼花木地板 —— 各房间地面", "url": "https://ambientcg.com/view?id=WoodFloor064", "license": "CC0 1.0", "map": "/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDAAYEBQYFBAYGBQYHBwYIChAKCgkJChQODwwQFxQY …`

### 材质授权声明：新增 7 组 CC0 材质（原声明逐字保留）

- **`素材来源与授权清单`**
  - 原值：`<li>四名角色立绘 · AI 生成影像 · 虚构人物，不指涉真实个人</li>`
  - 新值：`<li>四名角色立绘 · AI 生成影像 · 虚构人物，不指涉真实个人</li> <li>三维展厅材质 · 7 组扫描材质（ambientCG，CC0 1.0 公有领域贡献，无需署名）：WoodFloor064 / PaintedPlaster017 / Wood051 / Metal007 / Metal042B / Paper003 / Fabric019 · 已内嵌，页面不向外部请求</li>`

### 版本戳

- **`.brand .ver`**
  - 原值：`<span class="ver">v20261210</span>`
  - 新值：`<span class="ver">v20261212b</span>`
- **`.tt-ver`**
  - 原值：`v20261210 · 史实订正 · 六级降级`
  - 新值：`v20261212b · 夜巡分镜美术对位 · 扫描材质 · 史实订正 · 六级降级`


## 三之二、材质贴图清单（7 组，全部 CC0 1.0，来源 ambientCG，已内嵌，页面零外部请求）

| 用途 | 材质 | 出处 | 授权 | 内嵌大小 |
|---|---|---|---|---|
| 深色拼花木地板 —— 各房间地面 | WoodFloor064 | https://ambientcg.com/view?id=WoodFloor064 | CC0 1.0 | 38 KB |
| 刷漆灰泥 —— 展墙（染深绿）/ 天花 / 踢脚与门框线脚 | PaintedPlaster017 | https://ambientcg.com/view?id=PaintedPlaster017 | CC0 1.0 | 99 KB |
| 深色 espresso 木纹 —— 公文柜、写字台、椅、木门、画框内衬 | Wood051 | https://ambientcg.com/view?id=Wood051 | CC0 1.0 | 76 KB |
| 带划痕与凹凸的鎏金 —— 画框线脚、玻璃罩铜框、家具铜件 | Metal007 | https://ambientcg.com/view?id=Metal007 | CC0 1.0 | 46 KB |
| 脏污黄铜 —— 门把手、五金、灯架 | Metal042B | https://ambientcg.com/view?id=Metal042B | CC0 1.0 | 83 KB |
| 起皱纸 —— 借展函、标签纸、签字纸 | Paper003 | https://ambientcg.com/view?id=Paper003 | CC0 1.0 | 27 KB |
| 平纹织物 —— 椅面（染暗） | Fabric019 | https://ambientcg.com/view?id=Fabric019 | CC0 1.0 | 134 KB |

每张压到 512px（粗糙度 / 凹凸 256px）JPEG；原 1K 下载包由 `fetch_textures.py` 自动获取并压缩，产物 `art_tex.json`。页面「素材来源与授权」清单里追加了一条声明，原有条目逐字未动。
## 四、按默认处理的地方（规格未给数值，取了保守值，可改）

- **纸色阶**：正文与弱化文字需要比十色更亮/更灰的颜色，规格未覆盖。保留原有四级文字色（#e7e2d7 / #a6a094 / #6d695f / #4e4b44，与暖光同色相 40°），定义为 `--t-paper / --t-ink / --t-dim / --t-dim2`，只用于文字。
- **色温档位与剧情的对应**：2700K 起步；步数 ≥ 8 或首次识破谎言 → 3400K；步数 ≥ 16 → 4300K；中央对质 / 玻璃加厚 → 5000K；结局页 → 5600K；熄灯（沉浸熄灯或用「熄灯」提问）→ 熄灯档。
- **暖冷占比 / 暗部抬升 / 颗粒 / 浮尘的具体数值**：规格只给了方向，六档取值见 `TEMP` 表（如 2700K 暖 .88 / 冷 .12 / 抬升 .10 / 颗粒 .10 / 浮尘 .12）。
- **轮廓光的实现**：2.5D 层是照片，无法给人物勾真轮廓，`#st-rim` 做的是地脚线光带 + 两侧边棱光；三维侧是一盏低角度冷蓝平行光，能勾到肩线、地脚线与器物边棱。
- **色差**：没有上 SVG 位移滤镜（成本高、与 V-1 铁律冲突），只在画面左右边缘做了 5% 的暖红 / 冷蓝错位。
- **仍然是通用体的部分**：四个人物是体块人形（方盒 + 球头），这次只换了材质、没有重新建模；肤色与衣料仍是纯色。要让他们不通用，需要另做人物模型，不在这一轮范围。
- **贴图尺度**：一张地板贴图铺 1.8 m、墙面 2.2 m、家具木纹 0.7 m、鎏金 0.35 m，按国家厅常见尺度取的，没有实测依据。
- **染色**：规格色是 sRGB，渲染器按线性空间解释，所以染色值先转线性再乘；这一步不做，墙会亮一截、发薄荷。
- **画心位置**：模型里内框是实心木盒，把画心包在里面；按热点 `mona` 的坐标（z=-2.72）把画心节点前移到该面，垫图与材质未动。
- **性能**：三维场景多 2 盏灯（轮廓光、画灯）与若干透明小面，软件渲染下帧数约少 16%；真 GPU 上影响小，掉帧自适应降级仍在工作。

## 五、禁改项核对（改写前 vs 改写后）

| 项 | 结果 |
|---|---|
| 剧情文本（40 个叙事节点） | 逐字一致 |
| 四个结局与信任值逻辑 | `ENDINGS / ENDING_GLASS / trust*` 原样 |
| 房间拓扑与可点物件语义 | `ROOMS / LINKS / HOT3D / HOTSPOTS` 未改；热点只换了颜色与节奏 |
| 5.4 cm 标注 | 48 处 → 48 处 |
| 素材授权声明 | 原样（「公有领域」多出的 1 处是代码注释） |
| 《蒙娜丽莎》画心垫图 | 19 段内联资产逐段哈希一致，GLB 模型一致 |
| 调查者不露正脸 | 玻璃上的影子是无五官的头肩剪影 |
| 六级降级与「减弱动效」 | L0–L5 逐档实测生效；减弱动效锁 L5、三维入口禁用、视差不复活 |
| 零外部请求 | 0 外部引用、0 fetch/XHR、无 CDN / 外部字体 / 外部图片 |

## 六、验收记录

- `static_check.py`：叙事 / 资产 / 语法 / 游离颜色（结果见上表）。
- `verify.js`：1280×900 与 390×844 两端——标题、展厅、结尾三处横向溢出均为 0；控制台 0 报错；0 失败请求；0 外部请求；六档色温逐档读数；熄灯档三维主光强度 0；六级降级逐档核对 DOM 类名与计算样式；减弱动效下走原平面叙事。
- `narrative_smoke.js`：对原版与改写后各跑一遍「01 → 02 → 03 → 06」，节点推进一致，厚度计 5.4cm 在位。
- 目检：七个房间 × 各档截图，画厅特写与原版对照（《蒙娜丽莎》改写后可见）。
