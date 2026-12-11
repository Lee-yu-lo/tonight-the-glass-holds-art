# -*- coding: utf-8 -*-
"""静态回归：对比改写前(orig) 与改写后(new)的 index.html。
核对：剧情节点逐字一致、内联资产（画心垫图 / 模型 / 历史照片）逐段哈希一致、授权与标注文本计数一致、
CSS 游离颜色余量、内联脚本语法。用法：python static_check.py orig.html index.html"""
import collections, hashlib, os, re, subprocess, sys, tempfile

PY_NODE = "/Users/jiangzhuang/.workbuddy/binaries/node/versions/22.22.2/bin/node"

def load(p):
    s = open(p, encoding="utf-8").read()
    return s, re.sub(r"data:[a-zA-Z0-9/+.-]+;base64,[A-Za-z0-9+/=]+", "data:B64", s)

def parts(t):
    sc = re.findall(r"<script(?:\s[^>]*)?>(.*?)</script>", t, re.S)
    css = re.search(r"<style>(.*?)</style>", t, re.S).group(1)
    body = t[t.find("<body"):t.find('<script id="r3-model-data"')]
    return sc, css, body

def main(o, n):
    so, to = load(o); sn, tn = load(n)
    a, b = parts(to), parts(tn)
    out = {}
    # 1 剧情节点
    rx = r"P\['(\d+)'\] = \{.*?\n\}\};"
    po, pn = re.findall(rx, a[0][0], re.S), re.findall(rx, b[0][0], re.S)
    out["narrative_nodes"] = "%d/%d identical=%s" % (len(po), len(pn), po == pn)
    # 2 结局与信任值相关函数名仍在
    out["endings_kept"] = all(k in b[0][0] for k in ["var ENDINGS = {'35':'A','36':'B','37':'C','38':'D'}", "var ENDING_GLASS", "trustIlya", "trustAda", "trustHenry", "trustMarcus"])
    # 3 内联资产哈希
    bo = re.findall(r"data:[a-zA-Z0-9/+.-]+;base64,[A-Za-z0-9+/=]+", so)
    bn = re.findall(r"data:[a-zA-Z0-9/+.-]+;base64,[A-Za-z0-9+/=]+", sn)
    h = lambda xs: collections.Counter(hashlib.md5(x.encode()).hexdigest() for x in xs)
    out["inline_assets"] = "%d/%d identical=%s" % (len(bo), len(bn), h(bo) == h(bn))
    mo = re.search(r'<script id="r3-model-data"[^>]*>(.*?)</script>', so, re.S).group(1)
    mn = re.search(r'<script id="r3-model-data"[^>]*>(.*?)</script>', sn, re.S).group(1)
    out["glb_model"] = "identical=%s" % (mo == mn)
    out["aset_mona_kept"] = ("ASET.mona" in b[0][4]) and ("C2RMF" in tn)
    # 4 标注与授权文本
    out["labels"] = {k: "%d→%d" % (to.count(k), tn.count(k)) for k in ["C2RMF", "5.4", "AI 生成", "公有领域", "不指涉真实", "2 厘米", "SA/NC/ND"]}
    # 5 第三方库与叙事/空间脚本未动
    names = ["app", "model", "three", "gltf", "r3engine", "r3narr", "r3hook", "spatial"]
    out["scripts_changed"] = [names[i] for i, (x, y) in enumerate(zip(a[0], b[0])) if x != y]
    # 6 app.js 字符串字面量差异（只应是版本戳与色温相关）
    st = lambda x: collections.Counter(re.findall(r"'((?:[^'\\\n]|\\.)*)'", x))
    out["app_strings_removed"] = sorted((st(a[0][0]) - st(b[0][0])).elements())
    out["app_strings_added"] = sorted((st(b[0][0]) - st(a[0][0])).elements())
    # 7 CSS 游离颜色
    core = re.sub(r'url\("data:[^"]*"\)', "", b[1])
    out["css_hex_left"] = sorted(set(m.group(0).lower() for m in re.finditer(r"#[0-9a-fA-F]{3,8}\b", core)))
    out["css_numeric_rgb_left"] = sorted(set(m.group(0).replace(" ", "") for m in re.finditer(r"rgba?\(\s*\d[^)]*\)", core)))
    uris = " ".join(re.findall(r'url\("data:[^"]*"\)', b[1]))
    out["data_uri_colors"] = sorted(set(re.findall(r"rgba?\([0-9,.\s]*\)|#[0-9a-fA-F]{6}\b", uris)))
    out["markup_color_literals"] = re.findall(r'(?:fill|stroke)="(?:#[0-9a-fA-F]{3,6}|rgba?\([0-9,.\s]*\))"', b[2])
    # 8 零外部请求：标签级
    out["external_refs"] = re.findall(r'(?:src|href)="(https?:)?//[^"]+"', re.sub(r'data:[a-zA-Z0-9/+.-]+;base64,[A-Za-z0-9+/=]+', "", b[2]))
    out["url_calls_nonlocal"] = [u for u in re.findall(r"url\(([^)]*)\)", b[1]) if not u.strip('"\' ').startswith(("data:", "#"))]
    out["fetch_xhr"] = len(re.findall(r"\bfetch\(|XMLHttpRequest|importScripts|@import", b[1] + b[0][0] + b[0][4] + b[0][5] + b[0][6] + b[0][7]))
    # 9 语法
    d = tempfile.mkdtemp(); ok = []
    for nm, code in zip(names, b[0]):
        if nm == "model":
            continue
        f = os.path.join(d, nm + ".js"); open(f, "w", encoding="utf-8").write(code)
        r = subprocess.run([PY_NODE, "--check", f], capture_output=True, text=True)
        ok.append("%s:%s" % (nm, "ok" if r.returncode == 0 else "ERR " + r.stderr[-200:]))
    out["syntax"] = ok
    for k, v in out.items():
        print(k, "=", v)
    return out

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
