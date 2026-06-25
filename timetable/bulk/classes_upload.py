from rest_framework.decorators import api_view, parser_classes, permission_classes
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.response import Response

from rest_framework.permissions import IsAuthenticated
from timetable.permissions import HasRole

from timetable.models import ClassGroup
from .utils import read_file

import pandas as pd


@api_view(["POST"])
@parser_classes([MultiPartParser, FormParser])
@permission_classes([IsAuthenticated, HasRole])
def bulk_upload_classes(request):

    file = request.FILES.get("file")

    if not file:
        return Response({"error": "File missing"}, status=400)

    df = read_file(file)

    success = 0
    duplicates = []
    failed = []

    for i, row in df.iterrows():

        try:

            name = str(row.get("name")).strip()

            if not name:
                failed.append({
                    "row": i + 1,
                    "reason": "Class name missing"
                })
                continue

            if ClassGroup.objects.filter(name__iexact=name).exists():
                duplicates.append({
                    "row": i + 1,
                    "name": name
                })
                continue

            raw_lunch = row.get("lunch_period")

            if pd.isna(raw_lunch):
                lunch_period = None
            else:
                lunch_period = int(raw_lunch)

            ClassGroup.objects.create(
                name=name,
                working_days=int(row.get("working_days", 5)),
                periods_per_day=int(row.get("periods_per_day", 6)),
                lunch_period=lunch_period,
                is_active=True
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


bulk_upload_classes.allowed_roles = ["admin"]