from docx import Document
from timetable.services.timetable_export_data import get_timetable_matrix


def export_timetable_word(class_group, response):
    doc = Document()
    doc.add_heading(f"Timetable: {class_group.name}", level=1)

    matrix = get_timetable_matrix(class_group)

    for day, periods in matrix.items():
        doc.add_heading(f"Day {day + 1}", level=2)

        table = doc.add_table(rows=1, cols=5)
        hdr = table.rows[0].cells
        hdr[0].text = "Period"
        hdr[1].text = "Batch"
        hdr[2].text = "Subject"
        hdr[3].text = "Faculty"
        hdr[4].text = "Room"

        for period, entries in periods.items():
            for e in entries:
                row = table.add_row().cells
                row[0].text = str(period)
                row[1].text = str(e.batch or "-")
                row[2].text = e.subject.name
                row[3].text = e.faculty.name
                row[4].text = e.room.name

    doc.save(response)
