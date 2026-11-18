"""Build the Apple Books edition from the adjacent Markdown chapters (Python 3)."""
from datetime import datetime, timezone
from html import escape
from pathlib import Path
import re
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "大问题·初读缩写版.epub"
TITLE = "大问题：简明哲学导论 · 初读缩写版"
EDITION_ID = "urn:uuid:cac4c048-495a-4e18-9867-f86ba7e60812"
SOURCE = "底本为罗伯特·所罗门著、张卜天译《大问题：简明哲学导论》，广西师范大学出版社，ISBN 978-7-5633-4523-6。"
NOTE = "供第一次读本书时使用。依中译本次序编排，保留部分译文原段、对话和论证，将其余段落缩写、串联。各章首尾穿插编者的提问。原书中的第一人称一般指所罗门，引文中的第一人称属于相应的说话者。"
CSS = """body{line-height:1.65;margin:4%;font-family:serif}
h1,h2,h3{line-height:1.35;page-break-after:avoid}
h1{font-size:1.55em;margin:1em 0}h2{font-size:1.25em;margin:1.5em 0 .55em}
h3{font-size:1.08em;margin:1.1em 0 .45em}p{margin:.55em 0}
blockquote{margin:.8em .3em .8em 1em;padding-left:.75em;border-left:2px solid #8a938f}
nav li{margin:.45em 0}.cover{margin:0;text-align:center}.cover img{width:100%;max-height:95vh}"""
COVER = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 1350" width="900" height="1350">
<rect width="900" height="1350" fill="#163f44"/><path d="M82 122H818 M82 1147H818" stroke="#a2c9bb" stroke-width="3"/>
<g font-family="serif" fill="#faf4df"><text x="78" y="480" font-size="164">大问题</text>
<text x="84" y="589" font-size="58">简明哲学导论</text>
<text x="86" y="835" fill="#c4dbc5" font-size="43">初读缩写版</text>
<text x="84" y="1215" font-size="33">罗伯特·所罗门 著　张卜天 译</text></g></svg>"""


def page(title, body):
    return f'''<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" lang="zh-CN" xml:lang="zh-CN"><head><title>{escape(title)}</title><link rel="stylesheet" href="book.css" type="text/css"/></head><body>{body}</body></html>'''


def chapter(path):
    parts = path.read_text(encoding="utf-8").strip().split("\n\n")
    title = parts[0].removeprefix("# ")
    elements = []
    sections = []
    for part in parts:
        heading = re.fullmatch(r"(#{1,3}) (.+)", part)
        if heading:
            level = len(heading[1])
            anchor = f"s{len(elements)}"
            elements.append(f'<h{level} id="{anchor}">{escape(heading[2])}</h{level}>')
            if level == 2:
                sections.append((anchor, heading[2]))
        elif part.startswith("> "):
            elements.append(f"<blockquote><p>{escape(part[2:])}</p></blockquote>")
        else:
            elements.append(f"<p>{escape(part)}</p>")
    return title, page(title, "\n".join(elements)), sections


def build():
    files = [ROOT / f"{n:02}.md" for n in range(12)] + [ROOT / f"{n}.md" for n in "ABC"]
    content = {f"ch-{path.stem}.xhtml": chapter(path) for path in files}
    items = []
    order = []
    nav = []
    for i, (name, (title, _, sections)) in enumerate(content.items()):
        items.append(f'<item id="c{i}" href="{name}" media-type="application/xhtml+xml"/>')
        order.append(f'<itemref idref="c{i}"/>')
        children = "".join(f'<li><a href="{name}#{anchor}">{escape(label)}</a></li>' for anchor, label in sections)
        sublist = f"<ol>{children}</ol>" if children else ""
        nav.append(f'<li><a href="{name}">{escape(title)}</a>{sublist}</li>')
    modified = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    package = f'''<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="book">
<metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:identifier id="book">{EDITION_ID}</dc:identifier><dc:title>{TITLE}</dc:title><dc:language>zh-CN</dc:language><dc:creator>罗伯特·所罗门</dc:creator><dc:contributor>张卜天（底本译者）</dc:contributor><dc:description>{NOTE}</dc:description><meta property="dcterms:modified">{modified}</meta></metadata>
<manifest><item id="cover-image" href="cover.svg" media-type="image/svg+xml" properties="cover-image"/><item id="cover" href="cover.xhtml" media-type="application/xhtml+xml"/><item id="intro" href="intro.xhtml" media-type="application/xhtml+xml"/><item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/><item id="css" href="book.css" media-type="text/css"/>{''.join(items)}</manifest>
<spine><itemref idref="cover"/><itemref idref="intro"/><itemref idref="nav"/>{''.join(order)}</spine></package>'''
    pending = OUTPUT.with_suffix(".epub.tmp")
    with ZipFile(pending, "w", ZIP_DEFLATED) as book:
        book.writestr("mimetype", "application/epub+zip", ZIP_STORED)
        book.writestr("META-INF/container.xml", '<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container" version="1.0"><rootfiles><rootfile full-path="book/package.opf" media-type="application/oebps-package+xml"/></rootfiles></container>')
        book.writestr("book/package.opf", package)
        book.writestr("book/book.css", CSS)
        book.writestr("book/cover.svg", COVER)
        book.writestr("book/cover.xhtml", page(TITLE, '<div class="cover"><img src="cover.svg" alt="大问题：简明哲学导论，初读缩写版"/></div>'))
        book.writestr("book/intro.xhtml", page("版本说明", f"<h1>{TITLE}</h1><p>{SOURCE}</p><p>{NOTE}</p>"))
        book.writestr("book/nav.xhtml", page("目录", '<nav epub:type="toc"><h1>目录</h1><ol>' + "".join(nav) + "</ol></nav>"))
        for name, (_, html, _) in content.items():
            book.writestr(f"book/{name}", html)
    pending.replace(OUTPUT)


if __name__ == "__main__":
    build()
