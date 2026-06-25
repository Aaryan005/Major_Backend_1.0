from django.db import transaction
from django.shortcuts import get_object_or_404

from timetable.models import (
    TimetableEntry,
    ClassSubjectFaculty,
    Faculty,
)


@transaction.atomic
def swap_faculty_for_class_subject(
    *,
    class_group,
    subject,
    new_faculty,
):
    """
    Permanently change faculty for a class-subject.
    If new_faculty already teaches the same subject in another class,
    swap the faculties between the two classes.
    """

    # 1️⃣ Get current mapping
    current_mapping = get_object_or_404(
        ClassSubjectFaculty,
        class_group=class_group,
        subject=subject,
    )

    old_faculty = current_mapping.faculty

    # If same faculty selected, do nothing
    if old_faculty == new_faculty:
        return

    # 2️⃣ Check if new faculty already teaches this subject elsewhere
    conflict_mapping = ClassSubjectFaculty.objects.filter(
        subject=subject,
        faculty=new_faculty
    ).exclude(class_group=class_group).first()

    # 3️⃣ Update primary class → new faculty
    current_mapping.faculty = new_faculty
    current_mapping.save()

    TimetableEntry.objects.filter(
        class_group=class_group,
        subject=subject,
    ).update(faculty=new_faculty)

    # 4️⃣ If conflict exists → SWAP
    if conflict_mapping:
        other_class = conflict_mapping.class_group

        # 🔒 SAFETY: old faculty must be capable of teaching subject
        if not old_faculty.subjects.filter(id=subject.id).exists():
            raise Exception(
                f"{old_faculty.name} cannot teach {subject.name}"
            )

        # Swap mapping
        conflict_mapping.faculty = old_faculty
        conflict_mapping.save()

        # Swap timetable entries
        TimetableEntry.objects.filter(
            class_group=other_class,
            subject=subject,
        ).update(faculty=old_faculty)
