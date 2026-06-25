from reportlab.platypus import (
    SimpleDocTemplate,
    Table,
    TableStyle,
    Paragraph,
    Spacer,
)
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_RIGHT
from reportlab.lib import colors
from timetable.services.timetable_export_data import get_timetable_matrix



# def export_timetable_pdf(class_group, response):
#     doc = SimpleDocTemplate(
#         response,
#         pagesize=landscape(A4),
#         rightMargin=20,
#         leftMargin=20,
#         topMargin=20,
#         bottomMargin=20,
#     )
#
#     styles = getSampleStyleSheet()
#
#     title_style = ParagraphStyle(
#         "TitleStyle",
#         parent=styles["Normal"],
#         fontSize=14,
#         leading=16,
#         spaceAfter=4,
#         alignment=TA_LEFT,
#         fontName="Helvetica-Bold",
#     )
#
#     subtitle_style = ParagraphStyle(
#         "SubtitleStyle",
#         parent=styles["Normal"],
#         fontSize=11,
#         leading=14,
#         spaceAfter=10,
#         alignment=TA_LEFT,
#     )
#
#     right_style = ParagraphStyle(
#         "RightStyle",
#         parent=styles["Normal"],
#         fontSize=11,
#         leading=14,
#         alignment=TA_RIGHT,
#         fontName="Helvetica-Bold",
#     )
#
#     elements = []
#
#     # ================= HEADER ROW =================
#     header_table = Table(
#         [
#             [
#                 Paragraph("IMS Engineering College", title_style),
#                 Paragraph(f"Class: {class_group.name}", right_style),
#             ],
#             [
#                 Paragraph("Department of Computer Science", subtitle_style),
#                 "",
#             ],
#         ],
#         colWidths=[doc.width * 0.7, doc.width * 0.3],
#     )
#
#     header_table.setStyle(
#         TableStyle(
#             [
#                 ("VALIGN", (0, 0), (-1, -1), "TOP"),
#                 ("LEFTPADDING", (0, 0), (-1, -1), 0),
#                 ("RIGHTPADDING", (0, 0), (-1, -1), 0),
#                 ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
#             ]
#         )
#     )
#
#     elements.append(header_table)
#     elements.append(Spacer(1, 8))
#
#     # ================= TIMETABLE DATA =================
#     matrix = get_timetable_matrix(class_group)
#     days = class_group.working_days
#     periods = class_group.periods_per_day
#     lunch = class_group.lunch_period
#
#     # ---------------- HEADER (PERIODS AS COLUMNS) ----------------
#     header = ["Day"]
#
#     for p in range(1, periods + 1):
#         if lunch and p == lunch:
#             header.append("LUNCH")
#         header.append(f"P{p}")
#
#     table_data = [header]
#
#     # ---------------- BODY (DAYS AS ROWS) ----------------
#     for d in range(days):
#         row = [f"Day {d + 1}"]
#
#         for p in range(1, periods + 1):
#             if lunch and p == lunch:
#                 row.append("LUNCH")
#
#             entries = matrix.get(d, {}).get(p, [])
#             if not entries:
#                 row.append("")
#                 continue
#
#             cell_lines = []
#             for e in entries:
#                 cell_lines.append(
#                     f"{e.subject.name}\n"
#                     f"{e.faculty.name}\n"
#                     f"{e.room.name}"
#                     + (f"\n(Batch {e.batch})" if e.batch else "")
#                 )
#
#             row.append("\n\n".join(cell_lines))
#
#         table_data.append(row)
#
#     table = Table(table_data, repeatRows=1)
#
#     style = TableStyle(
#         [
#             ("GRID", (0, 0), (-1, -1), 1, colors.black),
#             ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#D9D9D9")),
#             ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
#             ("BACKGROUND", (0, 1), (0, -1), colors.HexColor("#F2F2F2")),
#             ("FONTNAME", (0, 1), (0, -1), "Helvetica-Bold"),
#             ("ALIGN", (1, 1), (-1, -1), "CENTER"),
#             ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
#             ("FONTSIZE", (0, 0), (-1, -1), 8),
#         ]
#     )
#
#     # ---------------- LUNCH COLOR ----------------
#     if lunch:
#         lunch_col = header.index("LUNCH")
#         style.add(
#             "BACKGROUND",
#             (lunch_col, 0),
#             (lunch_col, -1),
#             colors.HexColor("#FFF2CC"),
#         )
#         style.add(
#             "FONTNAME",
#             (lunch_col, 0),
#             (lunch_col, -1),
#             "Helvetica-Bold",
#         )
#
#     # ---------------- LAB COLOR ----------------
#     for r in range(1, len(table_data)):
#         for c in range(1, len(header)):
#             if isinstance(table_data[r][c], str) and "LAB" in table_data[r][c].upper():
#                 style.add(
#                     "BACKGROUND",
#                     (c, r),
#                     (c, r),
#                     colors.HexColor("#E2EFDA"),
#                 )
#
#     table.setStyle(style)
#
#     elements.append(table)
#     doc.build(elements)


from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

# ================= VIBRANT MODERN PALETTE =================
PRIMARY_NAVY = colors.HexColor("#1E3A8A")
HEADER_TEXT = colors.whitesmoke

# Base Colors
SOFT_BG = colors.HexColor("#F8FAFC")
DAY_COL_BG = colors.HexColor("#F1F5F9")
GRID_COLOR = colors.HexColor("#CBD5E1")

# Vibrant Cell Fills
LUNCH_BG = colors.HexColor("#FEF3C7")  # Soft Yellow
LAB_BG = colors.HexColor("#DCFCE7")  # Vibrant Light Green
THEORY_BG = colors.HexColor("#FEE2E2")  # Vibrant Light Red
EMPTY_BG = colors.HexColor("#FFFFFF")  # Pure White for empty slots


def export_timetable_pdf(class_group, response):
    doc = SimpleDocTemplate(
        response,
        pagesize=landscape(A4),
        rightMargin=25, leftMargin=25, topMargin=25, bottomMargin=25,
    )

    styles = getSampleStyleSheet()

    # Custom Paragraph Styles
    title_style = ParagraphStyle("Title", fontSize=22, fontName="Helvetica-Bold", textColor=PRIMARY_NAVY)
    subtitle_style = ParagraphStyle("Sub", fontSize=10, textColor=colors.gray, letterSpacing=1)

    # Cell Text Style (to ensure text is readable over vibrant backgrounds)
    cell_body_style = ParagraphStyle("CellBody", fontSize=7, leading=8, alignment=1)  # alignment 1 is Center

    elements = []
    elements.append(Paragraph("IMS ENGINEERING COLLEGE", title_style))
    elements.append(Spacer(1, 10))
    elements.append(Paragraph(f"DEPARTMENT OF CS  •  CLASS: {class_group.name.upper()}", subtitle_style))
    elements.append(Spacer(1, 20))

    matrix = get_timetable_matrix(class_group)
    days_count = class_group.working_days
    periods = class_group.periods_per_day
    lunch = class_group.lunch_period
    day_labels = ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"]

    # ---------------- HEADER ----------------
    header = ["DAY"]
    for p in range(1, periods + 1):
        if lunch and p == lunch: header.append("LUNCH")
        header.append(f"P{p}")
    table_data = [header]

    # ---------------- BODY ----------------
    for d in range(days_count):
        row = [day_labels[d] if d < len(day_labels) else f"D{d + 1}"]
        for p in range(1, periods + 1):
            if lunch and p == lunch:
                row.append("REST")

            entries = matrix.get(d, {}).get(p, [])
            if not entries:
                row.append("")
                continue

            cell_lines = []
            for e in entries:
                subj = e.subject.name.upper()
                # Create a hierarchy: Bold subject, muted faculty/room
                txt = f"<b>{subj}</b><br/>{e.faculty.name}<br/>{e.room.name}"
                if e.batch:
                    # Highlighting the batch in a slightly different color or bold
                    txt += f"<br/><b>(B: {e.batch})</b>"

                cell_lines.append(Paragraph(txt, cell_body_style))

            row.append(cell_lines)
        table_data.append(row)

    # Table Setup
    col_width = doc.width / len(header)
    table = Table(table_data, colWidths=[col_width] * len(header))

    # ---------------- DYNAMIC STYLING ----------------
    style = TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('GRID', (0, 0), (-1, -1), 0.5, GRID_COLOR),
        # Header
        ('BACKGROUND', (0, 0), (-1, 0), PRIMARY_NAVY),
        ('TEXTCOLOR', (0, 0), (-1, 0), HEADER_TEXT),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 10),
        # Day Column
        ('BACKGROUND', (0, 1), (0, -1), DAY_COL_BG),
        ('TEXTCOLOR', (0, 1), (0, -1), PRIMARY_NAVY),
    ])

    # Loop through cells to apply vibrant background colors based on content
    for r_idx, row_content in enumerate(table_data):
        if r_idx == 0: continue  # Skip header

        for c_idx, cell_content in enumerate(row_content):
            if c_idx == 0: continue  # Skip Day column

            # 1. Check for Lunch
            if lunch and c_idx == header.index("LUNCH"):
                style.add('BACKGROUND', (c_idx, r_idx), (c_idx, r_idx), LUNCH_BG)
                continue

            # 2. Check for Content type
            # We look at the matrix data to see if it's a Lab or Theory
            # c_idx needs adjustment to match period count if lunch is in the middle
            actual_p = c_idx if (not lunch or c_idx < header.index("LUNCH")) else c_idx - 1

            entries = matrix.get(r_idx - 1, {}).get(actual_p, [])
            if entries:
                # Check if any entry in this slot is a LAB
                is_lab = any("LAB" in e.subject.name.upper() for e in entries)
                color = LAB_BG if is_lab else THEORY_BG
                style.add('BACKGROUND', (c_idx, r_idx), (c_idx, r_idx), color)
            else:
                style.add('BACKGROUND', (c_idx, r_idx), (c_idx, r_idx), EMPTY_BG)

    table.setStyle(style)
    elements.append(table)
    doc.build(elements)