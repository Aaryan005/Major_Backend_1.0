# File: timetable/views/bulk_upload_views.py

from rest_framework.decorators import api_view, parser_classes, permission_classes
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.response import Response

import pandas as pd
import io
from io import BytesIO

from django.contrib.auth.models import User
from django.http import HttpResponse

from timetable.models import (
    Subject, Room, ClassGroup, Faculty, Student,
    UserProfile, UserRole
)

from timetable.permissions import IsAdmin

# ============================================================
# HELPER: Read CSV / Excel
# ============================================================
def read_file(file_obj):
    name = getattr(file_obj, "name", "").lower()
    data = file_obj.read()

    try:
        if name.endswith(".csv") or name.endswith(".txt"):
            decoded = data.decode("utf-8")
            df = pd.read_csv(io.StringIO(decoded))
        else:
            df = pd.read_excel(BytesIO(data))
    except Exception as e:
        raise ValueError(f"File read error: {str(e)}")

    df.columns = [c.strip().lower() for c in df.columns]
    return df


# ============================================================
# Helper: Create User + Profile + Role
# ============================================================
def create_user_with_profile(college_id, dob, role):
    user, created = User.objects.get_or_create(username=college_id)

    try:
        password = dob.strftime("%d%m%Y")
    except Exception:
        password = "password123"

    user.set_password(password)
    user.save()

    # Set role
    UserRole.objects.update_or_create(user=user, defaults={"role": role})

    # Create or update profile
    UserProfile.objects.update_or_create(
        user=user,
        defaults={
            "college_id": college_id,
            "dob": dob,
            "is_first_login": True
        }
    )

    return user


# ============================================================
# BULK UPLOAD — SUBJECTS
# ============================================================
@api_view(["POST"])
@parser_classes([MultiPartParser, FormParser])
@permission_classes([IsAdmin])
def bulk_upload_subjects(request):
    file = request.FILES.get("file")
    if not file:
        return Response({"error": "File missing"}, status=400)

    try:
        df = read_file(file)
    except Exception as e:
        return Response({"error": str(e)}, status=400)

    success, duplicates, failed = 0, [], []

    for i, row in df.iterrows():
        name = str(row.get("name", "")).strip()
        code = str(row.get("code", "")).strip() or None

        if not name:
            failed.append({"row": i + 1, "reason": "Name missing"})
            continue

        if Subject.objects.filter(name__iexact=name).exists():
            duplicates.append({"row": i + 1, "name": name})
            continue

        Subject.objects.create(name=name, code=code)
        success += 1

    return Response({
        "successCount": success,
        "duplicates": duplicates,
        "failedRows": failed
    })


# ============================================================
# BULK UPLOAD — ROOMS
# ============================================================
@api_view(["POST"])
@parser_classes([MultiPartParser, FormParser])
@permission_classes([IsAdmin])
def bulk_upload_rooms(request):
    file = request.FILES.get("file")
    if not file:
        return Response({"error": "File missing"}, status=400)

    try:
        df = read_file(file)
    except Exception as e:
        return Response({"error": str(e)}, status=400)

    success, duplicates, failed = 0, [], []

    for i, row in df.iterrows():
        name = str(row.get("name", "")).strip()
        capacity = row.get("capacity")

        if not name or capacity is None:
            failed.append({"row": i + 1, "reason": "Missing name/capacity"})
            continue

        if Room.objects.filter(name__iexact=name).exists():
            duplicates.append({"row": i + 1, "name": name})
            continue

        try:
            Room.objects.create(name=name, capacity=int(capacity))
            success += 1
        except Exception as e:
            failed.append({"row": i + 1, "reason": str(e)})

    return Response({
        "successCount": success,
        "duplicates": duplicates,
        "failedRows": failed
    })


# ============================================================
# BULK UPLOAD — CLASSES
# ============================================================
@api_view(["POST"])
@parser_classes([MultiPartParser, FormParser])
@permission_classes([IsAdmin])
def bulk_upload_classes(request):
    file = request.FILES.get("file")
    if not file:
        return Response({"error": "File missing"}, status=400)

    try:
        df = read_file(file)
    except Exception as e:
        return Response({"error": str(e)}, status=400)

    success, duplicates, failed = 0, [], []

    for i, row in df.iterrows():
        name = str(row.get("name", "")).strip()
        strength = row.get("strength")

        if not name or strength is None:
            failed.append({"row": i + 1, "reason": "Missing name/strength"})
            continue

        if ClassGroup.objects.filter(name__iexact=name).exists():
            duplicates.append({"row": i + 1, "name": name})
            continue

        ClassGroup.objects.create(name=name, strength=int(strength))
        success += 1

    return Response({
        "successCount": success,
        "duplicates": duplicates,
        "failedRows": failed
    })


# ============================================================
# BULK UPLOAD — FACULTY
# ============================================================
@api_view(["POST"])
@parser_classes([MultiPartParser, FormParser])
@permission_classes([IsAdmin])
def bulk_upload_faculty(request):
    file = request.FILES.get("file")
    if not file:
        return Response({"error": "File missing"}, status=400)

    try:
        df = read_file(file)
    except Exception as e:
        return Response({"error": str(e)}, status=400)

    success, duplicates, failed = 0, [], []

    for i, row in df.iterrows():
        name = str(row.get("name", "")).strip()
        college_id = str(row.get("college_id", "")).strip()
        dob_raw = row.get("dob", "")
        subjects_raw = str(row.get("subjects", "")).strip()

        if not name or not college_id or not dob_raw:
            failed.append({"row": i + 1, "reason": "Missing required fields"})
            continue

        if Faculty.objects.filter(college_id__iexact=college_id).exists():
            duplicates.append({"row": i + 1, "college_id": college_id})
            continue

        try:
            dob = pd.to_datetime(dob_raw).date()
        except Exception:
            failed.append({"row": i + 1, "reason": "Invalid DOB"})
            continue

        create_user_with_profile(college_id, dob, "faculty")

        faculty = Faculty.objects.create(name=name, college_id=college_id)

        if subjects_raw:
            subject_names = [s.strip().upper() for s in subjects_raw.split(",")]
            for sub in subject_names:
                subj, _ = Subject.objects.get_or_create(name=sub)
                faculty.subjects.add(subj)

        success += 1

    return Response({
        "successCount": success,
        "duplicates": duplicates,
        "failedRows": failed
    })


# ============================================================
# BULK UPLOAD — STUDENTS
# ============================================================
@api_view(["POST"])
@parser_classes([MultiPartParser, FormParser])
@permission_classes([IsAdmin])
def bulk_upload_students(request):
    file = request.FILES.get("file")
    if not file:
        return Response({"error": "File missing"}, status=400)

    try:
        df = read_file(file)
    except Exception as e:
        return Response({"error": str(e)}, status=400)

    success, duplicates, failed = 0, [], []

    for i, row in df.iterrows():
        name = str(row.get("name", "")).strip()
        college_id = str(row.get("college_id", "")).strip()
        email = str(row.get("email", "")).strip()
        class_name = str(row.get("class_group", "")).strip()
        dob_raw = row.get("dob", "")

        if not name or not college_id or not class_name or not dob_raw:
            failed.append({"row": i + 1, "reason": "Missing required fields"})
            continue

        if Student.objects.filter(college_id__iexact=college_id).exists():
            duplicates.append({"row": i + 1, "college_id": college_id})
            continue

        try:
            dob = pd.to_datetime(dob_raw).date()
        except Exception:
            failed.append({"row": i + 1, "reason": "Invalid DOB"})
            continue

        try:
            class_group = ClassGroup.objects.get(name__iexact=class_name)
        except ClassGroup.DoesNotExist:
            failed.append({"row": i + 1, "reason": f"Class not found: {class_name}"})
            continue

        create_user_with_profile(college_id, dob, "sr")

        Student.objects.create(
            name=name,
            college_id=college_id,
            email=email or None,
            class_group=class_group
        )

        success += 1

    return Response({
        "successCount": success,
        "duplicates": duplicates,
        "failedRows": failed
    })


# ============================================================
# DOWNLOAD TEMPLATE
# ============================================================
@api_view(["GET"])
def download_template(request, type):
    templates = {
        "faculty": "name,college_id,dob,subjects\n",
        "students": "name,college_id,dob,email,class_group\n",
        "rooms": "name,capacity\n",
        "classes": "name,strength\n",
        "subjects": "name,code\n",
    }

    type = type.lower()

    if type not in templates:
        return Response({"error": "Invalid template type"}, status=400)

    response = HttpResponse(
        templates[type],
        content_type="text/csv"
    )
    response['Content-Disposition'] = f'attachment; filename="{type}_template.csv"'
    return response
