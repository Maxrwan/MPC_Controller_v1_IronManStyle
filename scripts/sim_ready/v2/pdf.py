"""Build recipient contract PDFs from the editable Markdown sources."""

import argparse
import html
import re
from pathlib import Path


def render(source):
    from reportlab.lib import colors
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import inch
    from reportlab.platypus import (
        KeepTogether,
        Paragraph,
        Preformatted,
        SimpleDocTemplate,
        Spacer,
        Table,
        TableStyle,
    )

    source = Path(source)
    output = source.with_suffix(".pdf")
    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            name="BodyAPEX",
            fontName="Helvetica",
            fontSize=9,
            leading=12.5,
            spaceAfter=7,
            allowWidows=0,
            allowOrphans=0,
            textColor=colors.HexColor("#26384A"),
        )
    )
    styles.add(
        ParagraphStyle(
            name="CodeAPEX",
            fontName="Courier",
            fontSize=7,
            leading=10,
            backColor=colors.HexColor("#EEF3F7"),
            spaceBefore=7,
            spaceAfter=9,
        )
    )
    styles.add(
        ParagraphStyle(
            name="TableAPEX", fontName="Helvetica", fontSize=7.6, leading=10, spaceAfter=2
        )
    )
    styles["Title"].textColor = colors.HexColor("#11354A")
    styles["Heading2"].textColor = colors.HexColor("#007C88")
    styles["Heading2"].keepWithNext = True
    story = []
    paragraph = []
    table = []
    code = []
    in_code = False

    def markup(text):
        text = html.escape(text)
        text = re.sub(r"`([^`]+)`", r'<font name="Courier">\1</font>', text)
        text = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", text)
        return text

    def flush_paragraph():
        if paragraph:
            story.append(Paragraph(markup(" ".join(paragraph)), styles["BodyAPEX"]))
            paragraph.clear()

    def flush_table():
        if not table:
            return
        rows = [[Paragraph(markup(cell), styles["TableAPEX"]) for cell in row] for row in table]
        width = 6.8 * inch
        widths = (
            [1.6 * inch, width - 1.6 * inch]
            if len(table[0]) == 2
            else [1.25 * inch, 1.55 * inch, width - 2.8 * inch]
        )
        t = Table(rows, colWidths=widths, repeatRows=1, hAlign="LEFT")
        t.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#DCECF0")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LINEBELOW", (0, 0), (-1, 0), 0.8, colors.HexColor("#007C88")),
                    ("LINEBELOW", (0, 1), (-1, -1), 0.2, colors.HexColor("#D3DEE5")),
                    ("LEFTPADDING", (0, 0), (-1, -1), 6),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                    ("TOPPADDING", (0, 0), (-1, -1), 4.5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4.5),
                ]
            )
        )
        story.extend([t, Spacer(1, 9)])
        table.clear()

    for line in source.read_text().splitlines():
        if line.startswith("```"):
            flush_paragraph()
            flush_table()
            if in_code:
                block = Preformatted("\n".join(code), styles["CodeAPEX"], maxLineLength=95)
                if (
                    story
                    and isinstance(story[-1], Paragraph)
                    and story[-1].style.name == "Heading2"
                ):
                    story.append(KeepTogether([story.pop(), block]))
                else:
                    story.append(KeepTogether([block]))
                code.clear()
            in_code = not in_code
            continue
        if in_code:
            code.append(line)
            continue
        if line.startswith("|"):
            flush_paragraph()
            cells = [x.strip() for x in line.strip("|").split("|")]
            if all(re.fullmatch(r"[- :]+", x) for x in cells):
                continue
            table.append(cells)
            continue
        flush_table()
        if line.startswith("# "):
            flush_paragraph()
            story.append(Paragraph(markup(line[2:]), styles["Title"]))
            story.append(Spacer(1, 10))
        elif line.startswith("## "):
            flush_paragraph()
            story.append(Paragraph(markup(line[3:]), styles["Heading2"]))
        elif not line.strip():
            flush_paragraph()
        else:
            paragraph.append(line)
    flush_paragraph()
    flush_table()

    def page(canvas, doc):
        canvas.setStrokeColor(colors.HexColor("#007C88"))
        canvas.line(36, 807, 559, 807)
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#526A7A"))
        canvas.drawString(36, 817, "APEX / CONTROL INTEGRATION / SIM_READY_V2")
        canvas.drawString(
            36, 24, "Nominal Control | Scientific source preserved | Pending Primary review"
        )
        canvas.drawRightString(559, 24, str(doc.page))

    doc = SimpleDocTemplate(
        str(output),
        pagesize=(595.28, 841.89),
        rightMargin=36,
        leftMargin=36,
        topMargin=49,
        bottomMargin=42,
        title=source.stem.replace("_", " "),
        author="APEX Control",
    )
    doc.build(story, onFirstPage=page, onLaterPages=page)
    return str(output)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source")
    print(render(p.parse_args().source))
