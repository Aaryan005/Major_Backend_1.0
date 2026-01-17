from openpyxl import Workbook
from timetable.services.timetable_export_data import get_timetable_matrix


def export_timetable_excel(class_group, response):
    wb = Workbook()
    ws = wb.active
    ws.title = "Timetable"

    ws.append(["Day", "Period", "Batch", "Subject", "Faculty", "Room"])

    matrix = get_timetable_matrix(class_group)

    for day, periods in matrix.items():
        for period, entries in periods.items():
            for e in entries:
                ws.append([
                    day + 1,
                    period,
                    e.batch or "-",
                    e.subject.name,
                    e.faculty.name,
                    e.room.name,
                ])

    wb.save(response)
