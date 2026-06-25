from rest_framework import viewsets, permissions, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.generics import ListCreateAPIView, RetrieveUpdateDestroyAPIView
from rest_framework.decorators import api_view, permission_classes
from django_filters.rest_framework import DjangoFilterBackend
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.contrib.auth import get_user_model
from rest_framework.generics import ListAPIView
from rest_framework.permissions import AllowAny



from timetable.models import (
    Subject, Room, ClassGroup, Faculty, Student,
    TimetableEntry, ClassSubjectAssignment, ClassCoordinator,
    TimetableEditLog, UserProfile
)

from timetable.serializers import (
    SubjectSerializer, RoomSerializer, ClassGroupSerializer,
    FacultySerializer, StudentSerializer, TimetableEntrySerializer,
    ClassSubjectAssignmentSerializer, ClassCoordinatorSerializer,
    MyTokenObtainPairSerializer
)

from timetable.permissions import HasRole


from timetable.services.faculty_swap_service import (
    swap_faculty_for_class_subject
)


# ✅ CORRECT IMPORT
from timetable.services.timetable_generator import HybridGlobalOptimizerV4

from rest_framework_simplejwt.views import TokenObtainPairView

from . import models

User = get_user_model()

# =============================================================================
# SUBJECT CRUD
# =============================================================================
from rest_framework import viewsets, permissions

class SubjectViewSet(viewsets.ModelViewSet):
    """
    Subject Master CRUD.
    Used before Load Balance upload.
    """

    queryset = Subject.objects.all()
    serializer_class = SubjectSerializer
    permission_classes = [permissions.IsAuthenticated, HasRole]
    allowed_roles = ["admin"]

    def get_queryset(self):
        queryset = super().get_queryset()
        is_active = self.request.query_params.get("is_active")

        if is_active is not None:
            queryset = queryset.filter(is_active=is_active.lower() == "true")

        return queryset



# =============================================================================
# ROOM CRUD
# =============================================================================
class RoomViewSet(viewsets.ModelViewSet):
    queryset = Room.objects.all()
    serializer_class = RoomSerializer
    permission_classes = [permissions.IsAuthenticated, HasRole]
    allowed_roles = ["admin"]


# =============================================================================
# CLASS GROUP CRUD
# =============================================================================


class ClassGroupViewSet(viewsets.ModelViewSet):
    """
    CRUD for ClassGroup.
    Controls timetable structure per class.
    """

    queryset = ClassGroup.objects.all()
    serializer_class = ClassGroupSerializer
    permission_classes = [permissions.IsAuthenticated, HasRole]
    allowed_roles = ["admin", "coordinator"]

    def get_queryset(self):
        queryset = super().get_queryset()
        is_active = self.request.query_params.get("is_active")

        if is_active is not None:
            queryset = queryset.filter(is_active=is_active.lower() == "true")

        return queryset



# =============================================================================
# FACULTY CRUD
# =============================================================================


class FacultyViewSet(viewsets.ModelViewSet):
    """
    Faculty CRUD API.
    Faculty = identity + availability only.
    Subjects & load are handled elsewhere.
    """

    queryset = Faculty.objects.all()
    serializer_class = FacultySerializer
    permission_classes = [permissions.IsAuthenticated, HasRole]
    allowed_roles = ["admin"]

    def get_queryset(self):
        """
        Optionally filter only active faculty.
        """
        queryset = super().get_queryset()
        is_active = self.request.query_params.get("is_active")

        if is_active is not None:
            queryset = queryset.filter(is_active=is_active.lower() == "true")

        return queryset


# =============================================================================
# STUDENT CRUD
# =============================================================================
class StudentViewSet(viewsets.ModelViewSet):
    queryset = Student.objects.all().order_by("name")
    serializer_class = StudentSerializer
    permission_classes = [permissions.IsAuthenticated, HasRole]
    allowed_roles = ["admin", "coordinator", "hod"]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["class_group", "college_id"]


# =============================================================================
# CLASS–SUBJECT ASSIGNMENT (WITH HOURS/WEEK)
# =============================================================================
class ClassSubjectAssignmentViewSet(viewsets.ModelViewSet):
    queryset = ClassSubjectAssignment.objects.all()
    serializer_class = ClassSubjectAssignmentSerializer
    permission_classes = [permissions.IsAuthenticated, HasRole]
    allowed_roles = ["admin", "coordinator"]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["class_group"]


# =============================================================================
# TIMETABLE ENTRY CRUD (MANUAL EDIT + AUDIT)
# =============================================================================
class TimetableEntryViewSet(viewsets.ModelViewSet):
    queryset = TimetableEntry.objects.all().order_by("day", "period")
    serializer_class = TimetableEntrySerializer
    permission_classes = [permissions.IsAuthenticated, HasRole]
    allowed_roles = ["admin", "coordinator"]

    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["class_group"]

    # -------------------------------------------------
    # PREVENT UPDATE IF TIMETABLE IS LOCKED
    # -------------------------------------------------
    def update(self, request, *args, **kwargs):
        entry = self.get_object()

        if entry.locked:
            return Response(
                {"detail": "Timetable is locked and cannot be modified."},
                status=status.HTTP_403_FORBIDDEN
            )

        return super().update(request, *args, **kwargs)

    # -------------------------------------------------
    # AUDIT LOGGING ON UPDATE
    # -------------------------------------------------
    def perform_update(self, serializer):
        entry = self.get_object()

        previous_state = {
            "subject": entry.subject_id,
            "faculty": entry.faculty_id,
            "room": entry.room_id,
            "locked": entry.locked,
        }

        updated_entry = serializer.save()

        TimetableEditLog.objects.create(
            entry=updated_entry,
            edited_by=self.request.user,
            previous_state=previous_state,
            new_state={
                "subject": updated_entry.subject_id,
                "faculty": updated_entry.faculty_id,
                "room": updated_entry.room_id,
                "locked": updated_entry.locked,
            },
            reason=self.request.data.get("reason", "")
        )




    def partial_update(self, request, *args, **kwargs):
        entry = self.get_object()

        if entry.locked:
            return Response(
            {"detail": "Timetable is locked and cannot be modified."},
            status=status.HTTP_403_FORBIDDEN
        )

        return super().partial_update(request, *args, **kwargs)


# =============================================================================
# GENERATE TIMETABLE (SINGLE / ALL CLASSES)
# =============================================================================
class GenerateTimetableView(APIView):
    permission_classes = [permissions.IsAuthenticated, HasRole]
    allowed_roles = ["admin", "coordinator"]

    def post(self, request):

        try:


            generator = HybridGlobalOptimizerV4()
            generator.generate()

            return Response({
                "status": "success",
                "message": "Timetable generated successfully"
            })

        except Exception as e:
            return Response({
                "status": "error",
                "message": str(e)
            }, status=400)




# =============================================================================
# ASSIGN SUBJECTS TO CLASS (WITH HOURS/WEEK)
# =============================================================================
class AssignSubjectsToClassView(APIView):
    permission_classes = [permissions.IsAuthenticated, HasRole]
    allowed_roles = ["admin", "coordinator"]

    def post(self, request):
        class_id = request.data.get("class_id")
        subjects = request.data.get("subjects", [])
        """
        subjects = [
            { "id": 1, "hours_per_week": 4 },
            { "id": 2, "hours_per_week": 3 }
        ]
        """

        if not class_id:
            return Response({"error": "class_id is required"}, status=400)

        class_obj = get_object_or_404(ClassGroup, pk=class_id)

        with transaction.atomic():
            ClassSubjectAssignment.objects.filter(
                class_group=class_obj
            ).delete()

            assignments = []
            for item in subjects:
                sid = item.get("id")
                hours = item.get("hours_per_week", 0)

                if not sid or hours <= 0:
                    continue

                assignments.append(
                    ClassSubjectAssignment(
                        class_group=class_obj,
                        subject_id=sid,
                        hours_per_week=hours,
                    )
                )

            ClassSubjectAssignment.objects.bulk_create(assignments)

        return Response({
            "status": "success",
            "class_group": class_obj.id,
            "assigned_subjects": subjects
        })


class AddSingleSubjectToClassView(APIView):
    permission_classes = [permissions.IsAuthenticated, HasRole]
    allowed_roles = ["admin", "coordinator"]

    def post(self, request):
        class_id = request.data.get("class_id")
        subject_id = request.data.get("subject_id")
        hours = request.data.get("hours_per_week", 1)

        if not class_id or not subject_id:
            return Response({"error": "Invalid data"}, status=400)

        obj, created = ClassSubjectAssignment.objects.update_or_create(
            class_group_id=class_id,
            subject_id=subject_id,
            defaults={"hours_per_week": hours},
        )

        return Response({
            "status": "success",
            "created": created,
        })


class DeleteSingleSubjectFromClassView(APIView):
    permission_classes = [permissions.IsAuthenticated, HasRole]
    allowed_roles = ["admin", "coordinator"]

    def delete(self, request):
        assignment_id = request.query_params.get("assignment_id")

        if not assignment_id:
            return Response(
                {"error": "assignment_id is required"},
                status=status.HTTP_400_BAD_REQUEST
            )

        assignment = get_object_or_404(
            ClassSubjectAssignment,
            id=assignment_id
        )

        assignment.delete()

        return Response({"status": "deleted"}, status=200)



# =============================================================================
# COORDINATOR CRUD
# =============================================================================
class CoordinatorListCreateView(ListCreateAPIView):
    queryset = ClassCoordinator.objects.all()
    serializer_class = ClassCoordinatorSerializer
    permission_classes = [permissions.IsAuthenticated, HasRole]
    allowed_roles = ["admin"]


class CoordinatorDetailView(RetrieveUpdateDestroyAPIView):
    queryset = ClassCoordinator.objects.all()
    serializer_class = ClassCoordinatorSerializer
    permission_classes = [permissions.IsAuthenticated, HasRole]
    allowed_roles = ["admin"]


# =============================================================================
# JWT LOGIN
# =============================================================================
class MyTokenObtainPairView(TokenObtainPairView):
    serializer_class = MyTokenObtainPairSerializer
    permission_classes = [permissions.AllowAny]


# =============================================================================
# CHANGE PASSWORD
# =============================================================================
class ChangePasswordView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):

        user = request.user
        old = request.data.get("old_password")
        new = request.data.get("new_password")

        if not old or not new:
            return Response(
                {"detail": "old_password and new_password required."},
                status=400
            )

        if not user.check_password(old):
            return Response(
                {"detail": "Old password incorrect."},
                status=400
            )

        if len(new) < 6:
            return Response(
                {"detail": "Password must be at least 6 characters."},
                status=400
            )

        user.set_password(new)
        user.save()

        profile = user.profile
        profile.is_first_login = False
        profile.save()

        return Response({"detail": "Password changed successfully."})
# =============================================================================
# RESET PASSWORD
# =============================================================================
class ResetPasswordView(APIView):
    permission_classes = [permissions.IsAuthenticated, HasRole]
    allowed_roles = ["admin", "coordinator"]

    def post(self, request, pk):
        target_user = get_object_or_404(User, pk=pk)
        profile = getattr(target_user, "profile", None)

        if not profile or not profile.dob:
            return Response({"detail": "User DOB not available."}, status=400)

        dob_pwd = profile.dob.strftime("%d%m%Y")
        target_user.set_password(dob_pwd)
        target_user.save()

        profile.is_first_login = True
        profile.save()

        return Response({"detail": "Password reset to DOB successfully."})


# =============================================================================
# DASHBOARD STATS
# =============================================================================
@api_view(['GET'])
def dashboard_stats(request):
    return Response({
        "classes": ClassGroup.objects.count(),
        "faculties": Faculty.objects.count(),
        "subjects": Subject.objects.count(),
        "rooms": Room.objects.count(),
        "students": Student.objects.count(),
    })


# =============================================================================
# UPLOAD PROFILE IMAGE
# =============================================================================
@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def upload_profile_image(request):
    profile = request.user.profile

    if "image" not in request.FILES:
        return Response({"error": "No image uploaded"}, status=400)

    profile.profile_image = request.FILES["image"]
    profile.save()

    return Response({
        "status": "success",
        "image_url": profile.profile_image.url
    })




class ConfirmTimetableView(APIView):
    permission_classes = [permissions.IsAuthenticated, HasRole]
    allowed_roles = ["admin", "coordinator"]

    def post(self, request):
        class_id = request.data.get("class_id")

        if not class_id:
            return Response(
                {"error": "class_id is required"},
                status=status.HTTP_400_BAD_REQUEST
            )

        TimetableEntry.objects.filter(
            class_group_id=class_id
        ).update(locked=True)

        return Response(
            {"message": "Timetable confirmed and locked"},
            status=200
        )





@api_view(["GET"])
@permission_classes([permissions.IsAuthenticated])
def get_timetable(request, class_id):
    class_group = get_object_or_404(ClassGroup, id=class_id)

    entries = TimetableEntry.objects.filter(
        class_group=class_group
    ).order_by("day", "period")

    return Response({
        "working_days": class_group.working_days,
        "periods_per_day": class_group.periods_per_day,
        "lunch_period": class_group.lunch_period,
        "entries": TimetableEntrySerializer(entries, many=True).data,
    })





from django.http import HttpResponse
from timetable.services.export_pdf import export_timetable_pdf
from timetable.services.export_word import export_timetable_word
from timetable.services.export_excel import export_timetable_excel
from timetable.models import ClassGroup


def export_timetable(request, class_id):
    format = request.GET.get("format")

    class_group = ClassGroup.objects.get(id=class_id)

    if format == "pdf":
        response = HttpResponse(content_type="application/pdf")
        response["Content-Disposition"] = f'attachment; filename="timetable.pdf"'
        export_timetable_pdf(class_group, response)

    elif format == "word":
        response = HttpResponse(
            content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        )
        response["Content-Disposition"] = f'attachment; filename="timetable.docx"'
        export_timetable_word(class_group, response)

    elif format == "excel":
        response = HttpResponse(
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
        response["Content-Disposition"] = f'attachment; filename="timetable.xlsx"'
        export_timetable_excel(class_group, response)

    else:
        return HttpResponse("Invalid format", status=400)

    return response


# =============================================================================
# EDIT TIMETABLE
# =============================================================================
from django.db import transaction
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from rest_framework import status

from timetable.models import TimetableEntry, TimetableEditLog, Faculty, Room
from timetable.services.conflict_service import find_conflicts, resolve_conflicts


@api_view(["PUT"])
@permission_classes([IsAuthenticated, HasRole])
@transaction.atomic
def edit_timetable_entry(request):
    """
    Edit timetable entry with full conflict resolution
    Supports:
    - single lecture edit
    - permanent faculty reassignment with swap
    """

    entry = get_object_or_404(
        TimetableEntry,
        id=request.data.get("entry_id")
    )

    # 🔒 LOCK CHECK
    if entry.locked:
        return Response(
            {"detail": "Timetable is locked and cannot be edited"},
            status=status.HTTP_403_FORBIDDEN
        )

    change_type = request.data.get("change_type", "single")

    # Store previous state for audit
    previous_state = {
        "day": entry.day,
        "period": entry.period,
        "subject": entry.subject_id,
        "faculty": entry.faculty_id,
        "room": entry.room_id,
    }

    # New values (fallback safe)
    day = request.data.get("day", entry.day)
    period = request.data.get("period", entry.period)

    new_faculty = Faculty.objects.get(
        id=request.data.get("faculty_id", entry.faculty_id)
    )

    room = Room.objects.get(
        id=request.data.get("room_id", entry.room_id)
    )

    force = request.data.get("force", True)

    # ==================================================
    # 🔥 PERMANENT FACULTY CHANGE (CLASS–SUBJECT LEVEL)
    # ==================================================
    if change_type == "permanent":

        swap_faculty_for_class_subject(
            class_group=entry.class_group,
            subject=entry.subject,
            new_faculty=new_faculty,
        )

        TimetableEditLog.objects.create(
            entry=entry,
            edited_by=request.user,
            previous_state={"faculty": entry.faculty_id},
            new_state={"faculty": new_faculty.id},
            reason=request.data.get(
                "reason",
                "Permanent faculty reassignment"
            ),
        )

        return Response({
            "status": "updated",
            "mode": "permanent",
        })
    edit_timetable_entry.allowed_roles = ["admin", "coordinator"]

    # ==================================================
    # 🟡 SINGLE LECTURE EDIT (EXISTING BEHAVIOR)
    # ==================================================

    # 🔍 FIND CONFLICTS
    conflicts = find_conflicts(
        entry=entry,
        day=day,
        period=period,
        faculty=new_faculty,
        room=room
    )

    if conflicts.exists() and not force:
        return Response(
            {
                "message": "Conflicts detected",
                "conflict_count": conflicts.count(),
                "conflicts": list(conflicts.values("id"))
            },
            status=status.HTTP_409_CONFLICT
        )

    removed_conflicts = resolve_conflicts(conflicts)

    # ✅ APPLY UPDATE (single lecture only)
    entry.day = day
    entry.period = period
    entry.faculty = new_faculty
    entry.room = room
    entry.is_generated = False
    entry.save()

    # 🧾 AUDIT LOG
    TimetableEditLog.objects.create(
        entry=entry,
        edited_by=request.user,
        previous_state=previous_state,
        new_state={
            "day": entry.day,
            "period": entry.period,
            "subject": entry.subject_id,
            "faculty": entry.faculty_id,
            "room": entry.room_id,
        },
        reason=request.data.get(
            "reason",
            "Single lecture override"
        )
    )

    return Response({
        "status": "updated",
        "mode": "single",
        "removed_conflicts": removed_conflicts
    })




## ==================================================
# 🟡 UPLOAD ACADEMIC LOAD (SMART UPSERT - FINAL)
# ==================================================

from rest_framework.views import APIView
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response
from rest_framework import status, permissions
from django.db import transaction
import pandas as pd
import re

from timetable.models import AcademicLoad, Faculty, Subject, ClassGroup, TimetableEntry



class UploadAcademicLoadView(APIView):

    parser_classes = [MultiPartParser]
    permission_classes = [permissions.IsAuthenticated, HasRole]
    allowed_roles = ["admin", "coordinator"]

    @transaction.atomic
    def post(self, request):

        file = request.FILES.get("file")

        if not file:
            return Response(
                {"error": "File required"},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            # =============================================
            # 1️⃣ READ EXCEL (HANDLE 2-ROW HEADER FORMAT)
            # =============================================
            try:
                df = pd.read_excel(file, header=[0, 1])
                df.columns = [
                    f"{col[0]}_{col[1]}"
                    if col[1] and "Unnamed" not in str(col[1])
                    else col[0]
                    for col in df.columns
                ]
            except Exception:
                df = pd.read_excel(file)

            df.columns = [str(c).strip().lower() for c in df.columns]
            df.dropna(how="all", inplace=True)
            df.ffill(inplace=True)

            if df.empty:
                return Response(
                    {"error": "Excel file contains no data"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # =============================================
            # 2️⃣ FLEXIBLE COLUMN DETECTION
            # =============================================

            def find_column(possible_names):
                for col in df.columns:
                    for name in possible_names:
                        if name in col:
                            return col
                return None

            faculty_id_col = find_column(["faculty college id"])
            faculty_name_col = find_column(["faculty name"])
            course_code_col = find_column(["course code"])
            year_col = find_column(["year"])
            section_col = find_column(["section"])
            L_col = find_column(["univ load_l", "univ load l"])
            T_col = find_column(["univ load_t", "univ load t"])
            P_col = find_column(["univ load_p", "univ load p"])

            required_fields = {
                "Faculty College ID": faculty_id_col,
                "Faculty Name": faculty_name_col,
                "Course Code": course_code_col,
                "Year": year_col,
                "Section": section_col,
                "Univ Load L": L_col,
                "Univ Load T": T_col,
                "Univ Load P": P_col,
            }

            for name, value in required_fields.items():
                if not value:
                    return Response(
                        {"error": f"Missing column: {name}"},
                        status=status.HTTP_400_BAD_REQUEST
                    )

            # =============================================
            # 3️⃣ PROCESSING
            # =============================================

            processed = 0
            created = 0
            updated = 0
            unchanged = 0
            failed_rows = []
            excel_keys = set()

            for index, row in df.iterrows():

                faculty_id = str(row[faculty_id_col]).strip()
                course_code = str(row[course_code_col]).strip()
                year = str(row[year_col]).strip()
                section = str(row[section_col]).strip()

                if not faculty_id or not course_code:
                    continue

                # -----------------------------
                # Faculty match
                # -----------------------------
                faculty = Faculty.objects.filter(
                    college_id__iexact=faculty_id
                ).first()

                if not faculty:
                    failed_rows.append({
                        "row": index + 1,
                        "reason": f"Faculty not found: {faculty_id}"
                    })
                    continue

                # -----------------------------
                # Subject match
                # -----------------------------
                subject = Subject.objects.filter(
                    code__iexact=course_code
                ).first()

                if not subject:
                    failed_rows.append({
                        "row": index + 1,
                        "reason": f"Subject not found: {course_code}"
                    })
                    continue

                # -----------------------------
                # Merge class name safely
                # -----------------------------
                merged_name = re.sub(r"[\s\-]+", "", f"{year}{section}").upper()

                class_group = ClassGroup.objects.all()
                class_group = next(
                    (
                        c for c in class_group
                        if re.sub(r"[\s\-]+", "", c.name).upper() == merged_name
                    ),
                    None
                )

                if not class_group:
                    failed_rows.append({
                        "row": index + 1,
                        "reason": f"Class not found: {merged_name}"
                    })
                    continue

                # -----------------------------
                # Load calculation
                # -----------------------------
                L = 0 if pd.isna(row[L_col]) else int(row[L_col])
                T = 0 if pd.isna(row[T_col]) else int(row[T_col])
                P = 0 if pd.isna(row[P_col]) else int(row[P_col])
                required_load = L + T + P

                key = (faculty.id, subject.id, class_group.id)
                excel_keys.add(key)

                # -----------------------------
                # SMART UPSERT
                # -----------------------------
                obj, created_flag = AcademicLoad.objects.get_or_create(
                    faculty=faculty,
                    subject=subject,
                    class_group=class_group,
                    defaults={
                        "university_L": L,
                        "university_T": T,
                        "university_P": P,
                        "required_load": required_load,
                        "actual_load": 0,
                        "difference": -required_load,
                    }
                )

                if created_flag:
                    created += 1
                else:
                    if (
                        obj.university_L != L or
                        obj.university_T != T or
                        obj.university_P != P
                    ):
                        obj.university_L = L
                        obj.university_T = T
                        obj.university_P = P
                        obj.required_load = required_load
                        obj.difference = -required_load
                        obj.save()
                        updated += 1
                    else:
                        unchanged += 1

                processed += 1

            # =============================================
            # 4️⃣ DELETE OUTDATED RECORDS
            # =============================================

            existing_records = AcademicLoad.objects.values_list(
                "faculty_id",
                "subject_id",
                "class_group_id"
            )

            for record in existing_records:
                if record not in excel_keys:
                    AcademicLoad.objects.filter(
                        faculty_id=record[0],
                        subject_id=record[1],
                        class_group_id=record[2]
                    ).delete()

            # Reset auto timetable
            TimetableEntry.objects.filter(source="auto").delete()

            return Response({
                "processed": processed,
                "created": created,
                "updated": updated,
                "unchanged": unchanged,
                "failedRows": failed_rows
            })

        except Exception as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )








# ==================================================
# 🟡 ACADEMIC LOAD
# ==================================================

from rest_framework import viewsets
from django_filters.rest_framework import DjangoFilterBackend
from timetable.models import AcademicLoad
from timetable.serializers import AcademicLoadSerializer
from rest_framework import permissions


class AcademicLoadViewSet(viewsets.ReadOnlyModelViewSet):
    """
    View Academic Load mapping (Excel based).
    No manual editing.
    """

    queryset = AcademicLoad.objects.select_related(
        "faculty", "subject", "class_group"
    ).all()

    serializer_class = AcademicLoadSerializer
    permission_classes = [permissions.IsAuthenticated, HasRole]
    allowed_roles = ["admin", "coordinator"]

    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["faculty", "class_group"]



# ==================================================
# 🟡 Student View
# ==================================================

import pandas as pd
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.db import transaction
from .models import Student, ClassGroup


class StudentImportView(APIView):

    def post(self, request):

        file = request.FILES.get("file")

        if not file:
            return Response(
                {
                    "successCount": 0,
                    "duplicates": [],
                    "failedRows": ["No file uploaded"]
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            df = pd.read_excel(file)
        except Exception:
            return Response(
                {
                    "successCount": 0,
                    "duplicates": [],
                    "failedRows": ["Invalid Excel file"]
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        required_columns = [
            "College ID",
            "Roll No",
            "Name",
            "Email",
            "Batch",
            "Class"
        ]

        for col in required_columns:
            if col not in df.columns:
                return Response(
                    {
                        "successCount": 0,
                        "duplicates": [],
                        "failedRows": [f"Missing column: {col}"]
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

        students_added = 0
        skipped_ids = []
        failed_rows = []

        try:
            with transaction.atomic():

                for index, row in df.iterrows():

                    class_name = str(row["Class"]).strip()

                    # ❌ Reject entire file if class not found
                    try:
                        class_obj = ClassGroup.objects.get(name=class_name)
                    except ClassGroup.DoesNotExist:
                        failed_rows.append(
                            f"Row {index+1}: Class '{class_name}' does not exist."
                        )
                        return Response(
                            {
                                "successCount": 0,
                                "duplicates": [],
                                "failedRows": failed_rows
                            },
                            status=status.HTTP_400_BAD_REQUEST
                        )

                    college_id = str(row["College ID"]).strip()

                    # 🔁 Skip duplicates
                    if Student.objects.filter(college_id=college_id).exists():
                        skipped_ids.append(college_id)
                        continue

                    Student.objects.create(
                        college_id=college_id,
                        roll_number=str(row["Roll No"]),
                        name=str(row["Name"]),
                        email=str(row.get("Email", "")),
                        batch=int(row["Batch"]),
                        class_group=class_obj
                    )

                    students_added += 1

        except Exception as e:
            return Response(
                {
                    "successCount": 0,
                    "duplicates": [],
                    "failedRows": [str(e)]
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        # ✅ SUCCESS RESPONSE (Matches Your Bulk Screen)
        return Response(
            {
                "successCount": students_added,
                "duplicates": skipped_ids,
                "failedRows": []
            },
            status=status.HTTP_200_OK
        )




class StudentListView(ListCreateAPIView):
    queryset = Student.objects.select_related("class_group").all()
    serializer_class = StudentSerializer
    permission_classes = [AllowAny]


from rest_framework.generics import DestroyAPIView


class StudentDeleteView(DestroyAPIView):
    queryset = Student.objects.all()
    serializer_class = StudentSerializer


from rest_framework.generics import CreateAPIView

class StudentCreateView(CreateAPIView):
    queryset = Student.objects.select_related("class_group").all()
    serializer_class = StudentSerializer
    permission_classes = [AllowAny]



# ==================================================
# 🟡 Faculty Dashboard View
# ==================================================

from django.utils.timezone import now
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from timetable.models import TimetableEntry, AcademicLoad


class FacultyDashboardView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            faculty = request.user.faculty_profile
        except:
            return Response({"error": "Faculty profile not linked."}, status=400)

        # Weekly Load
        loads = AcademicLoad.objects.filter(faculty=faculty)

        total_load = sum(
            load.university_L + load.university_T + load.university_P
            for load in loads
        )

        # Today's Classes
        today = now().weekday()

        today_entries = TimetableEntry.objects.filter(
            faculty=faculty,
            day=today
        ).order_by("period")

        today_classes = [
            {
                "period": entry.period,
                "subject": entry.subject.name,
                "class": entry.class_group.name,
                "room": entry.room.name if entry.room else None,
                "is_lab": entry.subject.is_lab
            }
            for entry in today_entries
        ]

        return Response({
            "name": faculty.name,
            "college_id": faculty.college_id,
            "department": faculty.department,
            "designation": faculty.designation,
            "total_weekly_load": total_load,
            "today": today,
            "today_classes": today_classes
        })


# ==================================================
# 🟡 Faculty Timetable  View
# ==================================================

from collections import defaultdict
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from timetable.models import TimetableEntry


class FacultyTimetableView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            faculty = request.user.faculty_profile
        except:
            return Response({"error": "Faculty profile not linked."}, status=400)

        entries = TimetableEntry.objects.filter(
            faculty=faculty
        ).select_related("subject", "class_group", "room")

        timetable = defaultdict(list)

        for entry in entries:
            timetable[entry.day].append({
                "period": entry.period,
                "subject": entry.subject.name,
                "class": entry.class_group.name,
                "room": entry.room.name if entry.room else None,
                "is_lab": entry.subject.is_lab
            })

        # Sort periods inside each day
        for day in timetable:
            timetable[day] = sorted(timetable[day], key=lambda x: x["period"])

        # Optional: Sort days in proper order
        ordered_days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]

        ordered_timetable = {
            day: timetable.get(day, [])
            for day in ordered_days
            if day in timetable
        }

        return Response(ordered_timetable)



from datetime import datetime, time
from django.utils.timezone import localtime
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from timetable.models import TimetableEntry


# 🔹 TEMP period timings (can later move to DB)
PERIOD_TIMINGS = {
    1: ("09:00", "09:50"),
    2: ("09:50", "10:40"),
    3: ("10:50", "11:40"),
    4: ("11:40", "12:30"),
    5: ("01:30", "02:20"),
    6: ("02:20", "03:10"),
}


class FacultyLiveAgendaView(APIView):
    permission_classes = [IsAuthenticated, HasRole]
    allowed_roles = ["faculty"]

    def get(self, request):
        try:
            faculty = request.user.faculty_profile
        except:
            return Response({"error": "Faculty profile not linked."}, status=400)

        now_time = localtime()
        current_day = now_time.weekday()
        current_clock = now_time.time()

        today_entries = TimetableEntry.objects.filter(
            faculty=faculty,
            day=current_day
        ).select_related("subject", "class_group", "room")

        current_class = None
        next_class = None

        for entry in today_entries:
            if entry.period not in PERIOD_TIMINGS:
                continue

            start_str, end_str = PERIOD_TIMINGS[entry.period]
            start_time = datetime.strptime(start_str, "%H:%M").time()
            end_time = datetime.strptime(end_str, "%H:%M").time()

            if start_time <= current_clock <= end_time:
                current_class = {
                    "period": entry.period,
                    "subject": entry.subject.name,
                    "class": entry.class_group.name,
                    "room": entry.room.name if entry.room else None,
                    "start_time": start_str,
                    "end_time": end_str,
                }

            elif current_clock < start_time and next_class is None:
                next_class = {
                    "period": entry.period,
                    "subject": entry.subject.name,
                    "class": entry.class_group.name,
                    "room": entry.room.name if entry.room else None,
                    "start_time": start_str,
                    "end_time": end_str,
                }

        return Response({
            "today": current_day,
            "current_time": current_clock.strftime("%H:%M:%S"),
            "current_class": current_class,
            "next_class": next_class
        })


from timetable.services.alert_service import trigger_alert

@api_view(['POST'])
def send_alert(request):
    entry_id = request.data.get('entry_id')

    entry = TimetableEntry.objects.get(id=entry_id)
    student = request.user.student

    alert = trigger_alert(entry, student)

    return Response({"message": "Alert sent"})


from rest_framework.decorators import api_view
from rest_framework.response import Response
from django.utils import timezone

from timetable.models import LectureAlert


@api_view(['POST'])
def respond_alert(request):
    alert_id = request.data.get('alert_id')
    response_value = request.data.get('response')  # ON_THE_WAY / VIRTUAL / NOT_COMING

    try:
        alert = LectureAlert.objects.get(id=alert_id)
    except LectureAlert.DoesNotExist:
        return Response({"error": "Alert not found"}, status=404)

    # ✅ update alert
    alert.response = response_value
    alert.status = 'RESPONDED'
    alert.responded_at = timezone.now()
    alert.save()

    return Response({"message": "Response recorded"})


from django.utils import timezone
from datetime import timedelta


@api_view(['POST'])
def send_alert(request):
    entry_id = request.data.get('entry_id')

    entry = TimetableEntry.objects.get(id=entry_id)
    student = request.user.student

    # ✅ get lecture start time (you must adjust based on your model)
    lecture_time = entry.start_time  # adjust if needed

    if timezone.now() < lecture_time + timedelta(minutes=5):
        return Response({"error": "Cannot send alert before 5 minutes"}, status=400)

    alert = trigger_alert(entry, student)

    return Response({"message": "Alert sent"})

