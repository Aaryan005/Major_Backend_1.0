from django.contrib import admin
from .models import (
    Subject, Room, ClassGroup, Faculty, Student,
    TimetableEntry, ClassSubjectAssignment,
    TimetableEditLog
)


# ----------------------- SUBJECT -----------------------
@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'department', 'is_lab', 'is_active')
    list_filter = ('department', 'is_lab', 'is_active')
    search_fields = ('code', 'name')



# ----------------------- ROOM -----------------------
@admin.register(Room)
class RoomAdmin(admin.ModelAdmin):
    list_display = ('name', 'capacity')


# ----------------------- CLASS GROUP -----------------------
@admin.register(ClassGroup)
class ClassGroupAdmin(admin.ModelAdmin):
    list_display = (
        'name',
        'strength',
        'working_days',
        'periods_per_day',
        'lunch_period',
        'is_active',
    )


# ----------------------- STUDENT -----------------------
@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ('name', 'college_id', 'class_group')


# ----------------------- FACULTY -----------------------
@admin.register(Faculty)
class FacultyAdmin(admin.ModelAdmin):
    list_display = ('name', 'college_id', 'department', 'is_active')
    list_filter = ('department', 'is_active')
    search_fields = ('name', 'college_id')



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
