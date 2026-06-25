from timetable.models import AcademicLoad, ClassCoordinator


def can_manage_marks(faculty_id, class_id, subject_id):
    # ✅ Check if coordinator
    is_coordinator = ClassCoordinator.objects.filter(
        faculty_id=faculty_id,
        class_id=class_id
    ).exists()

    if is_coordinator:
        return True

    # ✅ Check subject teacher
    is_assigned = AcademicLoad.objects.filter(
        faculty_id=faculty_id,
        class_id=class_id,
        subject_id=subject_id
    ).exists()

    return is_assigned