from django.contrib import admin
from .models import (
    Subject, Room, ClassGroup, Faculty, Student,
    TimetableEntry, ClassSubjectAssignment,
    TimetableEditLog
)


# ----------------------- SUBJECT -----------------------
@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ('name', 'code')


# ----------------------- ROOM -----------------------
@admin.register(Room)
class RoomAdmin(admin.ModelAdmin):
    list_display = ('name', 'capacity')


# ----------------------- CLASS GROUP -----------------------
@admin.register(ClassGroup)
class ClassGroupAdmin(admin.ModelAdmin):
    list_display = ('name', 'strength')


# ----------------------- STUDENT -----------------------
@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ('name', 'college_id', 'class_group')


# ----------------------- FACULTY -----------------------
@admin.register(Faculty)
class FacultyAdmin(admin.ModelAdmin):
    list_display = ('name', 'college_id', 'get_subjects')
    filter_horizontal = ('subjects',)

    def get_subjects(self, obj):
        return ", ".join([s.name for s in obj.subjects.all()])
    get_subjects.short_description = "Subjects"


# ----------------------- CLASS–SUBJECT ASSIGNMENT -----------------------
@admin.register(ClassSubjectAssignment)
class ClassSubjectAssignmentAdmin(admin.ModelAdmin):
    list_display = ('class_group', 'subject')


# ----------------------- TIMETABLE ENTRY -----------------------
@admin.register(TimetableEntry)
class TimetableEntryAdmin(admin.ModelAdmin):
    list_display = ('class_group', 'day', 'period', 'subject', 'faculty', 'room', 'locked')
    list_filter = ('class_group', 'day', 'period', 'locked')


# ----------------------- TIMETABLE EDIT LOG -----------------------
@admin.register(TimetableEditLog)
class TimetableEditLogAdmin(admin.ModelAdmin):
    list_display = ('entry', 'edited_by', 'timestamp')
    readonly_fields = ('timestamp', 'previous_state', 'new_state', 'edited_by')
