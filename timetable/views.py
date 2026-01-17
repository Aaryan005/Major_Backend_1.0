from rest_framework import viewsets, permissions, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.generics import ListCreateAPIView, RetrieveUpdateDestroyAPIView
from rest_framework.decorators import api_view, permission_classes
from django_filters.rest_framework import DjangoFilterBackend
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.contrib.auth import get_user_model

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

from timetable.permissions import (
    IsAdmin, IsCoordinator, IsFaculty, IsHOD, IsDirector, IsCR, IsSR
)

# ✅ CORRECT IMPORT
from timetable.services.timetable_generator import TimetableGenerator

from rest_framework_simplejwt.views import TokenObtainPairView

User = get_user_model()

# =============================================================================
# SUBJECT CRUD
# =============================================================================
class SubjectViewSet(viewsets.ModelViewSet):
    queryset = Subject.objects.all()
    serializer_class = SubjectSerializer
    permission_classes = [permissions.IsAuthenticated, IsAdmin | IsCoordinator | IsFaculty]


# =============================================================================
# ROOM CRUD
# =============================================================================
class RoomViewSet(viewsets.ModelViewSet):
    queryset = Room.objects.all()
    serializer_class = RoomSerializer
    permission_classes = [permissions.IsAuthenticated, IsAdmin]


# =============================================================================
# CLASS GROUP CRUD
# =============================================================================
class ClassGroupViewSet(viewsets.ModelViewSet):
    queryset = ClassGroup.objects.all()
    serializer_class = ClassGroupSerializer
    permission_classes = [permissions.IsAuthenticated, IsAdmin | IsCoordinator]


# =============================================================================
# FACULTY CRUD
# =============================================================================
class FacultyViewSet(viewsets.ModelViewSet):
    queryset = Faculty.objects.all()
    serializer_class = FacultySerializer
    permission_classes = [permissions.IsAuthenticated, IsAdmin]


# =============================================================================
# STUDENT CRUD
# =============================================================================
class StudentViewSet(viewsets.ModelViewSet):
    queryset = Student.objects.all().order_by("name")
    serializer_class = StudentSerializer
    permission_classes = [permissions.IsAuthenticated, IsAdmin | IsCoordinator | IsHOD]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["class_group", "college_id"]


# =============================================================================
# CLASS–SUBJECT ASSIGNMENT (WITH HOURS/WEEK)
# =============================================================================
class ClassSubjectAssignmentViewSet(viewsets.ModelViewSet):
    queryset = ClassSubjectAssignment.objects.all()
    serializer_class = ClassSubjectAssignmentSerializer
    permission_classes = [permissions.IsAuthenticated, IsAdmin | IsCoordinator]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["class_group"]


# =============================================================================
# TIMETABLE ENTRY CRUD (MANUAL EDIT + AUDIT)
# =============================================================================
class TimetableEntryViewSet(viewsets.ModelViewSet):
    queryset = TimetableEntry.objects.all().order_by("day", "period")
    serializer_class = TimetableEntrySerializer
    permission_classes = [permissions.IsAuthenticated, IsAdmin | IsCoordinator]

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
    permission_classes = [permissions.IsAuthenticated, IsAdmin | IsCoordinator]

    def post(self, request):
        class_id = request.data.get("class_id")

        days = int(request.data.get("days", 5))
        periods = int(request.data.get("periods", 6))

        lunch_period = request.data.get("lunch_period")
        lunch_period = int(lunch_period) if lunch_period else None

        try:
            # =====================================================
            # 🔥 ALL CLASSES
            # =====================================================
            if class_id == "ALL":
                classes = ClassGroup.objects.all()

                for class_group in classes:
                    # ✅ SAVE CONFIG IN CLASSGROUP
                    class_group.working_days = days
                    class_group.periods_per_day = periods
                    class_group.lunch_period = lunch_period
                    class_group.save()

                    TimetableGenerator(class_group).generate()

                return Response(
                    {
                        "status": "success",
                        "message": "Timetable generated for ALL classes",
                    },
                    status=status.HTTP_200_OK,
                )

            # =====================================================
            # 🔹 SINGLE CLASS
            # =====================================================
            class_group = get_object_or_404(ClassGroup, id=class_id)

            # ✅ SAVE CONFIG
            class_group.working_days = days
            class_group.periods_per_day = periods
            class_group.lunch_period = lunch_period
            class_group.save()

            TimetableGenerator(class_group).generate()

            return Response(
                {
                    "status": "success",
                    "message": f"Timetable generated for {class_group.name}",
                },
                status=status.HTTP_200_OK,
            )

        except Exception as e:
            return Response(
                {
                    "status": "error",
                    "message": str(e),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )



# =============================================================================
# ASSIGN SUBJECTS TO CLASS (WITH HOURS/WEEK)
# =============================================================================
class AssignSubjectsToClassView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsAdmin | IsCoordinator]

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
    permission_classes = [permissions.IsAuthenticated, IsAdmin | IsCoordinator]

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
    permission_classes = [permissions.IsAuthenticated, IsAdmin | IsCoordinator]

    def delete(self, request):
        class_id = request.data.get("class_id")
        subject_id = request.data.get("subject_id")

        ClassSubjectAssignment.objects.filter(
            class_group_id=class_id,
            subject_id=subject_id,
        ).delete()

        return Response({"status": "deleted"})


# =============================================================================
# COORDINATOR CRUD
# =============================================================================
class CoordinatorListCreateView(ListCreateAPIView):
    queryset = ClassCoordinator.objects.all()
    serializer_class = ClassCoordinatorSerializer
    permission_classes = [permissions.IsAuthenticated, IsAdmin]


class CoordinatorDetailView(RetrieveUpdateDestroyAPIView):
    queryset = ClassCoordinator.objects.all()
    serializer_class = ClassCoordinatorSerializer
    permission_classes = [permissions.IsAuthenticated, IsAdmin]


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
            return Response({"detail": "old_password and new_password required."}, status=400)

        if not user.check_password(old):
            return Response({"detail": "Old password incorrect."}, status=400)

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
    permission_classes = [permissions.IsAuthenticated, (IsAdmin | IsCoordinator)]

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
    permission_classes = [permissions.IsAuthenticated, IsAdmin | IsCoordinator]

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
