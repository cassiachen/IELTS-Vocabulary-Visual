# -*- coding: utf-8 -*-
"""
整合词群.py —— 把各 ChapterNN-*/ 下的独立词群 HTML 合并进 index.html。

用法：
  python 工具/整合词群.py

行为：
  1. 从 index.html 数据区读取 22 章的章名、英文主题、原书起页与词群总数。
  2. 扫描 SITE 下所有 ChapterNN-*/词群NN-*.html。
  3. 提取每个词群的主题、SVG 场景、词条数据与页码，按章号与词群号排序。
  4. 重建 index.html 的「章节与词群数据区」，页面框架与交互脚本保持不变。
  5. 没有词群文件的章保留空 groups，页面显示待制作占位。

新增词群后只需重跑本脚本，index.html 会自动包含它。
也可直接在 index.html 数据区手动追加对象，字段结构见数据区顶部注释。
"""
import re, os, json, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.abspath(os.path.join(ROOT, ".."))
INDEX = os.path.join(SITE, "index.html")

# Chapter 1 词群 1 为最初六节版式，主题信息在此补齐；其余词群从独立 HTML 提取
META1 = ("002", "地球圈层与坐标", "Earth's Spheres and Coordinates",
         "以地球剖面为主线，把大气圈、水圈、岩石圈与地球内部结构放在同一张图里；局部放大大气中的气体分子，并在地表标出经纬度、地平线、海拔与自然灾害。")


def extract(path, chapter):
    s = open(path, encoding="utf-8").read()
    m = re.search(r'<small>([^<]*?)</small>', s)
    head = m.group(1) if m else ""
    hm = re.search(r'词群\s*(\d+)\s*·\s*([^（]+)（原书\s*p\.(\d+)）', head)
    if not hm:
        raise ValueError("页眉未找到词群号与页码：" + head[:80])
    n = int(hm.group(1))
    page = hm.group(3)
    title = hm.group(2).strip()

    svg = re.search(r'(<svg id="scene".*?</svg>)', s, re.S).group(1)
    d = re.search(r'const D=(\[.*?\n\]);', s, re.S).group(1)

    if chapter == 1 and n == 1:
        en, p = META1[2], META1[3]
        goals = re.findall(r'<div class="goal"><b>(.*?)</b><span[^>]*>(.*?)</span></div>', s, re.S)
        foot = ("点击任一英文标签查看音标、释义、场景位置、搭配、语义关联与雅思例句。"
                "地球剖面展示圈层与内部结构，放大的气体框与地表坐标一一对应。")
    else:
        en = re.search(r'<div class="en">([^<]*)</div>', s).group(1)
        p = re.search(r'<h1>[^<]*</h1>\s*<p>(.*?)</p>', s, re.S).group(1).strip()
        goals = re.findall(r'<div class="goal"><b>(.*?)</b><span[^>]*>(.*?)</span></div>', s, re.S)
        fm = re.search(r'<div class="scene-foot">(.*?)</div>', s, re.S)
        foot = fm.group(1).strip() if fm else ""

    return dict(n=n, page=page, title=title, en=en, p=p, goals=goals, foot=foot, svg=svg, D=d)


def read_chapters(s):
    """从 index.html 现有数据区读取章元数据，保持 22 章框架。"""
    pattern = re.compile(
        r'\{n:(\d+),title:("(?:[^"\\]|\\.)*"),en:("(?:[^"\\]|\\.)*"),page:("(?:[^"\\]|\\.)*")'
        r'(?:,total:(\d+))?,groups:\[')
    out = []
    for m in pattern.finditer(s):
        out.append(dict(n=int(m.group(1)), title=json.loads(m.group(2)),
                        en=json.loads(m.group(3)), page=json.loads(m.group(4)),
                        total=int(m.group(5)) if m.group(5) else None))
    return out


def build_data(chapters, groups_by_chapter):
    out = "const C=[\n"
    for c in chapters:
        out += "{n:%d,title:%s,en:%s,page:%s" % (
            c["n"], json.dumps(c["title"], ensure_ascii=False),
            json.dumps(c["en"], ensure_ascii=False), json.dumps(c["page"], ensure_ascii=False))
        if c["total"]:
            out += ",total:%d" % c["total"]
        out += ",groups:[\n"
        for g in groups_by_chapter.get(c["n"], []):
            out += "{\n"
            out += "n:%d,page:%s,title:%s,en:%s,p:%s,\n" % (
                g["n"], json.dumps(g["page"], ensure_ascii=False),
                json.dumps(g["title"], ensure_ascii=False),
                json.dumps(g["en"], ensure_ascii=False),
                json.dumps(g["p"], ensure_ascii=False))
            out += "goals:%s,\n" % json.dumps(g["goals"], ensure_ascii=False)
            out += "foot:%s,\n" % json.dumps(g["foot"], ensure_ascii=False)
            out += "svg:%s,\n" % json.dumps(g["svg"], ensure_ascii=False)
            out += "D:%s\n" % g["D"]
            out += "},\n"
        out += "]},\n"
    return out + "];\n"


def main():
    if not os.path.exists(INDEX):
        print("找不到 index.html:", INDEX); sys.exit(1)
    s = open(INDEX, encoding="utf-8").read()
    chapters = read_chapters(s)
    if len(chapters) != 22:
        print("章元数据读取异常，期望 22 章，实际 %d 章" % len(chapters)); sys.exit(1)

    groups_by_chapter = {}
    for name in sorted(os.listdir(SITE)):
        cm = re.match(r"Chapter(\d+)-", name)
        if not cm:
            continue
        ch = int(cm.group(1))
        folder = os.path.join(SITE, name)
        if not os.path.isdir(folder):
            continue
        groups = []
        for fname in sorted(os.listdir(folder)):
            if re.match(r"词群\d{2}-.*\.html$", fname):
                try:
                    groups.append(extract(os.path.join(folder, fname), ch))
                except Exception as e:
                    print("跳过 %s：%s" % (fname, e))
        groups.sort(key=lambda g: g["n"])
        seen, uniq = set(), []
        for g in groups:
            if g["n"] not in seen:
                seen.add(g["n"]); uniq.append(g)
        if uniq:
            groups_by_chapter[ch] = uniq

    marker = "/* ============================================================\n   章节与词群数据区"
    if marker not in s:
        print("index.html 缺少数据区标记，无法安全替换"); sys.exit(1)
    start = s.index(marker)
    arr_start = s.index("const C=[", start)
    arr_end = s.index("\n];", arr_start) + 3
    s2 = s[:arr_start] + build_data(chapters, groups_by_chapter) + s[arr_end:]
    open(INDEX, "w", encoding="utf-8").write(s2)

    total_groups = sum(len(v) for v in groups_by_chapter.values())
    words = sum(len(re.findall(r'\{w:"', g["D"])) for v in groups_by_chapter.values() for g in v)
    print("已整合 %d 章，%d 个词群，%d 个词条 → %s" % (len(chapters), total_groups, words, INDEX))
    for ch in sorted(groups_by_chapter):
        print("  Chapter %d：词群 %s" % (ch, ", ".join(str(g["n"]) for g in groups_by_chapter[ch])))


if __name__ == "__main__":
    main()
