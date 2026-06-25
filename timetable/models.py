from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver


# -----------------------------------------------------
# SUBJECT
# -----------------------------------------------------
from django.db import models


class Subject(models.Model):
    """
    Subject = master academic entity.
    No class, no teacher, no load here.
    """

    code = models.CharField(
        max_length=20,
        unique=True,
        help_text="University subject code (CS201, MA101, etc.)"
    )

    name = models.CharField(
        max_length=150,
        help_text="Subject name"
    )

    is_lab = models.BooleanField(
        default=False,
        help_text="Whether subject is LAB"
    )

    department = models.CharField(
        max_length=100,
        help_text="Department offering the subject"
    )

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["department", "code"]
        unique_together = ("code", "department")

    def save(self, *args, **kwargs):
        self.code = self.code.upper()
        self.name = self.name.upper()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.code} - {self.name}"



# -----------------------------------------------------
# FACULTY
# -----------------------------------------------------
from django.db import models


class Faculty(models.Model):
    """
    Faculty = identity + availability.
    Teaching load and subject assignment handled separately.
    """

    college_id = models.CharField(
        max_length=50,
        unique=True,
        help_text="Unique faculty ID provided by college/university",
        null = True,
        blank = True
    )

    name = models.CharField(
        max_length=150,
        help_text="Full name of the faculty"
    )

    department = models.CharField(
        max_length=100,
        help_text="Department (CSE, IT, ECE, etc.)"
    )
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="faculty_profile",
        null=True,
        blank=True,
        help_text="Linked user account for faculty login"
    )

    # 🔹 NEW PROFILE FIELDS (For Faculty Portal Only)

    designation = models.CharField(
        max_length=100,
        blank=True,
        null=True
    )

    date_of_birth = models.DateField(
        blank=True,
        null=True,
        help_text="Faculty date of birth used for first login"
    )


    mobile_no = models.CharField(
        max_length=15,
        blank=True,
        null=True
    )

    date_of_joining = models.DateField(
        blank=True,
        null=True
    )

    total_experience = models.FloatField(
        blank=True,
        null=True,
        help_text="Experience in years"
    )

    highest_qualification = models.CharField(
        max_length=150,
        blank=True,
        null=True
    )

    email = models.EmailField(
        blank=True,
        null=True,
        unique=True
    )

    # 🔹 Availability (Already Good)

    # Example:
    # [{"day": 0, "period": 3}, {"day": 2, "period": 5}]
    unavailable_slots = models.JSONField(
        default=list,
        blank=True,
        help_text="Slots where faculty is unavailable"
    )

    is_active = models.BooleanField(
        default=True,
        help_text="Inactive faculty will not be used in timetable generation"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["department", "name"]

    def __str__(self):
        return f"{self.name} ({self.college_id})"




# -----------------------------------------------------
# ROOM
# -----------------------------------------------------
class Room(models.Model):

    name = models.CharField(max_length=100, unique=True)
    capacity = models.IntegerField()

    is_lab = models.BooleanField(default=False)

    has_projector = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name


# -----------------------------------------------------
# CLASS GROUP
# -----------------------------------------------------
from django.db import models


class ClassGroup(models.Model):
    """
    Represents ONE timetable unit.
    Example: CSE-2-A, IT-3-B
    """

    name = models.CharField(
        max_length=80,
        unique=True,
        help_text="Class identifier (e.g. CSE-2-A)"
    )

    @property
    def strength(self):
        return self.students.count()

    # ==============================
    # TIMETABLE CONFIGURATION
    # ==============================
    working_days = models.PositiveIntegerField(
        default=5,
        help_text="Number of working days per week"
    )

    periods_per_day = models.PositiveIntegerField(
        default=6,
        help_text="Total periods per day"
    )

    lunch_period = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text="Index of lunch period (0-based). Leave empty if none."
    )

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.strength})"




# -----------------------------------------------------
# Students
# -----------------------------------------------------

class Student(models.Model):

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        null=True,
        blank=True
    )

    college_id = models.CharField(
        max_length=30,
        unique=True,
        null = True,
        blank = True
    )

    roll_number = models.CharField(
        max_length=20
    )

    name = models.CharField(max_length=120)

    email = models.EmailField(blank=True, null=True)

    dob = models.DateField(null=True, blank=True)

    batch = models.PositiveIntegerField(
        help_text="Admission year, e.g. 2022"
    )

    class_group = models.ForeignKey(
        ClassGroup,
        on_delete=models.CASCADE,
        related_name="students"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.college_id} - {self.name}"


# -----------------------------------------------------
# CLASS–SUBJECT ASSIGNMENT (WITH HOURS/WEEK)
# -----------------------------------------------------
class ClassSubjectAssignment(models.Model):
    class_group = models.ForeignKey(
        ClassGroup,
        on_delete=models.CASCADE,
        related_name="assigned_subjects"
    )
    subject = models.ForeignKey(
        Subject,
        on_delete=models.CASCADE,
        related_name="assigned_classes"
    )
    hours_per_week = models.PositiveIntegerField(default=1)

    class Meta:
        unique_together = ('class_group', 'subject')

    def __str__(self):
        return (
            f"{self.class_group.name} - "
            f"{self.subject.name} "
            f"({self.hours_per_week}/week)"
        )


# -----------------------------------------------------
# TIMETABLE ENTRY
# -----------------------------------------------------
DAYS = [
    (0, "Monday"),
    (1, "Tuesday"),
    (2, "Wednesday"),
    (3, "Thursday"),
    (4, "Friday"),
    (5, "Saturday"),   # manual-only day
]

class TimetableEntry(models.Model):
    class_group = models.ForeignKey(
        ClassGroup, on_delete=models.CASCADE, related_name='timetable_entries'
    )
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE)
    faculty = models.ForeignKey(
        Faculty, on_delete=models.SET_NULL, null=True, blank=True
    )
    room = models.ForeignKey(
        Room, on_delete=models.SET_NULL, null=True, blank=True
    )

    day = models.IntegerField(choices=DAYS)
    period = models.PositiveIntegerField()

    locked = models.BooleanField(default=False)

    source = models.CharField(
        max_length=10,
        choices=(("auto", "Auto"), ("manual", "Manual")),
        default="auto"
    )

    # 🔴 ADD THESE TWO FIELDS
    is_lab = models.BooleanField(default=False)

    batch = models.PositiveSmallIntegerField(
        choices=((1, "Batch 1"), (2, "Batch 2")),
        null=True,
        blank=True
    )

    class Meta:
        # 🔴 CHANGE unique_together
        unique_together = ('class_group', 'day', 'period', 'batch')
        ordering = ['day', 'period']

    def __str__(self):
        return f"{self.class_group} {self.get_day_display()} P{self.period}"


# -----------------------------------------------------
# TIMETABLE EDIT LOG
# -----------------------------------------------------
class TimetableEditLog(models.Model):
    entry = models.ForeignKey(
        TimetableEntry, on_delete=models.CASCADE, related_name='edit_logs'
    )
    edited_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    previous_state = models.JSONField()
    new_state = models.JSONField()
    reason = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"Edit by {self.edited_by} on {self.timestamp}"


# -----------------------------------------------------
# CLASS COORDINATOR
# -----------------------------------------------------
class ClassCoordinator(models.Model):
    assigned_class = models.OneToOneField(ClassGroup, on_delete=models.CASCADE)
    coordinator = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        limit_choices_to={'is_staff': False},
    )
    assigned_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.coordinator.username} → {self.assigned_class.name}"


# -----------------------------------------------------
# USER ROLE (RBAC)
# -----------------------------------------------------
class UserRole(models.Model):
    ROLE_CHOICES = [
        ("admin", "Admin"),
        ("coordinator", "Coordinator"),
        ("cr", "Class Representative"),
        ("student", "Student"),
        ("hod", "Head of Department"),
        ("director", "Director"),
        ("faculty", "Faculty"),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="role")
    role = models.CharField(max_length=50, choices=ROLE_CHOICES, default="faculty")

    def __str__(self):
        return f"{self.user.username} - {self.role}"


# -----------------------------------------------------
# USER PROFILE
# -----------------------------------------------------
class UserProfile(models.Model):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="profile"
    )

    college_id = models.CharField(
        max_length=100,
        unique=True,
        db_index=True,
        null = True,
        blank = True
    )

    dob = models.DateField(null=True, blank=True)
    is_first_login = models.BooleanField(default=True)

    profile_image = models.ImageField(
        upload_to="profile_images/",
        null=True,
        blank=True
    )


# -----------------------------------------------------
# SIGNAL – ENSURE USER PROFILE EXISTS
# -----------------------------------------------------
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.apps import apps

@receiver(post_save, sender=User)
def ensure_user_related_models(sender, instance, created, **kwargs):

    UserProfileModel = apps.get_model('timetable', 'UserProfile')
    UserRoleModel = apps.get_model('timetable', 'UserRole')

    if created:
        UserProfileModel.objects.create(user=instance)
        UserRoleModel.objects.create(user=instance)
    else:
        if not hasattr(instance, "profile"):
            UserProfileModel.objects.create(user=instance)

        if not hasattr(instance, "role"):
            UserRoleModel.objects.create(user=instance)




class ClassSubjectFaculty(models.Model):
    class_group = models.ForeignKey(
        ClassGroup, on_delete=models.CASCADE
    )
    subject = models.ForeignKey(
        Subject, on_delete=models.CASCADE
    )
    faculty = models.ForeignKey(
        Faculty, on_delete=models.CASCADE
    )

    class Meta:
        unique_together = ("class_group", "subject")


# -----------------------------------------------------
# Academic Load
# -----------------------------------------------------

class AcademicLoad(models.Model):
    faculty = models.ForeignKey("Faculty", on_delete=models.CASCADE)
    subject = models.ForeignKey("Subject", on_delete=models.CASCADE)
    class_group = models.ForeignKey("ClassGroup", on_delete=models.CASCADE)

    university_L = models.IntegerField(default=0)
    university_T = models.IntegerField(default=0)
    university_P = models.IntegerField(default=0)

    required_load = models.IntegerField(default=0)
    actual_load = models.IntegerField(default=0)
    difference = models.IntegerField(default=0)



    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("faculty", "subject", "class_group")

    def __str__(self):
        return f"{self.faculty.name} - {self.subject.name} - {self.class_group.name}"




class LectureAlert(models.Model):
    STATUS = [
        ('PENDING', 'Pending'),
        ('RESPONDED', 'Responded'),
        ('ESCALATED', 'Escalated'),
        ('CLOSED', 'Closed'),
    ]

    RESPONSE_CHOICES = [
        ('ON_THE_WAY', 'On the way'),
        ('VIRTUAL', 'Join virtually'),
        ('NOT_COMING', 'Not coming'),
    ]

    timetable_entry = models.ForeignKey('TimetableEntry', on_delete=models.CASCADE)

    faculty = models.ForeignKey('Faculty', on_delete=models.CASCADE)
    class_group = models.ForeignKey('ClassGroup', on_delete=models.CASCADE)

    triggered_by = models.ForeignKey('Student', on_delete=models.SET_NULL, null=True)

    status = models.CharField(max_length=20, choices=STATUS, default='PENDING')
    response = models.CharField(max_length=20, choices=RESPONSE_CHOICES, null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    responded_at = models.DateTimeField(null=True, blank=True)
    escalated_at = models.DateTimeField(null=True, blank=True)