from timetable.models import (
    TimetableEntry,
    ClassSubjectAssignment,
    Faculty,
    Room,
)

# ✅ IMPORT YOUR EXISTING LAB ALLOCATOR
from timetable.services.lab_allocator import allocate_labs_for_class


class TimetableGenerator:

    def __init__(self, class_group):
        self.class_group = class_group
        self.days = class_group.working_days
        self.periods = class_group.periods_per_day
        self.lunch_period = class_group.lunch_period

    def generate(self):
        TimetableEntry.objects.filter(
            class_group=self.class_group,
            source="auto",
            locked=False
        ).delete()

        # 🔥 LABS FIRST
        allocate_labs_for_class(self.class_group)

        assignments = ClassSubjectAssignment.objects.filter(
            class_group=self.class_group
        ).select_related("subject").order_by("-hours_per_week")

        for assignment in assignments:
            if assignment.subject.is_lab:
                continue
            self._allocate_subject_round_robin(assignment)

    # ==================================================
    # THEORY ALLOCATION
    # ==================================================
    def _allocate_subject_round_robin(self, assignment):
        subject = assignment.subject
        hours_left = assignment.hours_per_week

        faculties = Faculty.objects.filter(subjects=subject)
        subject_per_day = {d: 0 for d in range(self.days)}

        # ✅ FIX 1: avoid last period (lab spill protection)
        for period in range(1, self.periods):

            if self.lunch_period and period == self.lunch_period:
                continue

            for day in range(self.days):

                if hours_left == 0:
                    return

                if subject_per_day[day] >= 2:
                    continue

                if not self._is_slot_free(day, period, faculties):
                    continue

                faculty = self._select_faculty(faculties, day, period)
                if not faculty:
                    continue

                room = self._select_room()

                TimetableEntry.objects.create(
                    class_group=self.class_group,
                    subject=subject,
                    faculty=faculty,
                    room=room,
                    day=day,
                    period=period,
                    is_lab=False,
                    batch=None,
                    source="auto",
                )

                subject_per_day[day] += 1
                hours_left -= 1

    # ==================================================
    # SLOT CHECK
    # ==================================================
    def _is_slot_free(self, day, period, faculties):
        if TimetableEntry.objects.filter(
            class_group=self.class_group,
            day=day,
            period=period
        ).exists():
            return False

        # ✅ FIX 2: faculty lab overlap safety
        if TimetableEntry.objects.filter(
            faculty__in=faculties,
            day=day,
            period__in=[period, period - 1]
        ).exists():
            return False

        return True

    # ==================================================
    # FACULTY SELECTION
    # ==================================================
    def _select_faculty(self, faculties, day, period):
        for faculty in faculties:
            if {"day": day, "period": period} in faculty.unavailable_slots:
                continue

            if self._has_three_continuous(faculty, day, period):
                continue

            return faculty
        return None

    # ==================================================
    # ROOM SELECTION
    # ==================================================
    def _select_room(self):
        room = Room.objects.filter(
            is_lab=False,  # 🔥 classroom only
            capacity__gte=self.class_group.strength
        ).order_by("capacity").first()

        if not room:
            raise Exception(f"No classroom for {self.class_group.name}")

        return room

    # ==================================================
    # CONTINUOUS FACULTY CHECK
    # ==================================================
    def _has_three_continuous(self, faculty, day, period):
        if period < 3:
            return False

        return (
            TimetableEntry.objects.filter(
                faculty=faculty, day=day, period=period - 1
            ).exists()
            and
            TimetableEntry.objects.filter(
                faculty=faculty, day=day, period=period - 2
            ).exists()
        )
