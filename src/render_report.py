"""Render a research Markdown note as a readable A4 PDF. Requires reportlab."""

from pathlib import Path
import html
import re
import sys
from urllib.parse import urljoin
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Preformatted, KeepTogether


def render(source, destination):
    source = Path(source).resolve()
    destination = Path(destination).resolve()
    repo = source.parent.parent.name
    base = f"https://github.com/YuyangJiaoCaelis/{repo}/blob/main/outputs/"
    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            name="ReportBody",
            fontName="Helvetica",
            fontSize=10.5,
            leading=14.6,
            textColor=colors.HexColor("#25364A"),
            spaceAfter=9,
            allowWidows=0,
            allowOrphans=0,
        )
    )
    styles.add(
        ParagraphStyle(
            name="ReportTitle",
            parent=styles["ReportBody"],
            fontName="Helvetica-Bold",
            fontSize=23,
            leading=27,
            spaceAfter=15,
            keepWithNext=True,
        )
    )
    styles.add(
        ParagraphStyle(
            name="ReportHeading",
            parent=styles["ReportBody"],
            fontName="Helvetica-Bold",
            fontSize=14,
            leading=18,
            spaceBefore=15,
            spaceAfter=8,
            keepWithNext=True,
        )
    )
    styles.add(
        ParagraphStyle(
            name="ReportSmall",
            parent=styles["ReportBody"],
            fontSize=8.7,
            leading=11.5,
            spaceAfter=0,
        )
    )
    styles.add(
        ParagraphStyle(
            name="ReportHeader",
            parent=styles["ReportSmall"],
            fontName="Helvetica-Bold",
            textColor=colors.white,
        )
    )

    def clean(s):
        for a, b in {
            "–": "-",
            "—": "-",
            "‑": "-",
            "−": "-",
            "’": "'",
            "“": '"',
            "”": '"',
            "×": "x",
            "→": "to",
            "·": "|",
        }.items():
            s = s.replace(a, b)
        return s

    def inline(text):
        text = html.escape(clean(text))
        text = re.sub(
            r"\[([^\]]+)\]\(([^)]+)\)",
            lambda m: '<a href="'
            + html.escape(urljoin(base, html.unescape(m[2])), quote=True)
            + '" color="#16738A">'
            + m[1]
            + "</a>",
            text,
        )
        text = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", text)
        text = re.sub(r"`([^`]+)`", r'<font name="Courier">\1</font>', text)
        return text

    story = []
    lines = source.read_text().splitlines()
    i = 0
    title = "Research note"
    width = A4[0] - 92
    while i < len(lines):
        line = lines[i].strip()
        if not line:
            i += 1
            continue
        if line.startswith("# "):
            title = line[2:]
            story.append(Paragraph(inline(title), styles["ReportTitle"]))
            i += 1
        elif line.startswith("## "):
            story.append(Paragraph(inline(line[3:]), styles["ReportHeading"]))
            i += 1
        elif line.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                raw = [x.strip() for x in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-+:?", x) for x in raw):
                    rows.append(raw)
                i += 1
            count = len(rows[0])
            if count == 6:
                weights = [0.23, 0.15, 0.15, 0.15, 0.15, 0.17]
            elif count == 4:
                weights = [0.34, 0.22, 0.22, 0.22]
            elif count == 3:
                weights = [0.48, 0.18, 0.34]
            else:
                weights = [1 / count] * count
            # Narrative monitoring tables need wider text columns.
            if rows[0][0] == "Question":
                weights = [0.24, 0.46, 0.30]
            if rows[0][0].startswith("Delay value"):
                weights = [0.30, 0.20, 0.25, 0.25]
            data = [
                [
                    Paragraph(inline(c), styles["ReportHeader" if n == 0 else "ReportSmall"])
                    for c in row
                ]
                for n, row in enumerate(rows)
            ]
            t = Table(
                data,
                colWidths=[width * x for x in weights],
                repeatRows=1,
                hAlign="LEFT",
                splitByRow=0,
            )
            t.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#193C52")),
                        (
                            "ROWBACKGROUNDS",
                            (0, 1),
                            (-1, -1),
                            [colors.HexColor("#F0F5F7"), colors.white],
                        ),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ("LEFTPADDING", (0, 0), (-1, -1), 7),
                        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                        ("TOPPADDING", (0, 0), (-1, -1), 7),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                        ("LINEBELOW", (0, -1), (-1, -1), 0.5, colors.HexColor("#B6C7D1")),
                    ]
                )
            )
            story.extend([t, Spacer(1, 12)])
        elif line.startswith("- "):
            story.append(Paragraph(inline(line[2:]), styles["ReportBody"], bulletText="\u2022"))
            i += 1
        elif line.startswith("```"):
            block = []
            i += 1
            while i < len(lines) and not lines[i].startswith("```"):
                block.append(clean(lines[i]))
                i += 1
            story.extend([Preformatted("\n".join(block), styles["Code"]), Spacer(1, 10)])
            i += 1
        else:
            paragraph = [line]
            i += 1
            while (
                i < len(lines)
                and lines[i].strip()
                and not lines[i].startswith(("#", "|", "- ", "```"))
            ):
                paragraph.append(lines[i].strip())
                i += 1
            story.append(KeepTogether([Paragraph(inline(" ".join(paragraph)), styles["ReportBody"])]))

    def page(canvas, doc):
        canvas.saveState()
        canvas.setAuthor("Yuyang Jiao")
        canvas.setTitle(clean(title))
        canvas.setCreator("Research report")
        canvas.setStrokeColor(colors.HexColor("#CCD8DF"))
        canvas.line(46, 43, A4[0] - 46, 43)
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#536A79"))
        canvas.drawString(46, 29, "Information cutoff: 10 Jun 2026 | Revised: 27 Nov 2026")
        canvas.drawRightString(A4[0] - 46, 29, str(doc.page))
        canvas.restoreState()

    doc = SimpleDocTemplate(
        str(destination),
        pagesize=A4,
        rightMargin=46,
        leftMargin=46,
        topMargin=43,
        bottomMargin=57,
        title=clean(title),
        author="Yuyang Jiao",
    )
    doc.build(story, onFirstPage=page, onLaterPages=page)
    print(destination)


if __name__ == "__main__":
    render(sys.argv[1], sys.argv[2])
