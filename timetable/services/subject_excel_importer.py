import pandas as pd
from django.db import transaction
from timetable.models import Subject


REQUIRED_COLUMNS = {
    "subject code",
    "subject name",
    "department",
}

OPTIONAL_COLUMNS = {
    "is lab",
}


class SubjectExcelImporter:
    """
    Imports Subject master data from Excel.
    Excel is treated as SOURCE OF TRUTH.
    """

    @staticmethod
    def import_subjects(file):
        try:
            df = pd.read_excel(file, sheet_name="Subjects")
        except Exception:
            raise ValueError(
                "Invalid Excel file or missing 'Subjects' sheet"
            )

        # Normalize column headers
        df.columns = [c.strip().lower() for c in df.columns]

        # Validate required columns
        missing = REQUIRED_COLUMNS - set(df.columns)
        if missing:
            raise ValueError(
                f"Missing required columns: {', '.join(missing)}"
            )

        errors = []
        subject_objects = []

        for index, row in df.iterrows():
            row_num = index + 2  # Excel row number

            code = row.get("subject code")
            name = row.get("subject name")
            department = row.get("department")

            if pd.isna(code):
                errors.append(f"Row {row_num}: Subject Code is required")
                continue

            if pd.isna(name):
                errors.append(f"Row {row_num}: Subject Name is required")
                continue

            if pd.isna(department):
                errors.append(f"Row {row_num}: Department is required")
                continue

            is_lab = False
            if "is lab" in df.columns:
                value = row.get("is lab")
                if not pd.isna(value):
                    is_lab = str(value).strip().lower() in (
                        "yes", "true", "1", "lab"
                    )

            subject_objects.append(
                Subject(
                    code=str(code).strip().upper(),
                    name=str(name).strip().upper(),
                    department=str(department).strip().upper(),
                    is_lab=is_lab,
                )
            )

        # Fail fast if ANY error exists
        if errors:
            raise ValueError(errors)

        # Atomic overwrite
        with transaction.atomic():
            Subject.objects.all().delete()
            Subject.objects.bulk_create(subject_objects)

        return len(subject_objects)
