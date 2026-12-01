#!/usr/bin/env python3
"""从 PPTX 抽出每页元素的 id / 名称 / 类型 / 包围盒（英寸）/ 文字，生成 slides.json。
用法: python extract_slides.py deck.pptx slides.json
组合形状会展开成子元素（坐标换算到页面坐标）。
id 约定 p{页号}-z{z序}-s{shape_id}，页内唯一；同页 table/text 共享 shape_id 时靠 z 序区分。
"""
import json, sys
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE

E = 914400.0


def walk(shapes, out, page, z, seen, stats, ox=0, oy=0, sx=1.0, sy=1.0, prefix=""):
    for sh in shapes:
        x = ox + (sh.left or 0) * sx; y = oy + (sh.top or 0) * sy
        w = (sh.width or 0) * sx; h = (sh.height or 0) * sy
        if sh.shape_type == MSO_SHAPE_TYPE.GROUP:
            g = sh._element.grpSpPr.find('{http://schemas.openxmlformats.org/drawingml/2006/main}xfrm')
            try:
                cx, cy = g.chOff.x, g.chOff.y; cw, ch = g.chExt.cx or 1, g.chExt.cy or 1
                nsx, nsy = w / cw, h / ch
                walk(sh.shapes, out, page, z, seen, stats,
                     x - cx * nsx, y - cy * nsy, nsx, nsy, prefix + str(sh.shape_id) + "/")
            except Exception:
                walk(sh.shapes, out, page, z, seen, stats,
                     x, y, sx, sy, prefix + str(sh.shape_id) + "/")
            continue
        if sh.shape_type == MSO_SHAPE_TYPE.PICTURE: kind = "picture"
        elif getattr(sh, "has_table", False) and sh.has_table: kind = "table"
        elif getattr(sh, "has_chart", False) and sh.has_chart: kind = "chart"
        elif sh.shape_type == MSO_SHAPE_TYPE.MEDIA: kind = "media"
        elif sh.has_text_frame and sh.text_frame.text.strip(): kind = "text"
        else: kind = "shape"
        auto = ""
        try:
            if sh.shape_type == MSO_SHAPE_TYPE.AUTO_SHAPE: auto = str(sh.auto_shape_type).split(".")[-1].split(" ")[0]
        except Exception: pass
        if "ARROW" in auto.upper(): kind = "arrow"
        base = f"p{page}-z{z}-s{prefix}{sh.shape_id}"
        sid, n = base, 1
        while sid in seen:
            n += 1; sid = f"{base}-{n}"
        if sid != base: stats["dups"] += 1
        seen.add(sid)
        out.append({"id": sid, "name": sh.name, "kind": kind, "auto_shape": auto,
                    "bbox": [round(x / E, 3), round(y / E, 3), round((x + w) / E, 3), round((y + h) / E, 3)],
                    "text": (sh.text_frame.text[:60] if sh.has_text_frame else "")})


def main(src, dst):
    p = Presentation(src)
    data = {"unit": "inch", "canvas": [round(p.slide_width / E, 3), round(p.slide_height / E, 3)], "pages": {}}
    stats = {"dups": 0}
    for i, s in enumerate(p.slides, 1):
        els = []; seen = set()
        for z, sh in enumerate(s.shapes, 1):
            walk([sh], els, i, z, seen, stats)
        data["pages"][str(i)] = els
    json.dump(data, open(dst, "w", encoding="utf8"), ensure_ascii=False, indent=1)
    total = sum(len(v) for v in data["pages"].values())
    print(f"{len(data['pages'])} pages, {total} elements -> {dst}")
    if stats["dups"]:
        print(f"WARNING: {stats['dups']} 个基础 id 重复，已追加后缀保证唯一；请检查是否有同页同名形状")
    else:
        print("ids unique")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
