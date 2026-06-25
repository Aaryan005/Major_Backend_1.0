from rest_framework.decorators import api_view, parser_classes, permission_classes
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.response import Response

from rest_framework.permissions import IsAuthenticated
from timetable.permissions import HasRole

from timetable.models import Subject
from .utils import read_file


@api_view(["POST"])
@parser_classes([MultiPartParser, FormParser])
@permission_classes([IsAuthenticated, HasRole])
def bulk_upload_subjects(request):

    file = request.FILES.get("file")

    if not file:
        return Response({"error": "File missing"}, status=400)

    df = read_file(file)

    success, duplicates, failed = 0, [], []

    for i, row in df.iterrows():

        try:
            name = str(row["name"]).strip()
            department = str(row["department"]).strip()

            if Subject.objects.filter(name__iexact=name).exists():
                duplicates.append({"row": i + 1, "name": name})
                continue

            Subject.objects.create(
                name=name,
                department=department
            )

            success += 1

        except Exception as e:
            failed.append({"row": i + 1, "reason": str(e)})

    return Response({
        "successCount": success,
        "duplicates": duplicates,
        "failedRows": failed
    })


bulk_upload_subjects.allowed_roles = ["admin"]