#!/usr/bin/env python3
"""Build AI-리터러시-초급-요약노트.md and AI-리터러시-초급-교재.pdf.

Requires WeasyPrint and Noto CJK (fonts-noto-cjk):
  pip install weasyprint
  # Debian/Ubuntu: fonts-noto-cjk

The summary note copies sentences and tables from skills/*.md.
The PDF is A4 HTML rendered by WeasyPrint.
"""

from __future__ import annotations

import html
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"
SUMMARY = ROOT / "AI-리터러시-초급-요약노트.md"
CHEAT = ROOT / "AI-리터러시-초급-암기노트.md"
PDF = ROOT / "AI-리터러시-초급-교재.pdf"
COMBINED = None
COURSE_HEADER = "AI 리터러시 초급"
COVER_TITLE = "AI 리터러시 초급<br>시험 대비 교재"
COVER_SUB = "스킬 01~24<br>요약노트 · 강의와 문제 · 시험 직전 암기노트"
SUMMARY_TITLE = "# AI 리터러시 초급 요약노트"
SUMMARY_INTRO = (
    "총정리와 시험 직전 암기노트 사이의 복습용이다. "
    "스킬마다 핵심 개념, 강의의 틀(표), 숫자가 들어간 문장, 시험 함정을 한 장 분량으로 모았다. "
    "문장과 표는 각 `skills/` 파일에 있는 것만 옮겼다."
)
DOC_TITLE = "AI 리터러시 초급 교재"

FRAME_HINT = ("구분", "기준", "위험", "역할", "단계", "유형", "등급", "정보", "칸", "과업", "행동", "메모", "입력", "확인", "항목")
ANSWER_FIELDS = {
    "정답",
    "해설",
    "오답",
    "채점이 인정한 점",
    "채점이 인정한 요소",
    "요청문에 넣을 요소",
}
COLORS = ["#1e4d7b", "#0f6e6e", "#6b3f69", "#8a4b1f", "#2f4f3e", "#3d4a7a"]


def skill_paths():
    return sorted(SKILLS.glob("[0-9][0-9].md"))


def title_of(text: str) -> str:
    return text.splitlines()[0].lstrip("# ").strip()


def section_lines(text: str, heading: str) -> list[str]:
    lines = text.splitlines()
    out, on = [], False
    for ln in lines:
        if ln.startswith("## ") and heading in ln:
            on = True
            continue
        if on and ln.startswith("## "):
            break
        if on:
            out.append(ln)
    return out


def bullets(lines: list[str]) -> list[str]:
    return [ln[2:].strip() for ln in lines if ln.startswith("- ")]


def tables_of(text: str) -> list[list[list[str]]]:
    lines = text.splitlines()
    tables, i, n = [], 0, len(lines)
    while i < n:
        if lines[i].startswith("|") and i + 1 < n and re.match(r"^\|\s*-+", lines[i + 1]):
            rows = []
            while i < n and lines[i].startswith("|"):
                if not re.match(r"^\|\s*-+", lines[i]):
                    cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                    rows.append(cells)
                i += 1
            tables.append(rows)
        else:
            i += 1
    return tables


def pick_tables(text: str) -> list[list[list[str]]]:
    picked = []
    rest = []
    for rows in tables_of(text):
        if len(rows) < 2 or len(rows) > 8:
            continue
        width = max(len(r) for r in rows)
        if width > 6:
            continue
        if any(len(c) > 90 for r in rows for c in r):
            continue
        head = " ".join(rows[0])
        if any(x in head for x in ("첫 번째", "시도", "문구 |", "안 |")):
            continue
        if any(h in head for h in FRAME_HINT):
            picked.append(rows)
        else:
            rest.append(rows)
    chosen = (picked + rest)[:2]
    return chosen


def digit_sentences(items: list[str]) -> list[str]:
    out = []
    for item in items:
        if not re.search(r"\d", item):
            continue
        parts = re.split(r"(?<=다\.)\s+|(?<=다\.)", item)
        # keep the whole bullet if it has a number; it is already a study sentence
        out.append(item)
    # prefer shorter, test-like lines first but keep source order, cap 5
    return out[:5]


def write_summary() -> None:
    chunks = [SUMMARY_TITLE, "", SUMMARY_INTRO, ""]
    for path in skill_paths():
        text = path.read_text()
        title = title_of(text)
        concepts = bullets(section_lines(text, "핵심 요약"))
        traps = bullets(section_lines(text, "시험 포인트"))
        frames = pick_tables(text)
        numbers = digit_sentences(traps + concepts)
        chunks.append(f"## {title}")
        chunks.append("")
        chunks.append("### 핵심 개념")
        chunks.append("")
        for b in concepts:
            chunks.append(f"- {b}")
        chunks.append("")
        if frames:
            chunks.append("### 외울 틀")
            chunks.append("")
            for rows in frames:
                width = max(len(r) for r in rows)
                chunks.append("| " + " | ".join(rows[0]) + " |")
                chunks.append("| " + " | ".join("---" for _ in range(width)) + " |")
                for row in rows[1:]:
                    padded = row + [""] * (width - len(row))
                    chunks.append("| " + " | ".join(padded) + " |")
                chunks.append("")
        if numbers:
            chunks.append("### 숫자·기준")
            chunks.append("")
            for b in numbers:
                chunks.append(f"- {b}")
            chunks.append("")
        chunks.append("### 시험 함정")
        chunks.append("")
        for b in traps:
            chunks.append(f"- {b}")
        chunks.append("")
    SUMMARY.write_text("\n".join(chunks).rstrip() + "\n")
    verify_summary()


def verify_summary() -> None:
    missing = []
    body = SUMMARY.read_text()
    # check each skill section's bullets and table cells exist in that skill file
    parts = re.split(r"\n(?=## 스킬 )", body)
    for part in parts:
        m = re.match(r"## 스킬 (\d+)", part)
        if not m:
            continue
        skill = (SKILLS / f"{int(m.group(1)):02d}.md").read_text()
        for ln in part.splitlines():
            if ln.startswith("- "):
                sentence = ln[2:].strip()
                if sentence not in skill:
                    missing.append((m.group(1), sentence[:80]))
            elif ln.startswith("|") and not re.match(r"^\|\s*-+", ln):
                for cell in [c.strip() for c in ln.strip("|").split("|")]:
                    if cell and cell not in skill:
                        missing.append((m.group(1), cell[:80]))
    if missing:
        raise SystemExit(f"요약노트에 스킬 파일에 없는 문장이 있다: {missing[:8]}")


def esc(text: str) -> str:
    return html.escape(text, quote=False)


def inline(text: str) -> str:
    text = esc(text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    return text


def render_table(rows: list[list[str]]) -> str:
    width = max(len(r) for r in rows)
    cls = "wide" if width >= 7 else ""
    head = rows[0]
    body = rows[1:]
    th = "".join(f"<th>{inline(c)}</th>" for c in head)
    trs = []
    for row in body:
        padded = row + [""] * (width - len(row))
        trs.append("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in padded) + "</tr>")
    return f'<table class="{cls}"><thead><tr>{th}</tr></thead><tbody>{"".join(trs)}</tbody></table>'


def parse_problem(chunk: list[str]) -> str:
    head = chunk[0]
    m = re.match(r"^- \[([^\]]+)\]\s*(.*)$", head)
    kind = m.group(1) if m else "문제"
    name = m.group(2).strip() if m else ""
    fields = []
    options = []
    pairs = []
    loose = []
    for ln in chunk[1:]:
        item = re.match(r"^  - (.*)$", ln)
        if not item:
            if ln.strip():
                loose.append(ln.strip())
            continue
        body = item.group(1).strip()
        fm = re.match(r"^\*\*([^*]+)\.\*\*\s*(.*)$", body)
        if fm:
            fields.append((fm.group(1), fm.group(2)))
            continue
        om = re.match(r"^([A-D])\.\s+(.*)$", body)
        if om:
            options.append((om.group(1), om.group(2)))
            continue
        pairs.append(body)
    stem = ""
    answer, question_extra = [], []
    for label, value in fields:
        if label == "문항":
            stem = value
        elif label in ANSWER_FIELDS:
            answer.append((label, value))
        else:
            question_extra.append((label, value))
    q = ['<div class="q-body">']
    if stem:
        q.append(f'<p class="stem">{inline(stem)}</p>')
    for label, value in question_extra:
        q.append(f"<p><strong>{esc(label)}.</strong> {inline(value)}</p>")
    for line in loose:
        q.append(f"<p>{inline(line)}</p>")
    if pairs:
        q.append("<ul class=\"pairs\">" + "".join(f"<li>{inline(p)}</li>" for p in pairs) + "</ul>")
    if options:
        q.append("<ol class=\"opts\">" + "".join(
            f'<li><span class="k">{esc(k)}</span><span>{inline(v)}</span></li>' for k, v in options
        ) + "</ol>")
    q.append("</div>")
    box = ""
    if answer:
        bits = []
        for label, value in answer:
            shown = value if value else ""
            bits.append(f'<p><strong>{esc(label)}</strong> {inline(shown)}</p>')
        box = '<aside class="ans"><p class="ans-label">정답 · 해설</p>' + "".join(bits) + "</aside>"
    return (
        f'<article class="q"><header class="q-head"><span class="q-no"></span>'
        f'<span class="q-type">{esc(kind)}</span><span class="q-name">{inline(name)}</span></header>'
        + "".join(q) + box + "</article>"
    )


def list_html(items: list[tuple[int, str, list]]) -> str:
    """items: (indent, text, children) already nested."""
    def rec(nodes):
        if not nodes:
            return ""
        ordered = all(re.match(r"\d+\. ", n[1]) for n in nodes)
        tag = "ol" if ordered else "ul"
        bits = []
        for _ind, text, kids in nodes:
            shown = re.sub(r"^\d+\.\s+", "", text)
            bits.append(f"<li>{inline(shown)}{rec(kids)}</li>")
        return f"<{tag}>{''.join(bits)}</{tag}>"
    return rec(items)


def nest_list(raw: list[tuple[int, str]]) -> list:
    root: list = []
    stack = [(-1, root)]
    for indent, text in raw:
        node = [indent, text, []]
        while stack and indent <= stack[-1][0]:
            stack.pop()
        stack[-1][1].append(node)
        stack.append((indent, node[2]))
    return root


def render_flow(lines: list[str], number_problems: bool) -> str:
    html_parts = []
    i, n = 0, len(lines)
    qno = 0
    while i < n:
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        if "강의마다 표와 문제가 이어진다" in line:
            i += 1
            continue
        if line.startswith("#"):
            level = len(line) - len(line.lstrip("#"))
            title = line.lstrip("#").strip()
            if "강의마다 표와 문제" in title:
                i += 1
                continue
            tag = {1: "h1", 2: "h2", 3: "h3"}.get(level, "h3")
            cls = ""
            if "시험 포인트" in title or title == "시험 함정":
                cls = ' class="trap-title"'
            elif title in ("핵심 개념", "숫자·기준"):
                cls = ' class="concept-title"'
            html_parts.append(f"<{tag}{cls}>{inline(title)}</{tag}>")
            i += 1
            continue
        if line.strip() == "---":
            i += 1
            continue
        if line.startswith("|"):
            rows = []
            while i < n and lines[i].startswith("|"):
                if not re.match(r"^\|\s*-+", lines[i]):
                    rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            if rows:
                html_parts.append(render_table(rows))
            continue
        if re.match(r"^- \[[^\]\s][^\]]*\]", line):
            chunk = [line]
            i += 1
            while i < n:
                if lines[i].startswith("  "):
                    chunk.append(lines[i])
                    i += 1
                    continue
                if lines[i].strip() == "":
                    j = i + 1
                    if j < n and lines[j].startswith("  "):
                        i += 1
                        continue
                    break
                break
            qno += 1
            block = parse_problem(chunk)
            if number_problems:
                block = block.replace('<span class="q-no"></span>', f'<span class="q-no">문제 {qno}</span>', 1)
            else:
                block = block.replace('<span class="q-no"></span>', "", 1)
            html_parts.append(block)
            continue
        if re.match(r"^(\s*)([-*]|\d+\.)\s+", line):
            raw = []
            while i < n and re.match(r"^(\s*)([-*]|\d+\.)\s+", lines[i]):
                m = re.match(r"^(\s*)(?:[-*]|\d+\.)\s+(.*)$", lines[i])
                indent = len(m.group(1))
                text = re.sub(r"^\[\s*\]\s*", "", m.group(2).strip())
                raw.append((indent, text))
                i += 1
            html_parts.append(list_html(nest_list(raw)))
            continue
        para = [line.strip()]
        i += 1
        while i < n and lines[i].strip() and not lines[i].startswith(("#", "|")) and lines[i].strip() != "---" and not re.match(r"^- \[[^\]]+\]", lines[i]) and not re.match(r"^(\s*)([-*]|\d+\.)\s+", lines[i]):
            para.append(lines[i].strip())
            i += 1
        html_parts.append(f"<p>{inline(' '.join(para))}</p>")
    return "\n".join(html_parts)


def chapter(num: str, title: str, body: str, anchor: str, color: str) -> str:
    short = re.sub(r"^스킬 \d+\.\s*", "", title)
    return f'''<article class="chapter" id="{anchor}">
<header class="banner" style="background:{color}">
<p class="unit">단원 {num}</p>
<h2>{esc(short)}</h2>
</header>
<div class="chap-body">{body}</div>
</article>'''


def part_page(num: str, title: str, blurb: str, anchor: str) -> str:
    return f'''<section class="part-page" id="{anchor}">
<p class="part-kicker">Part {num}</p>
<h1>{esc(title)}</h1>
<p class="part-blurb">{esc(blurb)}</p>
</section>'''


CSS = r"""
@page {
  size: A4;
  margin: 16mm 14mm 16mm 14mm;
  @top-left {
    content: "COURSE_HEADER";
    font-family: "Noto Sans CJK KR", sans-serif;
    font-size: 8.5pt;
    color: #5c6b7a;
  }
  @top-right {
    content: string(runhead);
    font-family: "Noto Sans CJK KR", sans-serif;
    font-size: 8.5pt;
    color: #5c6b7a;
  }
  @bottom-center {
    content: counter(page);
    font-family: "Noto Sans CJK KR", sans-serif;
    font-size: 9pt;
    color: #243044;
  }
}
@page cover {
  margin: 0;
  @top-left { content: none; }
  @top-right { content: none; }
  @bottom-center { content: none; }
}
* { box-sizing: border-box; }
html { font-size: 10.5pt; }
body {
  font-family: "Noto Serif CJK KR", serif;
  color: #1c2430;
  line-height: 1.55;
  margin: 0;
}
h1, h2, h3, .sans, .banner, .q-head, .toc, .cover {
  font-family: "Noto Sans CJK KR", sans-serif;
}
.cover {
  page: cover;
  height: 297mm;
  background: #14324f;
  color: #f4f7fb;
  padding: 28mm 20mm;
}
.cover .eyebrow { letter-spacing: 0.12em; font-size: 11pt; color: #f0c36a; margin: 0 0 10mm; }
.cover h1 { font-size: 32pt; line-height: 1.25; margin: 0 0 6mm; font-weight: 700; }
.cover .sub { font-size: 13pt; line-height: 1.6; color: #d5e2ef; margin: 0 0 16mm; }
.cover .meta { border-top: 1px solid rgba(255,255,255,.35); padding-top: 8mm; font-size: 11pt; line-height: 1.7; }
.toc { break-before: page; }
.toc h1 { font-size: 20pt; margin: 0 0 6mm; color: #14324f; string-set: runhead "차례"; }
.toc a { color: inherit; text-decoration: none; display: block; }
.toc a::after { content: leader(" · ") target-counter(attr(href), page); }
.toc .partlink { font-weight: 700; margin-top: 4mm; color: #14324f; }
.toc .sub { margin-left: 6mm; font-weight: 400; font-size: 10pt; }
.part-page { break-before: page; padding-top: 40mm; }
.part-kicker { color: #0f6e6e; font-weight: 700; letter-spacing: 0.08em; margin: 0; }
.part-page h1 { font-size: 26pt; margin: 2mm 0; color: #14324f; string-set: runhead content(); }
.part-blurb { font-size: 12pt; color: #3d4c5c; }
.chapter { break-before: page; }
.banner { color: white; padding: 8mm 7mm; margin: 0 0 5mm; }
.banner .unit { margin: 0; font-size: 9pt; letter-spacing: 0.08em; opacity: 0.9; }
.banner h2 { margin: 1mm 0 0; font-size: 16pt; line-height: 1.35; string-set: runhead content(); }
.chap-body h2 { font-size: 12.5pt; color: #14324f; margin: 5mm 0 2mm; break-after: avoid; }
.chap-body h3 { font-size: 11.5pt; color: #0f6e6e; margin: 4mm 0 1.5mm; break-after: avoid; }
.chap-body p { margin: 0 0 2.2mm; }
.chap-body ul, .chap-body ol { margin: 0 0 3mm; padding-left: 5.5mm; }
.chap-body li { margin: 0 0 1mm; }
table { width: 100%; border-collapse: collapse; margin: 2mm 0 4mm; font-size: 8.6pt; line-height: 1.4; }
table.wide { font-size: 7.4pt; }
th, td { border: 0.4pt solid #c5d0dc; padding: 1.2mm 1.4mm; vertical-align: top; word-wrap: break-word; overflow-wrap: anywhere; }
th { background: #e7eef6; font-family: "Noto Sans CJK KR", sans-serif; font-weight: 700; text-align: left; }
tr { break-inside: avoid; }
.concept-title + ul, .concept-title + ol, h3.concept-title + p {
  background: #f3f7f4;
  border-left: 3pt solid #0f6e6e;
  padding: 2.5mm 3.5mm;
}
.trap-title + ul, .trap-title + ol {
  background: #fff6ee;
  border: 0.8pt solid #e3b089;
  border-left: 3pt solid #c56a2d;
  padding: 2.5mm 3.5mm 2.5mm 5mm;
}
.q { margin: 0 0 5mm; }
.q-head { display: block; margin-bottom: 1.5mm; break-after: avoid; }
.q-no { font-weight: 700; color: #14324f; margin-right: 2mm; }
.q-type { display: inline-block; background: #e7eef6; color: #14324f; font-size: 8.5pt; padding: 0.3mm 1.6mm; margin-right: 2mm; }
.q-name { font-weight: 700; }
.stem { margin-top: 0; }
.opts { list-style: none; padding: 0; margin: 1.5mm 0 2mm; }
.opts li { display: block; margin: 0 0 1mm; padding: 1mm 1.5mm; background: #f7f9fb; }
.opts .k { font-weight: 700; color: #1e4d7b; margin-right: 2mm; }
.pairs { margin-top: 1.5mm; }
.ans {
  background: #f4f7fb;
  border: 0.9pt solid #2c5aa0;
  padding: 2.5mm 3.5mm;
  margin-top: 2mm;
}
.ans-label { font-family: "Noto Sans CJK KR", sans-serif; font-weight: 700; color: #1e4d7b; margin: 0 0 1mm; font-size: 9pt; }
.ans p { margin: 0 0 1.2mm; }
code { font-family: "Noto Sans Mono CJK KR", monospace; font-size: 0.92em; }
"""


def toc_link(href: str, label: str, cls: str) -> str:
    return f'<a class="{cls}" href="#{href}"><span>{esc(label)}</span></a>'


def build_html() -> str:
    skills = []
    for path in skill_paths():
        text = path.read_text()
        skills.append((path.stem, title_of(text), text))
    summary = SUMMARY.read_text()
    cheat = CHEAT.read_text()

    toc = ['<nav class="toc"><h1>차례</h1>']
    toc.append(toc_link("part-1", "Part 1. 요약노트", "partlink"))
    for num, title, _ in skills:
        short = re.sub(r"^스킬 \d+\.\s*", "", title)
        toc.append(toc_link(f"sum-{num}", f"{num}  {short}", "sub"))
    toc.append(toc_link("part-2", "Part 2. 본문 — 강의와 문제", "partlink"))
    for num, title, _ in skills:
        short = re.sub(r"^스킬 \d+\.\s*", "", title)
        toc.append(toc_link(f"body-{num}", f"{num}  {short}", "sub"))
    toc.append(toc_link("part-3", "Part 3. 시험 직전 암기노트", "partlink"))
    toc.append("</nav>")

    # Part 1 chapters from summary ## headings
    sum_parts = re.split(r"\n(?=## 스킬 )", summary)
    intro = sum_parts[0]
    part1 = [part_page("1", "요약노트", "개념, 틀, 숫자, 함정. 총정리와 직전 노트 사이다.", "part-1")]
    # 요약노트 첫 제목은 Part 표지가 대신한다.
    for block in sum_parts[1:]:
        m = re.match(r"## 스킬 (\d+)\.\s*(.+)", block)
        num = f"{int(m.group(1)):02d}"
        title = f"스킬 {num}. {m.group(2).strip()}"
        body_lines = block.splitlines()[1:]
        color = COLORS[int(num) % len(COLORS)]
        part1.append(chapter(num, title, render_flow(body_lines, False), f"sum-{num}", color))

    part2 = [part_page("2", "본문 — 강의와 문제", "강의와 표를 읽고, 문제는 정답 상자를 가린 채 푼 다음 바로 아래에서 맞춘다.", "part-2")]
    for num, title, text in skills:
        lines = text.splitlines()[1:]  # drop H1, banner carries the title
        color = COLORS[int(num) % len(COLORS)]
        part2.append(chapter(num, title, render_flow(lines, True), f"body-{num}", color))

    part3 = [part_page("3", "시험 직전 암기노트", "하루 전날, 한 줄 구분과 스킬별 핵심 요약만 다시 본다.", "part-3")]
    part3.append(f'<section class="chapter" id="memo"><div class="chap-body">{render_flow(cheat.splitlines(), False)}</div></section>')

    cover = f'''<section class="cover">
<p class="eyebrow">CODEPRESSO SKILLFIT · BEGINNER</p>
<h1>{COVER_TITLE}</h1>
<p class="sub">{COVER_SUB}</p>
<p class="meta">교과서처럼 개념과 표를 읽고, 문제집처럼 문제 바로 아래에서 정답과 해설을 확인한다.<br>문장은 스킬 노트의 강의와 해설에서 가져왔다.</p>
</section>'''
    css = CSS.replace("COURSE_HEADER", COURSE_HEADER)

    return f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>{esc(DOC_TITLE)}</title>
<style>{css}</style></head><body>
{cover}
{''.join(toc)}
{''.join(part1)}
{''.join(part2)}
{''.join(part3)}
</body></html>"""


def write_combined() -> None:
    if COMBINED is None:
        return
    skills = []
    for path in skill_paths():
        text = path.read_text().strip()
        skills.append((path.stem, title_of(text), text))
    lines = [
        f"# {COURSE_HEADER} 총정리 (스킬 {skills[0][0]}~{skills[-1][0]})",
        "",
        f"이 문서는 `{SKILLS.name}/` 스킬 파일을 한 권으로 이어 붙인 것이다. "
        "요약은 요약노트, 시험 직전은 암기노트, 인쇄본은 교재 PDF를 본다.",
        "",
        "## 목차",
        "",
        "| 스킬 | 주제 |",
        "| --- | --- |",
    ]
    for num, title, _ in skills:
        lines.append(f"| {num} | {title} |")
    lines.append("")
    for _num, _title, text in skills:
        lines.append(text)
        lines.append("")
        lines.append("---")
        lines.append("")
    COMBINED.write_text("\n".join(lines).rstrip() + "\n")


def write_cheat_from_summary_headings() -> None:
    """Agent cram sheet: only the 핵심 요약 sentences already in each skill file."""
    if SKILLS.name != "ai-agent":
        return
    lines = [
        "# AI Agent 초급 한 장 암기 노트",
        "",
        "시험 직전에 15스킬을 훑는 압축본이다. 문장은 각 스킬 파일의 핵심 요약과 같다. 문제와 해설은 `ai-agent/`에 있다.",
        "",
        "## 한 줄로 구분",
        "",
    ]
    blocks = []
    for path in skill_paths():
        text = path.read_text()
        concepts = bullets(section_lines(text, "핵심 요약"))
        short = re.sub(r"^스킬 \d+\.\s*", "", title_of(text))
        if concepts:
            lines.append(f"- **{path.stem}.** {concepts[0]}")
        blocks.append((path.stem, short, concepts))
    lines.append("")
    for num, short, concepts in blocks:
        lines.append(f"### {num}. {short}")
        lines.append("")
        for c in concepts:
            lines.append(c)
            lines.append("")
    CHEAT.write_text("\n".join(lines).rstrip() + "\n")


def apply_course(name: str) -> None:
    global SKILLS, SUMMARY, CHEAT, PDF, COMBINED
    global COURSE_HEADER, COVER_TITLE, COVER_SUB, SUMMARY_TITLE, SUMMARY_INTRO, DOC_TITLE
    if name == "literacy":
        return
    if name != "agent":
        raise SystemExit(f"unknown course {name}")
    SKILLS = ROOT / "ai-agent"
    SUMMARY = ROOT / "AI-Agent-초급-요약노트.md"
    CHEAT = ROOT / "AI-Agent-초급-암기노트.md"
    PDF = ROOT / "AI-Agent-초급-교재.pdf"
    COMBINED = ROOT / "AI-Agent-초급-총정리.md"
    COURSE_HEADER = "AI Agent 초급"
    COVER_TITLE = "AI Agent 초급<br>시험 대비 교재"
    COVER_SUB = "스킬 01~15<br>요약노트 · 강의와 문제 · 시험 직전 암기노트"
    SUMMARY_TITLE = "# AI Agent 초급 요약노트"
    SUMMARY_INTRO = (
        "총정리와 시험 직전 암기노트 사이의 복습용이다. "
        "스킬마다 핵심 개념, 강의의 틀(표), 숫자가 들어간 문장, 시험 함정을 한 장 분량으로 모았다. "
        "문장과 표는 각 `ai-agent/` 파일에 있는 것만 옮겼다."
    )
    DOC_TITLE = "AI Agent 초급 교재"


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description="Build a course summary note and A4 textbook PDF.")
    parser.add_argument("--course", choices=("literacy", "agent"), default="literacy")
    args = parser.parse_args()
    apply_course(args.course)
    if args.course == "agent":
        write_cheat_from_summary_headings()
        write_combined()
    write_summary()
    html_text = build_html()
    out_html = Path(f"/tmp/{args.course}-textbook.html")
    out_html.write_text(html_text)
    from weasyprint import HTML

    HTML(filename=str(out_html), base_url=str(ROOT)).write_pdf(str(PDF))
    print(f"wrote {SUMMARY.name} and {PDF.name} ({PDF.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
