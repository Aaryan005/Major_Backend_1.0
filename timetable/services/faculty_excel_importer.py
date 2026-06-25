import pandas as pd
from django.db import transaction
from timetable.models import Faculty


REQUIRED_COLUMNS = {
    "college id",
    "faculty name",
    "department",
}


class FacultyExcelImporter:

    @staticmethod
    def import_faculty(file):
        try:
            df = pd.read_excel(file, sheet_name="Faculty")
        except Exception:
            raise ValueError("Invalid Excel file or missing 'Faculty' sheet")

        df.columns = [c.strip().lower() for c in df.columns]

        missing = REQUIRED_COLUMNS - set(df.columns)
        if missing:
            raise ValueError(f"Missing columns: {', '.join(missing)}")

        errors = []
        faculty_objects = []

        for index, row in df.iterrows():
            row_num = index + 2  # Excel row number

            if pd.isna(row["college id"]) or pd.isna(row["faculty name"]):
                errors.append(
                    f"Row {row_num}: College ID and Faculty Name are required"
                )
                continue

            faculty_objects.append(
                Faculty(
                    college_id=str(row["college id"]).strip(),
                    name=str(row["faculty name"]).strip(),
                    department=str(row["department"]).strip(),
                )
            )

        if errors:
            raise ValueError(errors)

        with transaction.atomic():
            Faculty.objects.all().delete()
            Faculty.objects.bulk_create(faculty_objects)

        return len(faculty_objects)
