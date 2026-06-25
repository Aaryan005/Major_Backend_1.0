from rest_framework.decorators import api_view, parser_classes, permission_classes
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.response import Response

from rest_framework.permissions import IsAuthenticated
from timetable.permissions import HasRole

from timetable.models import Faculty
from .utils import read_file

import pandas as pd


@api_view(["POST"])
@parser_classes([MultiPartParser, FormParser])
@permission_classes([IsAuthenticated, HasRole])
def bulk_upload_faculty(request):

    file = request.FILES.get("file")

    if not file:
        return Response({"error": "File missing"}, status=400)

    df = read_file(file)

    success, duplicates, failed = 0, [], []

    for i, row in df.iterrows():

        try:

            name = str(row["name of faculty"]).strip()
            college_id = str(row["college id"]).strip()
            department = str(row["department"]).strip()
            email = str(row.get("email id", "")).strip()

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
            # CREATE / UPDATE FACULTY ONLY
            # --------------------------------
            Faculty.objects.update_or_create(
                college_id=college_id,
                defaults={
                    "name": name,
                    "department": department,
                    "email": email,
                    "date_of_birth": dob,
                }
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


bulk_upload_faculty.allowed_roles = ["admin"]