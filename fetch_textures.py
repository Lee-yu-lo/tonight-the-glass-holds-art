# -*- coding: utf-8 -*-
"""下载 CC0 扫描材质（ambientCG），压缩成 512px JPEG 并转 base64，供 art_pass.py 内嵌进 index.html。
用法：python fetch_textures.py   → 写出 art_tex.json（约 1MB）
授权：ambientCG 全部素材为 CC0 1.0 Universal（公有领域贡献），无需署名；出处逐张记录在 SOURCE 表。"""
import base64, glob, io, json, os, urllib.request, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "tex_cache")
SIZE = 512

# key → (assetId, 用途)
SOURCE = {
    "floor":   ("WoodFloor064",      "深色拼花木地板 —— 各房间地面"),
    "plaster": ("PaintedPlaster017", "刷漆灰泥 —— 展墙（染深绿）/ 天花 / 踢脚与门框线脚"),
    "wood":    ("Wood051",           "深色 espresso 木纹 —— 公文柜、写字台、椅、木门、画框内衬"),
    "gold":    ("Metal007",          "带划痕与凹凸的鎏金 —— 画框线脚、玻璃罩铜框、家具铜件"),
    "brass":   ("Metal042B",         "脏污黄铜 —— 门把手、五金、灯架"),
    "paper":   ("Paper003",          "起皱纸 —— 借展函、标签纸、签字纸"),
    "fabric":  ("Fabric019",         "平纹织物 —— 椅面（染暗）"),
}

def fetch(asset):
    out = os.path.join(CACHE, asset)
    if not os.path.isdir(out) or not glob.glob(os.path.join(out, "*.jpg")):
        os.makedirs(out, exist_ok=True)
        url = "https://ambientcg.com/get?file=%s_1K-JPG.zip" % asset
        data = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=120).read()
        z = os.path.join(out, "a.zip"); open(z, "wb").write(data)
        zipfile.ZipFile(z).extractall(out)
    return out

def pick(folder, *names):
    fs = [f for f in glob.glob(os.path.join(folder, "**", "*.jpg"), recursive=True)]
    for n in names:
        for f in fs:
            if n in os.path.basename(f):
                return f
    raise SystemExit("缺贴图 %s in %s: %s" % (names, folder, fs))

def b64(path, size=SIZE, q=80):
    from PIL import Image
    im = Image.open(path).convert("RGB")
    if size and max(im.size) > size:
        im = im.resize((size, size), Image.LANCZOS)
    buf = io.BytesIO(); im.save(buf, "JPEG", quality=q, optimize=True, progressive=True)
    return base64.b64encode(buf.getvalue()).decode("ascii"), len(buf.getvalue())

def main():
    out = {}
    for key, (asset, use) in SOURCE.items():
        d = fetch(asset)
        m = {"map": b64(pick(d, "Color")), "nrm": b64(pick(d, "NormalGL")), "rgh": b64(pick(d, "Roughness"), 256, 74), "bmp": b64(pick(d, "Displacement"), 256, 74)}
        out[key] = {"id": asset, "use": use, "url": "https://ambientcg.com/view?id=" + asset, "license": "CC0 1.0",
                    "map": m["map"][0], "nrm": m["nrm"][0], "rgh": m["rgh"][0], "bmp": m["bmp"][0]}
        print(key, asset, "map %dKB nrm %dKB rgh %dKB bmp %dKB" % (m["map"][1] // 1024, m["nrm"][1] // 1024, m["rgh"][1] // 1024, m["bmp"][1] // 1024))
    json.dump(out, open(os.path.join(HERE, "art_tex.json"), "w", encoding="utf-8"), ensure_ascii=False)
    print("art_tex.json", os.path.getsize(os.path.join(HERE, "art_tex.json")) // 1024, "KB")

if __name__ == "__main__":
    main()
