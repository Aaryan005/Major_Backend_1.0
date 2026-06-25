from django.urls import path
from .views import faculty_dashboard, faculty_analytics

from .views import add_marks, update_marks, get_marks_by_class,bulk_upsert_marks,get_marks_for_entry

from .views import get_assignments, get_students_by_class, get_class_result

urlpatterns = [
    path("dashboard/", faculty_dashboard),
    path("analytics/", faculty_analytics),

    # 🔥 ADD THESE
    path("assignments/<int:faculty_id>/", get_assignments),
    path("students/class/<int:class_id>/", get_students_by_class),

    # existing
    path('marks/add/', add_marks),
    path('marks/update/<int:mark_id>/', update_marks),
    path('marks/class/<int:class_id>/', get_marks_by_class),
    path('marks/bulk/', bulk_upsert_marks),
    path('marks/entry/', get_marks_for_entry),
path('results/class/<int:class_id>/', get_class_result),

]