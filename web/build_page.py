# -*- coding: utf-8 -*-
"""대본·연습 페이지 생성: web/index.html, web/대본.docx, web/대본_인쇄용.pdf

usage: build_page.py <프로젝트 폴더> [--no-pdf]
입력: project.json(제목·장면·배우·배역), lines.json(대사·시각·화자)
web/ 에 영상 4개를 먼저 넣어 두면 파일 해시가 ?v= 로 붙는다(없으면 0):
  video_stream.mp4 / video_stream_mne.mp4   원본 음성 / 대사 제거, 재생용
  video_hq.mp4 / video_hq_mne.mp4           같은 것의 고화질, 큰 화면과 내려받기용
두 음성은 영상에 각각 합쳐 넣는다. 영상과 음성을 따로 재생하면 조금씩 어긋난다.
"""
import hashlib, html, io, json, os, re, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(sys.argv[1])
NO_PDF = "--no-pdf" in sys.argv
OUT, TMP = "web", tempfile.mkdtemp()
os.makedirs(OUT, exist_ok=True)


def load(p):
    return json.load(io.open(p, encoding="utf-8"))


PRJ, lines = load("project.json"), load("lines.json")
TITLE, SUBTITLE, duration = PRJ["title"], PRJ["subtitle"], PRJ["duration_s"]
ACTORS = PRJ["actors"]                          # {"여자 1": ["배역", ...]}
ALIAS = PRJ.get("alias", {})                    # {"배역(독백)": "배역"}
GROUP = PRJ.get("group", {})                    # 여럿이 같이 하는 줄: {"아이들": "다 같이"} (배우 버튼 없음)
actor_of = {r: a for a, rs in ACTORS.items() for r in rs}


def base(role):
    return ALIAS.get(role, role)


def scene_of(t):
    return max(1, sum(1 for s in PRJ["scenes"] if s["t"] <= t + .001))


for a, b in zip(lines, lines[1:]):
    assert a["t"] <= b["t"], "시각 순서가 어긋남: %s" % b["no"]
for i, s in enumerate(PRJ["scenes"][1:], 2):   # 장면은 대사가 없는 곳에서만 나눈다
    cut = [x["no"] for x in lines if x["t"] < s["t"] < x["e"]]
    assert not cut, "장면 %d의 시작이 대사 %s 중간" % (i, cut)
rows = [{"no": x["no"], "t": x["t"], "e": x["e"], "kind": x.get("kind", "line"), "role": x["spk"],
         "actor": actor_of.get(base(x["spk"]), GROUP.get(x["spk"], "")) if x.get("kind", "line") == "line" else "",
         "ko": x["ko"], "en": x.get("src", ""), "sep": False, "clip": scene_of(x["t"])} for x in lines]
unassigned = sorted({r["role"] for r in rows if r["kind"] == "line" and not r["actor"]})
if unassigned:
    sys.exit("배우가 정해지지 않은 배역: %s" % unassigned)

# 따로 녹음: 같은 배우의 서로 다른 배역이 같은 장면에서 가까이 붙어 나오는 줄
for i, r in enumerate(rows):
    if r["kind"] != "line":
        continue
    for j in range(max(0, i - 3), min(len(rows), i + 4)):
        o = rows[j]
        if j != i and o["kind"] == "line" and o["actor"] == r["actor"] and r["role"] not in GROUP and base(o["role"]) != base(r["role"]) \
                and o["clip"] == r["clip"] and abs(o["t"] - r["t"]) < 12:
            r["sep"] = True

SC = [dict(s) for s in PRJ["scenes"]]
for i, s in enumerate(SC, 1):
    s["e"] = SC[i]["t"] if i < len(SC) else duration
    who = {}
    for x in rows:
        if x["clip"] == i and x["kind"] == "line":
            k = (base(x["role"]), x["actor"])
            who[k] = who.get(k, 0) + 1
    s["who"] = [{"role": a, "actor": b, "n": n} for (a, b), n in sorted(who.items(), key=lambda z: -z[1])]


def scene_text(i):
    s = SC[i - 1]
    return "장면 %d. %s" % (i, s["title"]), "%s~%s · %s" % (tc(s["t"]), tc(s["e"]), ", ".join("%s(%s) %d줄" % (w["role"], w["actor"], w["n"]) for w in s["who"]))


n_lines = sum(1 for r in rows if r["kind"] == "line")
counts, secs = {}, {}
for r in rows:
    if r["kind"] == "line":
        counts[r["actor"]] = counts.get(r["actor"], 0) + 1
        secs[r["actor"]] = secs.get(r["actor"], 0) + (r["e"] - r["t"])
role_counts = {}
for r in rows:
    if r["kind"] == "line":
        role_counts[base(r["role"])] = role_counts.get(base(r["role"]), 0) + 1
RUN = "%d분 %02d초" % (duration // 60, duration % 60)


def tc(s):
    return "%02d:%02d" % (s // 60, s % 60)


def ver(fn):
    p = os.path.join(OUT, fn)
    if not os.path.exists(p):
        return "0"
    h = hashlib.sha1()
    with open(p, "rb") as f:
        h.update(f.read(4 << 20))
        h.update(str(os.path.getsize(p)).encode())
    return h.hexdigest()[:10]


# ---------- docx ----------
def make_docx():
    from docx import Document
    from docx.shared import Pt, Mm, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml.ns import qn

    def kfont(run, size=11, bold=False, color=None):
        run.font.name = "맑은 고딕"
        run.font.size = Pt(size)
        run.bold = bold
        if color:
            run.font.color.rgb = color
        run._element.rPr.rFonts.set(qn("w:eastAsia"), "맑은 고딕")

    doc = Document()
    sec = doc.sections[0]                        # python-docx 기본은 Letter이므로 A4를 명시
    sec.page_width, sec.page_height = Mm(210), Mm(297)
    sec.top_margin = sec.bottom_margin = Mm(20)
    sec.left_margin = sec.right_margin = Mm(22)
    st = doc.styles["Normal"]
    st.font.name = "맑은 고딕"
    st.font.size = Pt(11)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), "맑은 고딕")
    st.paragraph_format.space_after = Pt(0)
    st.paragraph_format.line_spacing = 1.4

    def para(before=0, after=0, align=None):
        p = doc.add_paragraph()
        p.paragraph_format.space_before, p.paragraph_format.space_after = Pt(before), Pt(after)
        if align is not None:
            p.alignment = align
        return p

    GREY = RGBColor(0x66, 0x66, 0x66)
    kfont(para(0, 6, WD_ALIGN_PARAGRAPH.CENTER).add_run(TITLE), size=16, bold=True)
    kfont(para(0, 10, WD_ALIGN_PARAGRAPH.CENTER).add_run(
        "%s · 러닝타임 %s · 대사 %d줄" % (SUBTITLE, RUN, n_lines)), size=9.5, color=GREY)
    for a, rs in ACTORS.items():
        p = para(0, 2)
        kfont(p.add_run("%s(          ): " % a), bold=True)
        kfont(p.add_run(", ".join(rs)))
        kfont(p.add_run("   %d줄" % counts.get(a, 0)), size=9, color=GREY)
    if GROUP:
        kfont(para(0, 2).add_run("%s: 여럿이 같이 내는 소리입니다." % ", ".join(GROUP)), size=9.5, color=GREY)
    kfont(para(6, 14).add_run("타임코드는 편집본 기준입니다. 녹음을 끊거나 역할을 바꿀 때는 장면 사이에서 바꿉니다. "
                              "(독백)은 입이 보이지 않는 속마음 대사입니다."), size=9.5, color=GREY)
    scene, prev = 0, None
    for r in rows:
        if prev is None or r["clip"] != prev_clip:
            scene += 1
            p = para(14 if prev is not None else 0, 6)
            st_, sm_ = scene_text(scene)
            p.paragraph_format.keep_with_next = True
            kfont(p.add_run("[%s]" % st_), size=11.5, bold=True)
            kfont(p.add_run("\n" + sm_), size=9, color=RGBColor(0x88, 0x88, 0x88))
        p = para(0, 7)
        cap = r["kind"] != "line"
        kfont(p.add_run(("화면" if cap else r["role"]) + ": "), bold=not cap, color=GREY if cap else None)
        kfont(p.add_run(r["ko"]), color=GREY if cap else None)
        if r["sep"]:
            kfont(p.add_run("  [따로 녹음]"), size=8.5, color=GREY)
        prev, prev_clip = r["e"], r["clip"]
    doc.save(os.path.join(OUT, "대본.docx"))
    return scene


# ---------- pdf ----------
PAPER = """<!doctype html><html lang="ko"><head><meta charset="utf-8">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;700&display=swap">
<style>
@page{ size:A4; margin:15mm 14mm 16mm; }
*{box-sizing:border-box}
body{margin:0;font-family:"Noto Sans KR","Malgun Gothic",sans-serif;color:#000;
     font-size:10.5pt;line-height:1.5;-webkit-print-color-adjust:exact;print-color-adjust:exact}
.cover{border-bottom:2pt solid #000;padding-bottom:5mm;margin-bottom:6mm}
.cover h1{font-size:19pt;font-weight:700;margin:0 0 2mm;letter-spacing:-.02em}
.cover .meta{font-size:9.5pt;color:#333;margin:0 0 4mm}
.cast{display:flex;gap:8mm;flex-wrap:wrap;align-items:flex-start}
.cast table{border-collapse:collapse;font-size:9.5pt}
.cast td{padding:.6mm 4mm .6mm 0;vertical-align:top}
.cast td.a{font-weight:700;white-space:nowrap}
.cast td.num{text-align:right;color:#555;padding-right:0;white-space:nowrap}
.cast .sign{font-size:9.5pt;color:#333}
.cast .sign div{border-bottom:.6pt solid #666;width:46mm;margin-top:7mm;padding-bottom:1mm}
.ln{display:grid;grid-template-columns:5.5mm 11mm 25mm 1fr;gap:0 2.5mm;
    align-items:start;padding:1.6mm 0;border-bottom:.3pt solid #d8d8d8;
    break-inside:avoid;page-break-inside:avoid}
.box{width:3.4mm;height:3.4mm;border:.7pt solid #444;border-radius:.5pt;margin-top:1.1mm}
.tc{font-size:8pt;color:#777;padding-top:.9mm;font-variant-numeric:tabular-nums}
.who{font-size:9pt;font-weight:700;padding-top:.5mm;border-left:1.6pt solid #000;padding-left:2mm;word-break:keep-all}
.who small{display:block;font-weight:400;color:#666;font-size:7.5pt}
.tx{font-size:11pt;line-height:1.45;word-break:keep-all}
.tx em{font-style:normal;font-size:7.5pt;border:.5pt solid #000;border-radius:1pt;padding:0 1.2mm;margin-left:2mm;white-space:nowrap}
.ln.sys .who{font-weight:500;color:#666;border-left-color:#aaa}
.ln.sys .tx{color:#555;font-size:10pt}
.sc{margin:6mm 0 1mm;padding:1.8mm 2.5mm;background:#eee;border-left:2.4pt solid #000;break-after:avoid;break-inside:avoid}
.sc b{font-size:11pt;margin-right:3mm}.sc span{font-size:8.5pt;color:#444}
.gap{margin:3mm 0 2mm;border-top:.8pt dashed #999;position:relative;height:0;break-after:avoid}
.gap span{position:absolute;top:-1.8mm;left:16.5mm;background:#fff;padding:0 2mm;font-size:7.5pt;color:#888;letter-spacing:.06em}
.foot{margin-top:6mm;padding-top:3mm;border-top:.6pt solid #999;font-size:8.5pt;color:#666;word-break:keep-all}
</style></head><body>
<div class="cover">
  <h1>%TITLE%</h1>
  <p class="meta">%META%</p>
  <div class="cast"><table>%CAST%</table>
    <div class="sign">담당 배역<div></div>이름<div></div></div>
  </div>
</div>
%BODY%
<p class="foot">타임코드는 편집본 기준입니다. 왼쪽 네모는 녹음을 마친 대사에 표시하세요. 녹음을 끊거나 역할을 바꿀 때는 장면 사이에서 바꾸세요.</p>
</body></html>"""


def make_pdf():
    from playwright.sync_api import sync_playwright
    body, prev, prev_clip = [], None, None
    for r in rows:
        if r["clip"] != prev_clip:
            body.append('<div class="sc"><b>%s</b><span>%s</span></div>' % tuple(html.escape(z) for z in scene_text(r["clip"])))
        cap = r["kind"] != "line"
        body.append('<div class="ln %s"><span class="box"></span><span class="tc">%s</span><span class="who">%s<small>%s</small></span>'
                    '<span class="tx">%s%s</span></div>' % ("sys" if cap else "", tc(r["t"]), html.escape("화면" if cap else r["role"]),
                                                            html.escape(r["actor"]), html.escape(r["ko"]), "<em>따로 녹음</em>" if r["sep"] else ""))
        prev, prev_clip = r["e"], r["clip"]
    cast_rows = "".join('<tr><td class="a">%s</td><td>%s</td><td class="num">%d줄</td></tr>' % (a, html.escape(", ".join(rs)), counts.get(a, 0))
                        for a, rs in ACTORS.items())
    doc = (PAPER.replace("%TITLE%", TITLE).replace("%META%", "%s · 러닝타임 %s · 대사 %d줄" % (SUBTITLE, RUN, n_lines))
           .replace("%CAST%", cast_rows).replace("%BODY%", "\n".join(body)))
    tmp = os.path.join(TMP, "paper.html")
    io.open(tmp, "w", encoding="utf-8").write(doc)
    out = os.path.join(TMP, "paper.pdf")
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page()
        pg.goto("file:///" + tmp.replace("\\", "/"))
        pg.wait_for_timeout(2500)
        pg.pdf(path=out, format="A4", print_background=True, display_header_footer=True,
               header_template='<div style="font-size:7pt;color:#888;width:100%%;padding:0 14mm;font-family:sans-serif;">%s</div>' % TITLE,
               footer_template='<div style="font-size:7.5pt;color:#888;width:100%;text-align:center;font-family:sans-serif;">'
                               '<span class="pageNumber"></span> / <span class="totalPages"></span></div>',
               margin={"top": "16mm", "bottom": "16mm", "left": "14mm", "right": "14mm"})
        b.close()
    io.open(os.path.join(OUT, "대본_인쇄용.pdf"), "wb").write(io.open(out, "rb").read())


# ---------- index.html ----------
PALETTE = ["--f1", "--m1", "--m2", "--m3", "--x5", "--x6", "--x7", "--x8"]


def make_page():
    js = lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    data = {"duration_s": duration, "scenes": SC, "actors": ACTORS,
            "rows": [{"t": r["t"], "kind": r["kind"], "role": r["role"], "actor": r["actor"], "ko": r["ko"], "en": r["en"], "sep": r["sep"], "sc": r["clip"]} for r in rows]}
    put = {"DATA": js(data), "GROUPS": js({v: 1 for v in GROUP.values()}), "COLORS": js(dict(zip(ACTORS, PALETTE))), "STORE_KEY": html.escape(PRJ["store_key"]),
           "TITLE": html.escape(TITLE), "SUBTITLE": html.escape(SUBTITLE), "ACTORS": str(len(ACTORS)), "HINT": html.escape(PRJ.get("hint", ""))}
    s = io.open(os.path.join(HERE, "page_template.html"), encoding="utf-8").read()
    s = re.sub(r"\{\{(V:)?([^{}]+)\}\}", lambda m: "%s?v=%s" % (m[2], ver(m[2])) if m[1] else put[m[2]], s)
    io.open(os.path.join(OUT, "index.html"), "w", encoding="utf-8", newline="\n").write(s)


if len(ACTORS) > len(PALETTE):
    sys.exit("배우 색은 %d명까지" % len(PALETTE))
make_docx()
if not NO_PDF:
    make_pdf()
make_page()                     # 문서 해시를 붙이므로 마지막에 쓴다
print("대사 %d줄, 장면 %d, 러닝타임 %s" % (n_lines, len(SC), RUN))
for a, rs in ACTORS.items():
    print("  %s: %d줄 %.0f초 | %s" % (a, counts.get(a, 0), secs.get(a, 0), ", ".join("%s %d" % (x, role_counts.get(x, 0)) for x in rs)))
