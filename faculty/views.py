from datetime import time

from django.utils import timezone
from rest_framework.decorators import api_view
from rest_framework.decorators import permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from faculty.models import Marks
from faculty.permissions import can_manage_marks
from timetable.models import Faculty, TimetableEntry
from timetable.models import Student
from timetable.permissions import HasRole
from .models import Attendance

PERIOD_SLOTS = {
    1: (time(8, 50), time(9, 40)),
    2: (time(9, 40), time(10, 30)),
    3: (time(10, 30), time(11, 20)),
    4: (time(12, 10), time(1, 00)),
    5: (time(1, 00), time(1, 50)),
    6: (time(1, 50), time(2, 40)),
    7: (time(2, 40), time(3, 30)),
    8: (time(3, 30), time(4, 20)),
}



@api_view(["GET"])
@permission_classes([IsAuthenticated, HasRole])
def faculty_dashboard(request):

    print("🔥 FACULTY DASHBOARD HIT")

    # -----------------------------------
    # GET FACULTY USING LOGIN ID
    # -----------------------------------
    college_id = request.user.username

    faculty = Faculty.objects.filter(college_id=college_id).first()

    if not faculty:
        return Response(
            {"error": "Faculty profile not found"},
            status=404
        )

    # -----------------------------------
    # CALCULATE UNIVERSITY WEEKLY LOAD
    # -----------------------------------
    loads = AcademicLoad.objects.filter(faculty=faculty)

    total_load = 0

    for l in loads:
        total_load += (
            (l.university_L or 0) +
            (l.university_P or 0) +
            (l.university_T or 0)
        )

    # -----------------------------------
    # TODAY'S DAY
    # -----------------------------------
    today = timezone.localtime().weekday() + 1

    day_names = [
        "Monday", "Tuesday", "Wednesday",
        "Thursday", "Friday", "Saturday", "Sunday"
    ]

    # -----------------------------------
    # TODAY'S CLASSES
    # -----------------------------------
    timetable = (
        TimetableEntry.objects
        .filter(faculty=faculty, day=today)
        .select_related("subject", "class_group", "room")
        .order_by("period")
    )

    today_classes = []

    for t in timetable:
        today_classes.append({
            "subject": t.subject.name if t.subject else None,
            "class": t.class_group.name if t.class_group else None,
            "room": t.room.name if t.room else None,
            "period": t.period
        })

    # -----------------------------------
    # RESPONSE
    # -----------------------------------
    data = {
        "name": faculty.name,
        "department": faculty.department,
        "designation": faculty.designation,
        "college_id": faculty.college_id,
        "today": today,
        "today_name": day_names[today - 1],
        "total_weekly_load": total_load,
        "today_classes": today_classes
    }

    return Response(data)


@api_view(["GET"])
@permission_classes([IsAuthenticated, HasRole])
def faculty_live_agenda(request):

    user = request.user
    college_id = user.username

    faculty = Faculty.objects.filter(college_id=college_id).first()

    if not faculty:
        return Response({"error": "Faculty not found"}, status=404)

    today = timezone.localtime().weekday() + 1
    now_time = timezone.localtime().time()

    timetable = (
        TimetableEntry.objects
        .filter(faculty=faculty, day=today)
        .select_related("subject", "class_group", "room")
        .order_by("period")
    )
    current_class = None
    next_class = None

    for entry in timetable:

        start, end = PERIOD_SLOTS.get(entry.period, (None, None))

        if not start:
            continue

        # Current class
        if start <= now_time <= end:
            current_class = {
                "subject": entry.subject.name if entry.subject else None,
                "class": entry.class_group.name if entry.class_group else None,
                "room": entry.room.name if entry.room else None,
                "period": entry.period,
                "start": str(start),
                "end": str(end)
            }

        # Next class
        if now_time < start and next_class is None:
            next_class = {
                "subject": entry.subject.name if entry.subject else None,
                "class": entry.class_group.name if entry.class_group else None,
                "room": entry.room.name if entry.room else None,
                "period": entry.period,
                "start": str(start),
            }

    day_names = [
        "Monday", "Tuesday", "Wednesday",
        "Thursday", "Friday", "Saturday", "Sunday"
    ]

    return Response({
        "today": today,
        "today_name": day_names[today - 1],
        "current_time": now_time.strftime("%H:%M:%S"),
        "current_class": current_class,
        "next_class": next_class
    })

@api_view(["GET"])
@permission_classes([IsAuthenticated, HasRole])
def faculty_analytics(request):

    college_id = request.user.username

    faculty = Faculty.objects.filter(college_id=college_id).first()

    if not faculty:
        return Response({"error": "Faculty not found"}, status=404)

    # -----------------------------------
    # TOTAL CLASSES (Periods count)
    # -----------------------------------
    total_classes = TimetableEntry.objects.filter(
        faculty=faculty
    ).count()

    # -----------------------------------
    # TODAY CLASSES
    # -----------------------------------
    today = timezone.localtime().weekday() + 1

    today_classes = TimetableEntry.objects.filter(
        faculty=faculty,
        day=today
    ).count()

    # -----------------------------------
    # SUBJECT COUNT
    # -----------------------------------
    subjects = (
        TimetableEntry.objects
        .filter(faculty=faculty)
        .values("subject")
        .distinct()
        .count()
    )

    # -----------------------------------
    # CLASS GROUP COUNT
    # -----------------------------------
    class_groups = (
        TimetableEntry.objects
        .filter(faculty=faculty)
        .values("class_group")
        .distinct()
        .count()
    )

    return Response({
        "total_classes": total_classes,
        "today_classes": today_classes,
        "subjects": subjects,
        "class_groups": class_groups,
    })

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def get_class_students(request, class_id):
    students = Student.objects.filter(class_group_id=class_id)

    data = [
        {
            "id": s.id,
            "name": s.name,
            "roll_no": s.roll_no
        }
        for s in students
    ]

    return Response(data)

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def mark_attendance(request):

    faculty = Faculty.objects.get(college_id=request.user.username)

    class_id = request.data.get("class_id")
    subject_id = request.data.get("subject_id")
    period = request.data.get("period")
    attendance_list = request.data.get("attendance")

    for item in attendance_list:
        Attendance.objects.update_or_create(
            student_id=item["student_id"],
            date=timezone.now().date(),
            period=period,
            defaults={
                "status": item["status"],
                "faculty": faculty,
                "class_group_id": class_id,
                "subject_id": subject_id,
            }
        )

    return Response({"message": "Attendance saved"})

@api_view(["GET"])
def get_attendance(request, class_id):

    records = Attendance.objects.filter(class_group_id=class_id)

    data = [
        {
            "student": r.student.name,
            "date": r.date,
            "status": r.status
        }
        for r in records
    ]

    return Response(data)

@api_view(['POST'])
def add_marks(request):
    data = request.data

    faculty_id = data.get('faculty_id')
    student_id = data.get('student_id')
    subject_id = data.get('subject_id')
    class_id = data.get('class_id')
    exam_type = data.get('exam_type')
    marks_value = data.get('marks')
    max_marks = data.get('max_marks')

    # 🔒 Permission check
    if not can_manage_marks(faculty_id, class_id, subject_id):
        return Response({"error": "Not authorized"}, status=403)

    # 🚨 Prevent duplicate
    if Marks.objects.filter(
        student_id=student_id,
        subject_id=subject_id,
        exam_type=exam_type
    ).exists():
        return Response({"error": "Marks already exist"}, status=400)

    mark = Marks.objects.create(
        student_id=student_id,
        subject_id=subject_id,
        class_group_id=class_id,
        faculty_id=faculty_id,
        exam_type=exam_type,
        marks=marks_value,
        max_marks=max_marks
    )

    return Response({"message": "Marks added successfully"}, status=201)


@api_view(['PUT'])
def update_marks(request, mark_id):
    data = request.data

    faculty_id = data.get('faculty_id')
    marks_value = data.get('marks')

    try:
        mark = Marks.objects.get(id=mark_id)
    except Marks.DoesNotExist:
        return Response({"error": "Marks not found"}, status=404)

    # 🔒 Permission check
    if not can_manage_marks(faculty_id, mark.class_group_id, mark.subject_id):
        return Response({"error": "Not authorized"}, status=403)

    mark.marks = marks_value
    mark.save()

    return Response({"message": "Marks updated successfully"})


@api_view(['GET'])
def get_marks_by_class(request, class_id):
    faculty_id = request.GET.get('faculty_id')

    marks = Marks.objects.filter(class_group_id=class_id)

    result = []
    for m in marks:
        # 🔒 Restrict if not allowed
        if not can_manage_marks(faculty_id, class_id, m.subject_id):
            continue

        result.append({
            "id": m.id,
            "student_id": m.student_id,
            "subject_id": m.subject_id,
            "marks": m.marks,
            "exam_type": m.exam_type
        })

    return Response(result)


@api_view(['POST'])
def bulk_upsert_marks(request):
    data = request.data  # list of marks

    for item in data:
        faculty_id = item.get('faculty_id')
        student_id = item.get('student_id')
        subject_id = item.get('subject_id')
        class_id = item.get('class_id')
        exam_type = item.get('exam_type')

        # 🔒 Permission check
        if not can_manage_marks(faculty_id, class_id, subject_id):
            return Response({"error": "Not authorized"}, status=403)

        mark, created = Marks.objects.update_or_create(
            student_id=student_id,
            subject_id=subject_id,
            exam_type=exam_type,
            defaults={
                "class_group_id": class_id,
                "faculty_id": faculty_id,
                "marks": item.get('marks'),
                "max_marks": item.get('max_marks')
            }
        )

    return Response({"message": "Marks saved successfully"})

@api_view(['GET'])
def get_marks_for_entry(request):
    class_id = request.GET.get('class_id')
    subject_id = request.GET.get('subject_id')
    exam_type = request.GET.get('exam_type')

    marks = Marks.objects.filter(
        class_group_id=class_id,
        subject_id=subject_id,
        exam_type=exam_type
    )

    result = {m.student_id: m.marks for m in marks}

    return Response(result)


from rest_framework.decorators import api_view
from timetable.models import AcademicLoad

@api_view(['GET'])
def get_assignments(request, faculty_id):
    loads = AcademicLoad.objects.filter(faculty_id=faculty_id)

    data = [
        {
            "class_id": l.class_group.id,
            "class_name": l.class_group.name,
            "subject_id": l.subject.id,
            "subject_name": l.subject.name,
        }
        for l in loads
    ]

    return Response({
        "role": "faculty",
        "assignments": data
    })

from timetable.models import Student

@api_view(['GET'])
def get_students_by_class(request, class_id):
    students = Student.objects.filter(class_group_id=class_id)

    data = [
        {"id": s.id, "name": s.name}
        for s in students
    ]

    return Response(data)


from rest_framework.decorators import api_view
from rest_framework.response import Response
from django.db.models import Sum
from timetable.models import Student
from .models import Marks


def calculate_grade(percentage):
    if percentage >= 90:
        return "A+"
    elif percentage >= 75:
        return "A"
    elif percentage >= 60:
        return "B"
    elif percentage >= 50:
        return "C"
    else:
        return "F"


@api_view(['GET'])
def get_class_result(request, class_id):
    students = Student.objects.filter(class_group_id=class_id)

    result = []

    for student in students:
        marks = Marks.objects.filter(student=student)

        total = sum(m.marks for m in marks)
        max_total = sum(m.max_marks for m in marks)

        percentage = (total / max_total * 100) if max_total > 0 else 0
        grade = calculate_grade(percentage)

        subjects = [
            {
                "subject": m.subject.name,
                "marks": m.marks,
                "max_marks": m.max_marks
            }
            for m in marks
        ]

        result.append({
            "student_id": student.id,
            "student_name": student.name,
            "total": total,
            "max_total": max_total,
            "percentage": round(percentage, 2),
            "grade": grade,
            "subjects": subjects
        })

    return Response(result)


