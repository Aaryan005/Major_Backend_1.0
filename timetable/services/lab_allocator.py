from timetable.models import (
    TimetableEntry,
    ClassSubjectAssignment,
    Room,
)
import math


# --------------------------------------------------
# HELPERS
# --------------------------------------------------
def get_lab_room(class_group, exclude=None):
    batch_strength = math.ceil(class_group.strength / 2)

    qs = Room.objects.filter(
        is_lab=True,
        capacity__gte=batch_strength,
    )

    if exclude:
        qs = qs.exclude(id=exclude.id)

    return qs.first()


def is_lab_slot_free(class_group, day, period):
    if period >= class_group.periods_per_day:
        return False

    lunch = class_group.lunch_period
    if lunch and (period == lunch or period + 1 == lunch):
        return False

    return not TimetableEntry.objects.filter(
        class_group=class_group,
        day=day,
        period__in=[period, period + 1],
    ).exists()


def is_lab_conflict(day, period, faculty, room):
    if TimetableEntry.objects.filter(
        faculty=faculty,
        day=day,
        period__in=[period, period + 1],
    ).exists():
        return True

    if TimetableEntry.objects.filter(
        room=room,
        day=day,
        period__in=[period, period + 1],
    ).exists():
        return True

    if {"day": day, "period": period} in faculty.unavailable_slots:
        return True
    if {"day": day, "period": period + 1} in faculty.unavailable_slots:
        return True

    return False


def create_lab_entries(
    *,
    class_group,
    day,
    period,
    lab_b1,
    lab_b2,
    faculty_b1,
    faculty_b2,
    room_b1,
    room_b2,
):
    entries = []

    for p in (period, period + 1):
        entries.append(
            TimetableEntry(
                class_group=class_group,
                subject=lab_b1,
                faculty=faculty_b1,
                room=room_b1,
                day=day,
                period=p,
                is_lab=True,
                batch=1,
                source="auto",
            )
        )
        entries.append(
            TimetableEntry(
                class_group=class_group,
                subject=lab_b2,
                faculty=faculty_b2,
                room=room_b2,
                day=day,
                period=p,
                is_lab=True,
                batch=2,
                source="auto",
            )
        )

    TimetableEntry.objects.bulk_create(entries)


# --------------------------------------------------
# CLEAN, DETERMINISTIC LAB ALLOCATOR
# --------------------------------------------------
def allocate_labs_for_class(class_group):
    print("🔥 LAB ALLOCATOR (CLEAN):", class_group.name)

    assignments = list(
        ClassSubjectAssignment.objects.filter(
            class_group=class_group,
            subject__is_lab=True,
            hours_per_week__gte=2,
        ).select_related("subject")
    )

    if len(assignments) < 2:
        print("⚠️ Not enough lab subjects")
        return

    labs = [a.subject for a in assignments]
    total_labs = len(labs)

    # Each lab needs one 2-period session per batch
    max_sessions = total_labs

    batch_lab_used = {
        1: set(),
        2: set(),
    }

    rotation = 0
    sessions_done = 0

    for day in range(class_group.working_days):
        if sessions_done >= max_sessions:
            break

        for period in range(1, class_group.periods_per_day):
            if sessions_done >= max_sessions:
                break

            if not is_lab_slot_free(class_group, day, period):
                continue

            # Try at most N rotations for this slot
            attempts = 0
            placed = False

            while attempts < total_labs:
                lab_b1 = labs[(rotation + 0) % total_labs]
                lab_b2 = labs[(rotation + 1) % total_labs]

                rotation += 1
                attempts += 1

                # ❌ already used
                if lab_b1.id in batch_lab_used[1]:
                    continue
                if lab_b2.id in batch_lab_used[2]:
                    continue

                faculty_b1 = lab_b1.faculties.first()
                faculty_b2 = lab_b2.faculties.first()
                if not faculty_b1 or not faculty_b2:
                    continue

                room_b1 = get_lab_room(class_group)
                room_b2 = get_lab_room(class_group, exclude=room_b1)
                if not room_b1 or not room_b2:
                    continue

                if is_lab_conflict(day, period, faculty_b1, room_b1):
                    continue
                if is_lab_conflict(day, period, faculty_b2, room_b2):
                    continue

                # ✅ SUCCESS
                print(
                    f"✅ LAB → Day {day} P{period} | "
                    f"B1:{lab_b1.name}@{room_b1.name} | "
                    f"B2:{lab_b2.name}@{room_b2.name}"
                )

                create_lab_entries(
                    class_group=class_group,
                    day=day,
                    period=period,
                    lab_b1=lab_b1,
                    lab_b2=lab_b2,
                    faculty_b1=faculty_b1,
                    faculty_b2=faculty_b2,
                    room_b1=room_b1,
                    room_b2=room_b2,
                )

                batch_lab_used[1].add(lab_b1.id)
                batch_lab_used[2].add(lab_b2.id)

                sessions_done += 1
                placed = True
                break

            if placed:
                break
