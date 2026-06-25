from rest_framework.decorators import api_view, parser_classes, permission_classes
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.response import Response

from rest_framework.permissions import IsAuthenticated
from timetable.permissions import HasRole

from timetable.models import Room
from .utils import read_file

import pandas as pd


@api_view(["POST"])
@parser_classes([MultiPartParser, FormParser])
@permission_classes([IsAuthenticated, HasRole])
def bulk_upload_rooms(request):

    file = request.FILES.get("file")

    if not file:
        return Response({"error": "File missing"}, status=400)

    df = read_file(file)

    success = 0
    duplicates = []
    failed = []

    for i, row in df.iterrows():

        try:

            raw_name = row.get("room no.")

            if pd.isna(raw_name):
                failed.append({
                    "row": i + 1,
                    "reason": "Room number empty"
                })
                continue

            name = str(raw_name).strip()

            raw_capacity = row.get("capacity")

            if pd.isna(raw_capacity):
                failed.append({
                    "row": i + 1,
                    "reason": "Capacity missing"
                })
                continue

            capacity = int(raw_capacity)

            is_lab = str(row.get("is_lab", "false")).lower() in ["true", "1", "yes"]
            has_projector = str(row.get("working projector", "false")).lower() in ["true", "1", "yes"]

            if Room.objects.filter(name__iexact=name).exists():
                duplicates.append({
                    "row": i + 1,
                    "room": name
                })
                continue

            Room.objects.create(
                name=name,
                capacity=capacity,
                is_lab=is_lab,
                has_projector=has_projector,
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


bulk_upload_rooms.allowed_roles = ["admin"]