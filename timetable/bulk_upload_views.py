# from rest_framework.decorators import api_view, parser_classes, permission_classes
# from rest_framework.parsers import MultiPartParser, FormParser
# from rest_framework.response import Response
#
# import pandas as pd
# import io
# from io import BytesIO
#
# from django.http import HttpResponse
# from django.contrib.auth.models import User
#
# from timetable.models import (
#     Subject, Room, ClassGroup, Faculty, Student
# )
#
# from rest_framework.permissions import IsAuthenticated
# from timetable.permissions import HasRole
#
#
# # ============================================================
# # HELPER: READ CSV / EXCEL
# # ============================================================
#
# def read_file(file_obj):
#
#     name = getattr(file_obj, "name", "").lower()
#     data = file_obj.read()
#
#     try:
#         if name.endswith(".csv") or name.endswith(".txt"):
#             decoded = data.decode("utf-8")
#             df = pd.read_csv(io.StringIO(decoded))
#         else:
#             df = pd.read_excel(BytesIO(data))
#     except Exception as e:
#         raise ValueError(f"File read error: {str(e)}")
#
#     df.columns = [c.strip().lower() for c in df.columns]
#
#     return df
#
#
# # ============================================================
# # BULK UPLOAD SUBJECTS
# # ============================================================
#
# @api_view(["POST"])
# @parser_classes([MultiPartParser, FormParser])
# @permission_classes([IsAuthenticated, HasRole])
# def bulk_upload_subjects(request):
#
#     file = request.FILES.get("file")
#     if not file:
#         return Response({"error": "File missing"}, status=400)
#
#     df = read_file(file)
#
#     success, duplicates, failed = 0, [], []
#
#     for i, row in df.iterrows():
#         try:
#
#             name = str(row["name"]).strip()
#             code = str(row.get("code", "")).strip() or None
#             department = str(row["department"]).strip()
#             is_lab = bool(row.get("is_lab", False))
#
#             if Subject.objects.filter(name__iexact=name).exists():
#                 duplicates.append({"row": i + 1, "name": name})
#                 continue
#
#             Subject.objects.create(
#                 name=name,
#                 code=code,
#                 department=department,
#                 is_lab=is_lab
#             )
#
#             success += 1
#
#         except Exception as e:
#             failed.append({"row": i + 1, "reason": str(e)})
#
#     return Response({
#         "successCount": success,
#         "duplicates": duplicates,
#         "failedRows": failed
#     })
#
#
# bulk_upload_subjects.allowed_roles = ["admin"]
#
#
# # ============================================================
# # BULK UPLOAD ROOMS
# # ============================================================
#
# @api_view(["POST"])
# @parser_classes([MultiPartParser, FormParser])
# @permission_classes([IsAuthenticated, HasRole])
# def bulk_upload_rooms(request):
#
#     file = request.FILES.get("file")
#     if not file:
#         return Response({"error": "File missing"}, status=400)
#
#     df = read_file(file)
#
#     success, duplicates, failed = 0, [], []
#
#     for i, row in df.iterrows():
#
#         try:
#
#             name = str(row["room no."]).strip()
#             capacity = int(row["capacity"])
#
#             if Room.objects.filter(name__iexact=name).exists():
#                 duplicates.append({"row": i + 1, "room": name})
#                 continue
#
#             Room.objects.create(
#                 name=name,
#                 capacity=capacity,
#                 is_lab=str(row.get("is_lab", "false")).lower() == "true"
#             )
#
#             success += 1
#
#         except Exception as e:
#             failed.append({"row": i + 1, "reason": str(e)})
#
#     return Response({
#         "successCount": success,
#         "duplicates": duplicates,
#         "failedRows": failed
#     })
#
#
# bulk_upload_rooms.allowed_roles = ["admin"]
#
#
# # ============================================================
# # BULK UPLOAD CLASSES
# # ============================================================
#
# @api_view(["POST"])
# @parser_classes([MultiPartParser, FormParser])
# @permission_classes([IsAuthenticated, HasRole])
# def bulk_upload_classes(request):
#
#     file = request.FILES.get("file")
#     if not file:
#         return Response({"error": "File missing"}, status=400)
#
#     df = read_file(file)
#
#     success, duplicates, failed = 0, [], []
#
#     for i, row in df.iterrows():
#
#         try:
#
#             name = str(row["name"]).strip()
#
#             if ClassGroup.objects.filter(name__iexact=name).exists():
#                 duplicates.append({"row": i + 1, "name": name})
#                 continue
#
#             ClassGroup.objects.create(
#                 name=name,
#                 working_days=int(row.get("working_days", 5)),
#                 periods_per_day=int(row.get("periods_per_day", 6))
#             )
#
#             success += 1
#
#         except Exception as e:
#             failed.append({"row": i + 1, "reason": str(e)})
#
#     return Response({
#         "successCount": success,
#         "duplicates": duplicates,
#         "failedRows": failed
#     })
#
#
# bulk_upload_classes.allowed_roles = ["admin"]
#
#
# # ============================================================
# # BULK UPLOAD FACULTY (WITH LOGIN)
# # ============================================================
#
# @api_view(["POST"])
# @parser_classes([MultiPartParser, FormParser])
# @permission_classes([IsAuthenticated, HasRole])
# def bulk_upload_faculty(request):
#
#     file = request.FILES.get("file")
#     if not file:
#         return Response({"error": "File missing"}, status=400)
#
#     df = read_file(file)
#
#     success, duplicates, failed = 0, [], []
#
#     for i, row in df.iterrows():
#
#         try:
#
#             name = str(row["name of faculty"]).strip()
#             college_id = str(row["college id"]).strip()
#             department = str(row["department"]).strip()
#             email = str(row.get("email id", "")).strip()
#
#             raw_dob = row.get("dob")
#
#             dob = None
#             if pd.notna(raw_dob):
#                 dob = pd.to_datetime(raw_dob).date()
#
#             # ---------------------------------
#             # CREATE LOGIN USER
#             # ---------------------------------
#
#             user, created = User.objects.get_or_create(
#                 username=college_id
#             )
#
#             if created:
#
#                 if dob:
#                     password = dob.strftime("%d%m%Y")
#                 else:
#                     password = "123456"
#
#                 user.set_password(password)
#                 user.email = email
#                 user.save()
#
#             # ---------------------------------
#             # CREATE FACULTY
#             # ---------------------------------
#
#             Faculty.objects.update_or_create(
#                 college_id=college_id,
#                 defaults={
#                     "name": name,
#                     "department": department,
#                     "email": email,
#                     "date_of_birth": dob,
#                     "user": user,
#                     "must_change_password": True
#                 }
#             )
#
#             success += 1
#
#         except Exception as e:
#             failed.append({"row": i + 1, "reason": str(e)})
#
#     return Response({
#         "successCount": success,
#         "duplicates": duplicates,
#         "failedRows": failed
#     })
#
#
# bulk_upload_faculty.allowed_roles = ["admin"]
#
#
# # ============================================================
# # BULK UPLOAD STUDENTS (WITH LOGIN)
# # ============================================================
#
# @api_view(["POST"])
# @parser_classes([MultiPartParser, FormParser])
# @permission_classes([IsAuthenticated, HasRole])
# def bulk_upload_students(request):
#
#     file = request.FILES.get("file")
#     if not file:
#         return Response({"error": "File missing"}, status=400)
#
#     df = read_file(file)
#
#     success, duplicates, failed = 0, [], []
#
#     for i, row in df.iterrows():
#
#         try:
#
#             name = str(row["name"]).strip()
#             college_id = str(row["college_id"]).strip()
#             class_name = str(row["class_group"]).strip()
#
#             raw_dob = row.get("dob")
#
#             dob = None
#             if pd.notna(raw_dob):
#                 dob = pd.to_datetime(raw_dob).date()
#
#             class_group = ClassGroup.objects.get(name__iexact=class_name)
#
#             # ---------------------------------
#             # CREATE LOGIN USER
#             # ---------------------------------
#
#             user, created = User.objects.get_or_create(
#                 username=college_id
#             )
#
#             if created:
#
#                 if dob:
#                     password = dob.strftime("%d%m%Y")
#                 else:
#                     password = "123456"
#
#                 user.set_password(password)
#                 user.save()
#
#             # ---------------------------------
#             # CREATE STUDENT
#             # ---------------------------------
#
#             Student.objects.create(
#                 name=name,
#                 college_id=college_id,
#                 class_group=class_group,
#                 date_of_birth=dob,
#                 user=user,
#                 must_change_password=True
#             )
#
#             success += 1
#
#         except Exception as e:
#             failed.append({"row": i + 1, "reason": str(e)})
#
#     return Response({
#         "successCount": success,
#         "duplicates": duplicates,
#         "failedRows": failed
#     })
#
#
# bulk_upload_students.allowed_roles = ["admin"]
#
# # ============================================================
# # DOWNLOAD TEMPLATE FILES
# # ============================================================
#
# @api_view(["GET"])
# def download_template(request, type):
#
#     templates = {
#
#         "subjects": "name,code,department,is_lab\n",
#
#         "classes": "name,working_days,periods_per_day\n",
#
#         "rooms": "room no.,capacity,is_lab,working projector\n",
#
#         "faculty": "name of faculty,college id,department,email id,dob\n",
#
#         "students": "name,college_id,email,class_group,dob\n"
#     }
#
#     type = type.lower()
#
#     if type not in templates:
#         return Response({"error": "Invalid template type"}, status=400)
#
#     response = HttpResponse(
#         templates[type],
#         content_type="text/csv"
#     )
#
#     response["Content-Disposition"] = f'attachment; filename="{type}_template.csv"'
#
#     return response