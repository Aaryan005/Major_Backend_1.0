from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView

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
    DeleteSingleSubjectFromClassView, export_timetable
)

from timetable import bulk_upload_views as bulk

router = DefaultRouter()
router.register(r"subjects", SubjectViewSet)
router.register(r"rooms", RoomViewSet)
router.register(r"classes", ClassGroupViewSet)
router.register(r"faculty", FacultyViewSet)
router.register(r"students", StudentViewSet)
router.register(r"timetable", TimetableEntryViewSet)
router.register(
    r"class-subject-assignment",
    ClassSubjectAssignmentViewSet,
)

urlpatterns = [

    # ======================
    # 🔥 TIMETABLE ACTIONS (MUST BE ABOVE ROUTER)
    # ======================
    path(
        "timetable/generate/",
        GenerateTimetableView.as_view(),
        name="timetable-generate"
    ),
    path(
        "timetable/confirm/",
        ConfirmTimetableView.as_view(),
        name="confirm-timetable"
    ),

    # ======================
    # JWT AUTH
    # ======================
    path("token/", MyTokenObtainPairView.as_view()),
    path("token/refresh/", TokenRefreshView.as_view()),

    # ======================
    # USER PASSWORD
    # ======================
    path("user/change-password/", ChangePasswordView.as_view()),
    path("user/reset-password/<int:pk>/", ResetPasswordView.as_view()),

    # ======================
    # ASSIGN SUBJECTS
    # ======================
    path("assign-subjects/", AssignSubjectsToClassView.as_view()),

    # ======================
    # COORDINATORS
    # ======================
    path("coordinators/", CoordinatorListCreateView.as_view()),
    path("coordinators/<int:pk>/", CoordinatorDetailView.as_view()),

    # ======================
    # BULK UPLOAD
    # ======================
    path("bulk-upload/subjects/", bulk.bulk_upload_subjects),
    path("bulk-upload/rooms/", bulk.bulk_upload_rooms),
    path("bulk-upload/classes/", bulk.bulk_upload_classes),
    path("bulk-upload/faculty/", bulk.bulk_upload_faculty),
    path("bulk-upload/students/", bulk.bulk_upload_students),

    path("bulk-upload/template/<str:type>/", bulk.download_template),

    # ======================
    # DASHBOARD + PROFILE
    # ======================
    path("dashboard-stats/", dashboard_stats),
    path("upload-profile-image/", upload_profile_image),
    path("timetable/<int:class_id>/", get_timetable, name="get-timetable"),

    # ======================
    # 🚨 ROUTER (LAST)
    # ======================
    path("", include(router.urls)),
    path("assignments/add-one/", AddSingleSubjectToClassView.as_view()),
    path("assignments/delete-one/", DeleteSingleSubjectFromClassView.as_view()),
    path("timetable/export/<int:class_id>/",export_timetable,name="export_timetable",),


]
