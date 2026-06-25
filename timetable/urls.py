from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView

from timetable.bulk.subjects_upload import bulk_upload_subjects
from timetable.bulk.faculty_upload import bulk_upload_faculty
from timetable.bulk.students_upload import bulk_upload_students
from timetable.bulk.rooms_upload import bulk_upload_rooms
from timetable.bulk.classes_upload import bulk_upload_classes
from timetable.bulk.templates import download_template

# faculty dashboard view
from faculty.views import faculty_dashboard

from timetable.views import (
    SubjectViewSet,
    RoomViewSet,
    ClassGroupViewSet,
    FacultyViewSet,
    StudentViewSet,
    TimetableEntryViewSet,
    ClassSubjectAssignmentViewSet,
    AssignSubjectsToClassView,
    CoordinatorListCreateView,
    CoordinatorDetailView,
    MyTokenObtainPairView,
    ChangePasswordView,
    ResetPasswordView,
    GenerateTimetableView,
    ConfirmTimetableView,
    dashboard_stats,
    upload_profile_image,
    get_timetable,
    AddSingleSubjectToClassView,
    DeleteSingleSubjectFromClassView,
    export_timetable,
    UploadAcademicLoadView,
    AcademicLoadViewSet,
    StudentImportView,
    StudentListView,
    StudentDeleteView,
    StudentCreateView,
    FacultyTimetableView,
    FacultyLiveAgendaView, respond_alert,
)

# ======================
# ROUTER
# ======================
router = DefaultRouter()
router.register(r"subjects", SubjectViewSet)
router.register(r"rooms", RoomViewSet)
router.register(r"classes", ClassGroupViewSet)
router.register(r"faculty", FacultyViewSet)
router.register(r"students", StudentViewSet)
router.register(r"timetable", TimetableEntryViewSet)
router.register(r"class-subject-assignment", ClassSubjectAssignmentViewSet)
router.register(r"academic-load", AcademicLoadViewSet)

urlpatterns = [

    # ======================
    # FACULTY DASHBOARD API
    # (Placed BEFORE router to avoid conflict)
    # ======================
    path("faculty-dashboard/", faculty_dashboard),
    path("faculty-my-timetable/", FacultyTimetableView.as_view()),
    path("faculty-live-agenda/", FacultyLiveAgendaView.as_view()),
    path("faculty/", include("faculty.urls")),

    # ======================
    # TIMETABLE GENERATION
    # ======================
    path(
        "timetable/generate/",
        GenerateTimetableView.as_view(),
        name="timetable-generate",
    ),
    path(
        "timetable/confirm/",
        ConfirmTimetableView.as_view(),
        name="confirm-timetable",
    ),

    # ======================
    # AUTH
    # ======================
    path("token/", MyTokenObtainPairView.as_view()),
    path("token/refresh/", TokenRefreshView.as_view()),

    # ======================
    # PASSWORD
    # ======================
    path("user/change-password/", ChangePasswordView.as_view()),
    path("user/reset-password/<int:pk>/", ResetPasswordView.as_view()),

    # ======================
    # SUBJECT ASSIGNMENT
    # ======================
    path("assign-subjects/", AssignSubjectsToClassView.as_view()),

    # ======================
    # COORDINATORS
    # ======================
    path("coordinators/", CoordinatorListCreateView.as_view()),
    path("coordinators/<int:pk>/", CoordinatorDetailView.as_view()),

    # ======================
    # BULK UPLOADS
    # ======================
    path("bulk-upload/subjects/", bulk_upload_subjects),
    path("bulk-upload/faculty/", bulk_upload_faculty),
    path("bulk-upload/students/", bulk_upload_students),
    path("bulk-upload/rooms/", bulk_upload_rooms),
    path("bulk-upload/classes/", bulk_upload_classes),
    path("bulk-upload/template/<str:type>/", download_template),

    # ======================
    # DASHBOARD + PROFILE
    # ======================
    path("dashboard-stats/", dashboard_stats),
    path("upload-profile-image/", upload_profile_image),
    path("timetable/<int:class_id>/", get_timetable, name="get-timetable"),

    # ======================
    # EXTRA OPERATIONS
    # ======================
    path("assignments/add-one/", AddSingleSubjectToClassView.as_view()),
    path("assignments/delete-one/", DeleteSingleSubjectFromClassView.as_view()),
    path(
        "timetable/export/<int:class_id>/",
        export_timetable,
        name="export_timetable",
    ),
    path(
        "upload-academic-load/",
        UploadAcademicLoadView.as_view(),
        name="upload-academic-load",
    ),
    path("students/import/", StudentImportView.as_view()),
    path("students/", StudentListView.as_view()),
    path("students/<int:pk>/", StudentDeleteView.as_view()),
    path("students/create/", StudentCreateView.as_view()),
    path("change-password/", ChangePasswordView.as_view(), name="change-password"),
    path('respond-alert/', respond_alert),

    # ======================
    # ROUTER (ALWAYS LAST)
    # ======================
    path("", include(router.urls)),

]