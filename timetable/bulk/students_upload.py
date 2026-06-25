from rest_framework.decorators import api_view, parser_classes, permission_classes
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.response import Response

from rest_framework.permissions import IsAuthenticated
from timetable.permissions import HasRole

from timetable.models import Student, ClassGroup
from .utils import read_file

import pandas as pd


@api_view(["POST"])
@parser_classes([MultiPartParser, FormParser])
@permission_classes([IsAuthenticated, HasRole])
def bulk_upload_students(request):

    file = request.FILES.get("file")

    if not file:
        return Response({"error": "File missing"}, status=400)

    df = read_file(file)

    success, duplicates, failed = 0, [], []

    for i, row in df.iterrows():

        try:

            name = str(row["name"]).strip()
            college_id = str(row["college_id"]).strip()
            class_name = str(row["class_group"]).strip()
            email = str(row.get("email", "")).strip()

            # ✅ Prevent empty college_id
            if not college_id:
                failed.append({
                    "row": i + 1,
                    "reason": "college_id missing"
                })
                continue

            raw_dob = row.get("dob")

            dob = None
            if pd.notna(raw_dob):
                dob = pd.to_datetime(raw_dob).date()

            # --------------------------------
            # FIND CLASS
            # --------------------------------
            class_group = ClassGroup.objects.filter(name__iexact=class_name).first()

            if not class_group:
                failed.append({
                    "row": i + 1,
                    "reason": f"Class '{class_name}' not found"
                })
                continue

            # --------------------------------
            # CREATE STUDENT ONLY
            # --------------------------------
            if Student.objects.filter(college_id=college_id).exists():
                duplicates.append({
                    "row": i + 1,
                    "college_id": college_id
                })
                continue

            Student.objects.create(
                name=name,
                college_id=college_id,
                email=email,
                batch=row.get("batch", 0),
                roll_number=row.get("roll_number", ""),
                class_group=class_group,
                dob=dob  # ✅ ADD THIS LINE
            )

            success += 1

        except Exception as e:
            failed.append({
                "row": i + 1,
                "reason": str(e)
            })

    return Response({
        "successCount": success,
        "duplicates": duplicates,
        "failedRows": failed
    })


bulk_upload_students.allowed_roles = ["admin"]