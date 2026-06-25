from django.db import models
from timetable.models import Student, ClassGroup, Subject, Faculty


class Attendance(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    class_group = models.ForeignKey(ClassGroup, on_delete=models.CASCADE)
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE)
    faculty = models.ForeignKey(Faculty, on_delete=models.CASCADE)

    date = models.DateField()
    period = models.IntegerField()

    status = models.CharField(
        max_length=10,
        choices=[("present", "Present"), ("absent", "Absent")],
        default="present"
    )

    class Meta:
        unique_together = ('student', 'date', 'period')

    def __str__(self):
        return f"{self.student} - {self.date} - {self.status}"

from django.db import models


class Marks(models.Model):
    student = models.ForeignKey('timetable.Student', on_delete=models.CASCADE)
    subject = models.ForeignKey('timetable.Subject', on_delete=models.CASCADE)
    class_group = models.ForeignKey('timetable.ClassGroup', on_delete=models.CASCADE)

    faculty = models.ForeignKey('timetable.Faculty', on_delete=models.CASCADE)

    exam_type = models.CharField(max_length=50)
    marks = models.FloatField()
    max_marks = models.FloatField()

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('student', 'subject', 'exam_type')

    def __str__(self):
        return f"{self.student} - {self.subject} ({self.exam_type})"