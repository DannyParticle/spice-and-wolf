#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build the reading-site content from the simplified EPUB set.

Inputs (default, override with env vars):
  EPUB_SRC  = D:\\Downloads\\狼辛\\01_简体中文版      (39 epubs)
  TXT_SRC   = D:\\Downloads\\狼辛\\01_简体中文版      (two full-text txt files)

Outputs (inside the repo):
  src/content/docs/<series>/<slug>.md       one page per volume (with frontmatter)
  public/images/novels/<series>/<slug>/*.webp   illustrations extracted from EPUBs
  public/epubs/...                          EPUB copies for download
  public/downloads/...                      full-text TXT copies
  src/content/docs/download.md              generated download page
"""
import os, re, io, shutil, zipfile, posixpath, html, urllib.parse
from pathlib import Path
from lxml import etree
from PIL import Image, ImageOps

REPO = Path(__file__).resolve().parent.parent
BASE = os.environ.get("SITE_BASE", "/spice-and-wolf").rstrip("/")
SRC = Path(os.environ.get("EPUB_SRC", REPO.parent / "01_简体中文版"))
DOCS = REPO / "src" / "content" / "docs"
IMGROOT = REPO / "public" / "images" / "novels"
EPUBOUT = REPO / "public" / "epubs"
DLOUT = REPO / "public" / "downloads"
XHTML = "{http://www.w3.org/1999/xhtml}"
XLINK_HREF = "{http://www.w3.org/1999/xlink}href"

CN = "零一二三四五六七八九十"
def cn_num(n: int) -> str:
    if n == 10: return "十"
    if n < 10: return CN[n]
    if n < 20: return "十" + CN[n - 10]
    tens, ones = divmod(n, 10)
    return CN[tens] + "十" + (CN[ones] if ones else "")

SERIES_META = {
    "spice-and-wolf": {"label": "狼与香辛料", "epub_prefix": "spice-and-wolf"},
    "wolf-and-parchment": {"label": "狼与羊皮纸（新说）", "epub_prefix": "wolf-and-parchment"},
}

def local(tag):
    if not isinstance(tag, str):
        return ""
    try:
        return etree.QName(tag).localname
    except Exception:
        return ""

def has_cjk(s: str) -> bool:
    return bool(re.search(r"[\u4e00-\u9fff]", s or ""))

def norm_title(s: str) -> str:
    return re.sub(r"\s+", "", s or "")

# ---------- markdown escaping ----------
def esc(t: str) -> str:
    t = t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    t = re.sub(r"([\\`*_\[\]])", r"\\\1", t)
    return t

def image_md_of(el, ctx):
    tag = local(el.tag)
    if tag == "img":
        url = ctx["img"](el.get("src") or "")
    elif tag == "image":
        url = ctx["img"](el.get(XLINK_HREF) or el.get("href") or "")
    else:
        return ""
    if not url:
        return ""
    return ctx["image_md"](url, el.get("alt") or "")

def inline(el, ctx, images=True) -> str:
    out = []
    if el.text:
        out.append(esc(re.sub(r"\s+", " ", el.text)))
    for ch in el:
        tag = local(ch.tag)
        if tag in ("img", "image"):
            if images:
                out.append(image_md_of(ch, ctx))
        elif tag == "br":
            out.append("\n")
        elif tag in ("em", "i"):
            out.append("*" + inline(ch, ctx, images).strip() + "*")
        elif tag in ("strong", "b"):
            out.append("**" + inline(ch, ctx, images).strip() + "**")
        elif tag == "code":
            out.append("`" + "".join(ch.itertext()).replace("`", "") + "`")
        elif tag == "a":
            out.append(inline(ch, ctx, images))
        elif tag in ("script", "style"):
            pass
        else:
            out.append(inline(ch, ctx, images))
        if ch.tail:
            out.append(esc(re.sub(r"\s+", " ", ch.tail)))
    return "".join(out)

def clean_block(s: str) -> str:
    s = re.sub(r"[ \t]+", " ", s)
    s = re.sub(r" *\n *", "\n", s)
    s = re.sub(r"\n{3,}", "\n\n", s)
    s = s.strip("\n ")
    if not s:
        return ""
    if re.match(r"^(#{1,6}\s|[-+*]\s|\d+\.\s|>|={3,}|-{3,})", s):
        s = "\\" + s
    return s

def clean_text(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()

def is_book_title(text: str, meta_title: str) -> bool:
    t = norm_title(text)
    if not t:
        return False
    if t == norm_title(meta_title):
        return True
    if re.fullmatch(r"狼与(?:香辛料|辛香料)\s*[0-9Ⅰ-Ⅿ]+", t.replace(" ", "")):
        return True
    if re.fullmatch(r"(?:新说)?狼与(?:香辛料|辛香料)(?:新说)?狼与羊皮纸\s*\d+", t.replace(" ", "")):
        return True
    if re.fullmatch(r"(?:新说)?狼与羊皮纸\s*\d+", t.replace(" ", "")):
        return True
    if re.fullmatch(r"狼与(?:香辛料|辛香料)[Ⅰ-Ⅿ0-9]+SpringLog[Ⅰ-Ⅿ0-9]+", t.replace(" ", "")):
        return True
    if "SpringLog" in t.replace(" ", "") and not has_cjk(re.sub(r"(?:新说|狼与香辛料|狼与辛香料|SpringLog)", "", t)):
        return True
    return False

CONTAINERS = ("div", "section", "article", "main", "header", "footer", "figure", "blockquote", "body", "center")

def blocks(el, ctx):
    out = []
    def add_text(txt):
        if txt and txt.strip():
            c = clean_block(esc(re.sub(r"\s+", " ", txt)))
            if c:
                out.append(c)

    add_text(el.text)
    for ch in el:
        tag = local(ch.tag)
        if tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            t = clean_text(inline(ch, ctx, images=False))
            if t and not is_book_title(t, ctx["meta_title"]):
                out.append("## " + t)
                ctx["kept_heading"] = True
            for im in ch.iter():
                if local(im.tag) in ("img", "image"):
                    c = clean_block(image_md_of(im, ctx))
                    if c:
                        out.append(c)
        elif tag == "p":
            if (ch.get("id") or "").startswith("toc_"):
                t = clean_text(inline(ch, ctx, images=False))
                if t:
                    out.append("## " + t)
                    ctx["kept_heading"] = True
                for im in ch.iter():
                    if local(im.tag) in ("img", "image"):
                        c = clean_block(image_md_of(im, ctx))
                        if c:
                            out.append(c)
            else:
                c = clean_block(inline(ch, ctx))
                if c:
                    out.append(c)
        elif tag in ("ul", "ol"):
            for li in ch:
                if local(li.tag) == "li":
                    t = clean_text(inline(li, ctx))
                    if t:
                        out.append("- " + t)
        elif tag == "table":
            for tr in ch.iter():
                if local(tr.tag) == "tr":
                    cells = [clean_text(inline(td, ctx)) for td in tr if local(td.tag) in ("td", "th")]
                    if any(cells):
                        out.append(clean_block(" | ".join(c for c in cells if c)))
        elif tag in ("img", "image"):
            c = clean_block(image_md_of(ch, ctx))
            if c:
                out.append(c)
        elif tag in CONTAINERS or tag not in ("a", "span", "b", "strong", "i", "em", "small", "big", "u", "s", "sub", "sup", "br", "ruby", "rt", "rp"):
            out.extend(blocks(ch, ctx))
        else:
            c = clean_block(inline(ch, ctx))
            if c:
                out.append(c)
        add_text(ch.tail)
    return out

def read_opf(z):
    opf_name = None
    for n in z.namelist():
        if n.lower().endswith(".opf"):
            opf_name = n
            break
    root = etree.fromstring(z.read(opf_name))
    ns = {"opf": "http://www.idpf.org/2007/opf", "dc": "http://purl.org/dc/elements/1.1/"}
    base = posixpath.dirname(opf_name)
    manifest = {}
    for it in root.findall(".//opf:item", ns):
        href = it.get("href")
        if href:
            manifest[it.get("id")] = posixpath.normpath(posixpath.join(base, href))
    spine = []
    for ir in root.findall(".//opf:itemref", ns):
        href = manifest.get(ir.get("idref"))
        if href:
            spine.append(href)
    meta = {}
    for key in ("title", "creator", "language"):
        el = root.find(".//dc:" + key, ns)
        meta[key] = (el.text or "").strip() if el is not None else ""
    return spine, meta

def build_item(item):
    epub = item["epub"]
    series, slug = item["series"], item["slug"]
    outdir = IMGROOT / series / slug
    outdir.mkdir(parents=True, exist_ok=True)
    z = zipfile.ZipFile(epub)
    spine, meta = read_opf(z)
    title = item["title"]
    meta_title = meta.get("title") or title
    cache = {}

    def img(src):
        if not src or src.startswith("data:"):
            return None
        src = urllib.parse.unquote(src).replace("\\", "/")
        resolved = posixpath.normpath(posixpath.join(posixpath.dirname(item["_cur_doc"]), src))
        if resolved in cache:
            return cache[resolved]
        try:
            data = z.read(resolved)
        except KeyError:
            print("  ! missing image", epub.name, resolved)
            cache[resolved] = None
            return None
        try:
            im = Image.open(io.BytesIO(data))
            im = ImageOps.exif_transpose(im)
            if im.mode not in ("RGB", "RGBA"):
                im = im.convert("RGBA" if im.mode in ("P", "LA") else "RGB")
            if max(im.size) > 1600:
                im.thumbnail((1600, 1600), Image.LANCZOS)
            name = re.sub(r"[^\w.-]", "_", posixpath.basename(resolved)) + ".webp"
            out = outdir / name
            im.save(out, "WEBP", quality=82, method=6)
            url = f"{BASE}/images/novels/{series}/{slug}/{name}"
            cache[resolved] = url
            return url
        except Exception as e:
            print("  ! image error", epub.name, resolved, e)
            cache[resolved] = None
            return None

    def image_md(url, alt):
        alt = (alt or "").strip()
        if not has_cjk(alt):
            alt = title + " 插图"
        alt = alt.replace("[", "【").replace("]", "】").replace("\n", " ")
        return f"\n\n![{alt}]({url})\n\n"

    blocks_all = []
    for href in spine:
        item["_cur_doc"] = href
        try:
            s = z.read(href).decode("utf-8", "ignore")
        except KeyError:
            continue
        try:
            doc = etree.fromstring(s.encode("utf-8"), parser=etree.XMLParser(recover=True))
        except Exception:
            continue
        body = doc.find(XHTML + "body")
        if body is None:
            continue
        t_el = doc.find(XHTML + "head/" + XHTML + "title")
        head_title = clean_text(t_el.text or "") if t_el is not None else ""
        ctx = {"img": img, "image_md": image_md, "meta_title": meta_title, "kept_heading": False, "title": title}
        doc_blocks = blocks(body, ctx)
        plain_len = len(re.sub(r"\s+", "", "".join(body.itertext())))
        if (not ctx["kept_heading"]) and plain_len > 1500 and has_cjk(head_title) and not is_book_title(head_title, meta_title):
            doc_blocks.insert(0, "## " + head_title)
            ctx["kept_heading"] = True
        if doc_blocks:
            blocks_all.extend(doc_blocks)

    md_body = "\n\n".join(b for b in blocks_all if b.strip())
    fm = ["---", "title: " + yaml_str(title), "sidebar:", f"  order: {item['order']}",
          "description: " + yaml_str(item["desc"]), "editUrl: false", "---", ""]
    page = "\n".join(fm) + md_body + "\n"
    page_path = DOCS / item["doc_path"]
    page_path.parent.mkdir(parents=True, exist_ok=True)
    page_path.write_text(page, encoding="utf-8")
    return page_path, len(blocks_all), len(cache)

def write_sidebar(items):
    """Generate src/data/novels.mjs with the Starlight sidebar (main series at docs root,
    《狼与羊皮纸》under wolf-and-parchment/)."""
    def entry(it):
        slug = it["doc_path"][:-3]  # strip .md
        return '{ label: ' + js_str(it["title"]) + ', slug: ' + js_str(slug) + ' }'
    main = [it for it in items if it["series"] == "spice-and-wolf"]
    new = [it for it in items if it["series"] == "wolf-and-parchment"]
    main.sort(key=lambda i: i["order"])
    new.sort(key=lambda i: i["order"])
    lines = [
        "// 由 tools/build_content.py 生成，请勿手改（改了会被覆盖）",
        "// 侧边栏：主系列在 docs 根（URL /01/…），新说在 wolf-and-parchment/ 下",
        "export const novelSidebar = [",
        "  { label: '书架', link: '/' },",
        "  {",
        "    label: '狼与香辛料',",
        "    collapsed: false,",
        "    items: [",
    ]
    lines += ["      " + entry(it) + "," for it in main]
    lines += ["    ],", "  },", "  {", "    label: '狼与羊皮纸（新说）',", "    collapsed: true,", "    items: ["]
    lines += ["      " + entry(it) + "," for it in new]
    lines += ["    ],", "  },", "  { label: '下载 EPUB / TXT', link: '/download/' },",
              "  { label: '关于与说明', link: '/about/' },", "];", ""]
    p = REPO / "src" / "data" / "novels.mjs"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("\n".join(lines), encoding="utf-8")
    print("sidebar ->", p.relative_to(REPO))

def js_str(s: str) -> str:
    return "'" + s.replace("\\", "\\\\").replace("'", "\\'") + "'"

def yaml_str(s: str) -> str:
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'

def collect_items():
    items = []
    d = SRC / "狼与香辛料"
    for p in sorted(d.glob("*.epub")):
        stem = p.stem
        m = re.match(r"狼与香辛料\s+(\d+)(?:\s+(.*))?$", stem)
        sub = (m.group(2) or "").strip() if m else ""
        if m:
            n = int(m.group(1))
            title = f"第{cn_num(n)}卷" + (f" {sub}" if sub else "")
            items.append(dict(series="spice-and-wolf", slug=f"{n:02d}", title=title, order=n, epub=p,
                              epub_name=f"spice-and-wolf-{n:02d}.epub",
                              desc=f"《狼与香辛料》{title}（简体，EPUB 整理，插图原位）"))
        elif "番外篇" in stem:
            items.append(dict(series="spice-and-wolf", slug="fanwai", title="番外篇", order=25, epub=p,
                              epub_name="spice-and-wolf-fanwai.epub",
                              desc="《狼与香辛料》番外篇（7 篇短篇，简体）"))
        elif "短篇集" in stem:
            items.append(dict(series="spice-and-wolf", slug="short-stories", title="短篇集（短篇＋BD特典）", order=26, epub=p,
                              epub_name="spice-and-wolf-short-stories.epub",
                              desc="《狼与香辛料》网站短篇 13 篇 + BD 特典 5 篇（简体）"))
        elif "后日谈" in stem:
            items.append(dict(series="spice-and-wolf", slug="spring-log-fan", title="后日谈短篇 Spring Log（网译版）", order=27, epub=p,
                              epub_name="spice-and-wolf-spring-log-fan.epub",
                              desc="《狼与香辛料》后日谈短篇 Spring Log 23 篇（网译版，简体）"))
    d = SRC / "狼与羊皮纸(新说)"
    for p in sorted(d.glob("*.epub")):
        stem = p.stem
        m = re.match(r"狼与羊皮纸\(新说\)\s+(\d+)(?:\s+(.*))?$", stem)
        if not m:
            continue
        n = int(m.group(1))
        sub = (m.group(2) or "").strip()
        title = f"新说 第{cn_num(n)}卷" + (f" {sub}" if sub else "")
        items.append(dict(series="wolf-and-parchment", slug=f"{n:02d}", title=title, order=n, epub=p,
                          epub_name=f"wolf-and-parchment-{n:02d}.epub",
                          desc=f"《狼与羊皮纸（新说）》{title}（简体）"))
    for it in items:
        it["doc_path"] = (f"wolf-and-parchment/{it['slug']}.md" if it["series"] == "wolf-and-parchment"
                          else f"{it['slug']}.md")
    return items

def copy_assets(items):
    for item in items:
        dst = EPUBOUT / item["series"] / item["epub_name"]
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(item["epub"], dst)
    DLOUT.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(SRC / "狼与香辛料" / "狼与香辛料 网站版全文.txt", DLOUT / "spice-and-wolf-full-text.txt")
    shutil.copyfile(SRC / "狼与羊皮纸(新说)" / "狼与羊皮纸(新说) 网站版全文.txt", DLOUT / "wolf-and-parchment-full-text.txt")

def make_download_page(items):
    lines = ["---", 'title: "下载 EPUB / TXT"', 'description: "《狼与香辛料》《狼与羊皮纸（新说）》EPUB 与全文 TXT 下载"',
             "editUrl: false", "sidebar:", "  order: 100", "---", "",
             "本站阅读页由简体 EPUB 转换而来（插图按原书位置嵌入）。下面提供 EPUB 与 TXT 下载。", "",
             "## 全文 TXT（网站版译文）", "",
             f"- [《狼与香辛料》网站版全文（简体 TXT）]({BASE}/downloads/spice-and-wolf-full-text.txt) —— 1–24 卷 + 短篇 + 后日谈 + BD 特典",
             f"- [《狼与羊皮纸（新说）》网站版全文（简体 TXT）]({BASE}/downloads/wolf-and-parchment-full-text.txt) —— 1–12 卷", "",
             "> 注意：TXT 是文库网站版译文。网站的第 6–12、14、24 卷与台湾角川 EPUB 是**不同译本**；阅读页用的是 EPUB 文本（含插图），TXT 则保留了网站译文。", "",
             "## EPUB"]
    for series in ("spice-and-wolf", "wolf-and-parchment"):
        lines.append("")
        lines.append("### " + SERIES_META[series]["label"])
        lines.append("")
        for item in [i for i in items if i["series"] == series]:
            lines.append(f"- [{item['title']}]({BASE}/epubs/{series}/{item['epub_name']})")
    lines.append("")
    lines.append("## 说明")
    lines.append("")
    lines.append("- EPUB 里的插图/封面仍是原图（图片内的文字不转简体）；正文文字为简体。")
    lines.append("- 阅读页的插图取自 EPUB，位置与原书一致。")
    lines.append("- 本页面的 EPUB 均可下载后用任意 EPUB 阅读器打开。")
    p = DOCS / "download.md"
    p.write_text("\n".join(lines) + "\n", encoding="utf-8")

def main():
    items = collect_items()
    # clean previous generated novel pages (root *.md except handwritten ones, and the 新说 dir)
    for d in (DOCS / "spice-and-wolf", DOCS / "wolf-and-parchment"):
        if d.exists():
            shutil.rmtree(d)
    total_imgs = 0
    for it in items:
        page, nblocks, nimgs = build_item(it)
        total_imgs += nimgs
        print(f"OK {it['series']}/{it['slug']}  {it['title']}  blocks={nblocks} imgs={nimgs} -> {page.relative_to(REPO)}")
    write_sidebar(items)
    copy_assets(items)
    make_download_page(items)
    print("items", len(items), "images", total_imgs)
    # image total size
    tot = sum(p.stat().st_size for p in IMGROOT.rglob("*.webp"))
    print("webp total MB", round(tot / 1e6, 1))
    print("epub total MB", round(sum(p.stat().st_size for p in EPUBOUT.rglob('*.epub')) / 1e6, 1))

if __name__ == "__main__":
    main()
