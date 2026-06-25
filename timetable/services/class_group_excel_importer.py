import pandas as pd
from django.db import transaction
from timetable.models import ClassGroup


REQUIRED_COLUMNS = {
    "class name",
    "strength",
}

OPTIONAL_COLUMNS = {
    "working days",
    "periods per day",
    "lunch period",
}


class ClassGroupExcelImporter:
    """
    Imports ClassGroup master data from Excel.
    Excel is treated as SOURCE OF TRUTH.
    """

    @staticmethod
    def import_classes(file):
        try:
            df = pd.read_excel(file, sheet_name="Classes")
        except Exception:
            raise ValueError(
                "Invalid Excel file or missing 'Classes' sheet"
            )

        # Normalize headers
        df.columns = [c.strip().lower() for c in df.columns]

        # Validate required columns
        missing = REQUIRED_COLUMNS - set(df.columns)
        if missing:
            raise ValueError(
                f"Missing required columns: {', '.join(missing)}"
            )

        errors = []
        class_objects = []

        for index, row in df.iterrows():
            row_num = index + 2  # Excel row number (1-based + header)

            class_name = row.get("class name")
            strength = row.get("strength")

            if pd.isna(class_name):
                errors.append(f"Row {row_num}: Class name is required")
                continue

            if pd.isna(strength) or int(strength) <= 0:
                errors.append(
                    f"Row {row_num}: Strength must be a positive number"
                )
                continue

            working_days = int(
                row.get("working days", 5) or 5
            )
            periods_per_day = int(
                row.get("periods per day", 6) or 6
            )
            lunch_period = row.get("lunch period")

            if working_days <= 0:
                errors.append(
                    f"Row {row_num}: Working days must be > 0"
                )
                continue

            if periods_per_day <= 0:
                errors.append(
                    f"Row {row_num}: Periods per day must be > 0"
                )
                continue

            if not pd.isna(lunch_period):
                lunch_period = int(lunch_period)
                if lunch_period >= periods_per_day:
                    errors.append(
                        f"Row {row_num}: Lunch period must be < periods per day"
                    )
                    continue
            else:
                lunch_period = None

            class_objects.append(
                ClassGroup(
                    name=str(class_name).strip().upper(),
                    strength=int(strength),
                    working_days=working_days,
                    periods_per_day=periods_per_day,
                    lunch_period=lunch_period,
                )
            )

        # If ANY error → fail completely
        if errors:
            raise ValueError(errors)

        # Atomic overwrite
        with transaction.atomic():
            ClassGroup.objects.all().delete()
            ClassGroup.objects.bulk_create(class_objects)

        return len(class_objects)
