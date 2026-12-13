# -*- coding: utf-8 -*-
"""Сборка docs/api_info.pdf из docs/api_info.md (reportlab, поддержка кириллицы)."""
import re
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, Frame, HRFlowable, PageTemplate,
                               Paragraph, Preformatted, Spacer, Table, TableStyle)

BASE_DIR = Path(__file__).resolve().parents[1]
MD_PATH = BASE_DIR / "docs" / "api_info.md"
PDF_PATH = BASE_DIR / "docs" / "api_info.pdf"

PAGE_W, PAGE_H = A4
MARGIN = 2 * cm
CONTENT_W = PAGE_W - 2 * MARGIN

DOC_TITLE = "ИС «Молочный комбинат» — документация API"
DOC_AUTHOR = "Молочный комбинат"

DARK = colors.HexColor("#1F3B57")
MID = colors.HexColor("#2E5A7F")
GRID = colors.HexColor("#C9D3DD")
CODE_BG = colors.HexColor("#F6F8FA")
CODE_BORDER = colors.HexColor("#DDE3EA")
GREY = colors.HexColor("#6B7785")


# ---------------------------------------------------------------------------
# Шрифты
# ---------------------------------------------------------------------------
def find_font(candidates):
    for path in candidates:
        if Path(path).exists():
            return path
    raise FileNotFoundError(f"Не найден шрифт: {candidates}")


REGULAR = find_font([r"C:\Windows\Fonts\arial.ttf",
                     "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"])
BOLD = find_font([r"C:\Windows\Fonts\arialbd.ttf",
                  "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"])
MONO = find_font([r"C:\Windows\Fonts\consola.ttf",
                  "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"])

pdfmetrics.registerFont(TTFont("Body", REGULAR))
pdfmetrics.registerFont(TTFont("Body-Bold", BOLD))
pdfmetrics.registerFont(TTFont("Mono", MONO))
pdfmetrics.registerFontFamily("Body", normal="Body", bold="Body-Bold",
                              italic="Body", boldItalic="Body-Bold")
pdfmetrics.registerFontFamily("Mono", normal="Mono", bold="Mono",
                              italic="Mono", boldItalic="Mono")

STYLES = {
    "h1": ParagraphStyle("h1", fontName="Body-Bold", fontSize=21, leading=26,
                         spaceAfter=6, textColor=DARK),
    "h2": ParagraphStyle("h2", fontName="Body-Bold", fontSize=14.5, leading=18,
                         spaceBefore=14, spaceAfter=7, textColor=DARK),
    "h3": ParagraphStyle("h3", fontName="Body-Bold", fontSize=11.8, leading=15,
                         spaceBefore=11, spaceAfter=5, textColor=MID),
    "h4": ParagraphStyle("h4", fontName="Body-Bold", fontSize=10.5, leading=13,
                         spaceBefore=9, spaceAfter=4, textColor=MID),
    "body": ParagraphStyle("body", fontName="Body", fontSize=9.8, leading=14.2,
                           spaceAfter=6),
    "bullet": ParagraphStyle("bullet", fontName="Body", fontSize=9.8, leading=14.2,
                             leftIndent=14, bulletIndent=3, spaceAfter=3),
    "th": ParagraphStyle("th", fontName="Body-Bold", fontSize=8.3, leading=10.4,
                         textColor=colors.white),
    "td": ParagraphStyle("td", fontName="Body", fontSize=8.3, leading=10.4),
    "code": ParagraphStyle("code", fontName="Mono", fontSize=7.6, leading=9.7,
                           backColor=CODE_BG, borderColor=CODE_BORDER,
                           borderWidth=0.5, borderPadding=6,
                           spaceBefore=3, spaceAfter=9),
}


# ---------------------------------------------------------------------------
# Разметка
# ---------------------------------------------------------------------------
def inline(text):
    """Экранирование + **жирный** и `код`."""
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    text = re.sub(r"`([^`]+)`", r'<font name="Mono" size="8.2">\1</font>', text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    return text


def code_block(lines):
    max_len = max((len(line) for line in lines), default=0)
    size = 7.6 if max_len <= 108 else max(6.0, 7.6 * 108 / max_len)
    style = ParagraphStyle(
        "code-block", parent=STYLES["code"],
        fontSize=size, leading=size * 1.27,
    )
    return Preformatted("\n".join(lines), style)


def parse_table(lines):
    rows = []
    for index, line in enumerate(lines):
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if index == 1 and all(re.fullmatch(r"[-: ]*", c) and "-" in c for c in cells if c):
            continue                      # строка-разделитель |---|---|
        rows.append(cells)
    return rows


def make_table(rows):
    ncols = max(len(r) for r in rows)
    rows = [r + [""] * (ncols - len(r)) for r in rows]

    weights = []
    for col in range(ncols):
        longest = max(len(row[col]) for row in rows)
        weights.append(max(14, min(longest, 55)))
    total = sum(weights)
    widths = [CONTENT_W * w / total for w in weights]

    data = [[Paragraph(inline(c), STYLES["th"]) for c in rows[0]]]
    for row in rows[1:]:
        data.append([Paragraph(inline(c), STYLES["td"]) for c in row])

    table = Table(data, colWidths=widths, repeatRows=1, hAlign="LEFT")
    style = [
        ("BACKGROUND", (0, 0), (-1, 0), DARK),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("GRID", (0, 0), (-1, -1), 0.4, GRID),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]
    for i in range(1, len(data)):
        if i % 2 == 0:
            style.append(("BACKGROUND", (0, i), (-1, i), colors.HexColor("#F3F6F9")))
    table.setStyle(TableStyle(style))
    return table


def build_story(markdown):
    lines = markdown.splitlines()
    story = []
    i = 0
    while i < len(lines):
        line = lines[i]

        # блок кода
        if line.strip().startswith("```"):
            i += 1
            code = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code.append(lines[i])
                i += 1
            i += 1
            story.append(code_block(code))
            continue

        # таблица
        if line.strip().startswith("|"):
            table_lines = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                table_lines.append(lines[i])
                i += 1
            story.append(make_table(parse_table(table_lines)))
            story.append(Spacer(1, 8))
            continue

        # заголовки
        m = re.match(r"^(#{1,4})\s+(.*)$", line)
        if m:
            level = len(m.group(1))
            story.append(Paragraph(inline(m.group(2)), STYLES[f"h{level}"]))
            if level == 1:
                story.append(HRFlowable(width="100%", thickness=1, color=DARK,
                                        spaceBefore=2, spaceAfter=10))
            i += 1
            continue

        # горизонтальная линия
        if line.strip() in ("---", "***"):
            story.append(HRFlowable(width="100%", thickness=0.5, color=GRID,
                                    spaceBefore=2, spaceAfter=8))
            i += 1
            continue

        if not line.strip():
            i += 1
            continue

        # маркированный список
        if re.match(r"^\s*[-*]\s+", line):
            text = re.sub(r"^\s*[-*]\s+", "", line)
            story.append(Paragraph(inline(text), STYLES["bullet"], bulletText="•"))
            i += 1
            continue

        # нумерованный список
        m = re.match(r"^\s*(\d+)\.\s+(.*)$", line)
        if m:
            story.append(Paragraph(inline(m.group(2)), STYLES["bullet"],
                                   bulletText=m.group(1) + "."))
            i += 1
            continue

        # обычный абзац (склеиваем переносы строк; два пробела в конце = разрыв строки)
        paragraph = [line]
        i += 1
        while (i < len(lines) and lines[i].strip()
               and not re.match(r"^(#{1,4}\s|\||```|\s*[-*]\s|\s*\d+\.\s)", lines[i])):
            paragraph.append(lines[i])
            i += 1
        parts = []
        for part in paragraph:
            if part.endswith("  "):
                parts.append(part.rstrip() + "\u0001")
            else:
                parts.append(part)
        text = inline(" ".join(parts)).replace("\u0001", "<br/>")
        story.append(Paragraph(text, STYLES["body"]))

    return story


# ---------------------------------------------------------------------------
# Колонтитулы и сборка
# ---------------------------------------------------------------------------
def on_page(canvas, doc):
    canvas.saveState()
    if doc.page > 1:
        canvas.setFont("Body-Bold", 8)
        canvas.setFillColor(GREY)
        canvas.drawString(MARGIN, PAGE_H - 1.15 * cm, DOC_TITLE)
        canvas.setStrokeColor(GRID)
        canvas.setLineWidth(0.4)
        canvas.line(MARGIN, PAGE_H - 1.3 * cm, PAGE_W - MARGIN, PAGE_H - 1.3 * cm)
    canvas.setFont("Body", 8)
    canvas.setFillColor(GREY)
    canvas.drawRightString(PAGE_W - MARGIN, 1.1 * cm, f"Стр. {doc.page}")
    canvas.restoreState()


def main():
    markdown = MD_PATH.read_text(encoding="utf-8")
    doc = BaseDocTemplate(
        str(PDF_PATH), pagesize=A4,
        leftMargin=MARGIN, rightMargin=MARGIN,
        topMargin=2.1 * cm, bottomMargin=1.9 * cm,
        title=DOC_TITLE, author=DOC_AUTHOR,
        subject="Документация REST API информационной системы",
    )
    frame = Frame(MARGIN, 1.9 * cm, CONTENT_W,
                  PAGE_H - 2.1 * cm - 1.9 * cm, id="normal")
    doc.addPageTemplates([PageTemplate(id="main", frames=[frame], onPage=on_page)])
    doc.build(build_story(markdown))
    print(f"PDF создан: {PDF_PATH}")


if __name__ == "__main__":
    main()
