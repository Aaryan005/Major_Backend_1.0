from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver


# -----------------------------------------------------
# SUBJECT
# -----------------------------------------------------
class Subject(models.Model):
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=20, blank=True, null=True)
    is_lab = models.BooleanField(default=False)  # ✅ NEW

    def save(self, *args, **kwargs):
        self.name = self.name.upper()
        if self.code:
            self.code = self.code.upper()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name} ({self.code})" if self.code else self.name


# -----------------------------------------------------
# FACULTY
# -----------------------------------------------------
class Faculty(models.Model):
    name = models.CharField(max_length=150)
    college_id = models.CharField(max_length=50, unique=True)
    subjects = models.ManyToManyField(Subject, related_name="faculties", blank=True)

    # [{"day": 0, "period": 3}, ...]
    unavailable_slots = models.JSONField(default=list, blank=True)

    def __str__(self):
        return f"{self.name} - {self.college_id}"


# -----------------------------------------------------
# ROOM
# -----------------------------------------------------
class Room(models.Model):
    name = models.CharField(max_length=80, unique=True)
    capacity = models.PositiveIntegerField()
    is_lab = models.BooleanField(default=False)  # 🔥 NEW

    def __str__(self):
        t = "LAB" if self.is_lab else "CLASS"
        return f"{self.name} ({t}, {self.capacity})"


# -----------------------------------------------------
# CLASS GROUP
# -----------------------------------------------------
from django.db import models


class ClassGroup(models.Model):
    name = models.CharField(max_length=80, unique=True)
    strength = models.PositiveIntegerField()

    # ==============================
    # TIMETABLE CONFIG (NEW)
    # ==============================
    working_days = models.PositiveIntegerField(default=5)
    periods_per_day = models.PositiveIntegerField(default=6)
    lunch_period = models.PositiveIntegerField(null=True, blank=True)

    def __str__(self):
        return f"{self.name} ({self.strength})"



# -----------------------------------------------------
# STUDENT
# -----------------------------------------------------
class Student(models.Model):
    name = models.CharField(max_length=150)
    college_id = models.CharField(max_length=50, unique=True)
    email = models.EmailField(null=True, blank=True)
    class_group = models.ForeignKey(
        ClassGroup, on_delete=models.CASCADE, related_name="students"
    )

    def __str__(self):
        return f"{self.name} ({self.college_id})"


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
        ("sr", "Student"),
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
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    college_id = models.CharField(max_length=100, unique=True, null=True, blank=True)
    dob = models.DateField(null=True, blank=True)
    is_first_login = models.BooleanField(default=True)

    profile_image = models.ImageField(upload_to="profile_images/", null=True, blank=True)

    def __str__(self):
        return f"{self.user.username} ({self.college_id})"


# -----------------------------------------------------
# SIGNAL – ENSURE USER PROFILE EXISTS
# -----------------------------------------------------
@receiver(post_save, sender=User)
def ensure_user_profile(sender, instance, created, **kwargs):
    from django.apps import apps
    UserProfileModel = apps.get_model('timetable', 'UserProfile')

    if created:
        UserProfileModel.objects.create(user=instance)
    else:
        try:
            instance.profile
        except UserProfileModel.DoesNotExist:
            UserProfileModel.objects.create(user=instance)
