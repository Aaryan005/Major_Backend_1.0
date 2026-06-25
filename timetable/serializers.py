from rest_framework import serializers
from django.contrib.auth import get_user_model
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .models import (
    Subject, Room, ClassGroup, Faculty, Student,
    TimetableEntry, ClassSubjectAssignment, ClassCoordinator,
    TimetableEditLog, UserProfile, UserRole,
    AcademicLoad
)

User = get_user_model()

# ---------------------------------------------------------
# SUBJECT
# ---------------------------------------------------------

class SubjectSerializer(serializers.ModelSerializer):
    class Meta:
        model = Subject
        fields = (
            "id",
            "code",
            "name",
            "is_lab",
            "department",
            "is_active",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("created_at", "updated_at")




# ---------------------------------------------------------
# ROOM
# ---------------------------------------------------------
class RoomSerializer(serializers.ModelSerializer):
    class Meta:
        model = Room
        fields = ["id", "name", "capacity", "is_lab"]  # ✅ REQUIRED


# ---------------------------------------------------------
# CLASS GROUP
# ---------------------------------------------------------
class ClassGroupSerializer(serializers.ModelSerializer):
    class Meta:
        model = ClassGroup
        fields = [
            "id",
            "name",
            "strength",
            "working_days",
            "periods_per_day",
            "lunch_period",
        ]
        read_only_fields = ["id"]

    def validate(self, attrs):
        working_days = attrs.get("working_days", self.instance.working_days if self.instance else 5)
        periods_per_day = attrs.get("periods_per_day", self.instance.periods_per_day if self.instance else 6)
        lunch_period = attrs.get("lunch_period")

        if lunch_period is not None and lunch_period >= periods_per_day:
            raise serializers.ValidationError(
                "Lunch period must be less than periods per day"
            )

        if working_days <= 0 or periods_per_day <= 0:
            raise serializers.ValidationError(
                "Working days and periods per day must be positive numbers"
            )

        return attrs





# ---------------------------------------------------------
# FACULTY
# ---------------------------------------------------------
class FacultySerializer(serializers.ModelSerializer):
    class Meta:
        model = Faculty
        fields = (
            "id",
            "college_id",
            "name",
            "department",

            # 🔹 New Profile Fields
            "designation",
            "mobile_no",
            "date_of_joining",
            "total_experience",
            "highest_qualification",
            "email",

            # 🔹 Availability
            "unavailable_slots",

            # 🔹 Status
            "is_active",

            # 🔹 Metadata
            "created_at",
            "updated_at",
        )

        read_only_fields = (
            "created_at",
            "updated_at",
        )


# ---------------------------------------------------------
# CLASS–SUBJECT ASSIGNMENT (WITH HOURS/WEEK)
# ---------------------------------------------------------
class ClassSubjectAssignmentSerializer(serializers.ModelSerializer):
    subject_name = serializers.StringRelatedField(
        source="subject", read_only=True
    )

    class Meta:
        model = ClassSubjectAssignment
        fields = (
            "id",
            "class_group",
            "subject",
            "subject_name",
            "hours_per_week",
        )


# ---------------------------------------------------------
# TIMETABLE ENTRY (DISPLAY + EDIT)
# ---------------------------------------------------------
class TimetableEntrySerializer(serializers.ModelSerializer):
    # Display-only fields
    subject_name = serializers.StringRelatedField(
        source="subject", read_only=True
    )
    faculty_name = serializers.StringRelatedField(
        source="faculty", read_only=True
    )
    room_name = serializers.StringRelatedField(
        source="room", read_only=True
    )

    # Editable fields
    subject = serializers.PrimaryKeyRelatedField(
        queryset=Subject.objects.all(), write_only=True
    )
    faculty = serializers.PrimaryKeyRelatedField(
        queryset=Faculty.objects.all(),
        write_only=True,
        allow_null=True
    )
    room = serializers.PrimaryKeyRelatedField(
        queryset=Room.objects.all(),
        write_only=True,
        allow_null=True
    )

    # 🔴 LAB SUPPORT (NEW)
    is_lab = serializers.BooleanField(required=False)
    batch = serializers.IntegerField(required=False, allow_null=True)

    class Meta:
        model = TimetableEntry
        fields = (
            "id",
            "class_group",
            "day",
            "period",

            "subject",
            "faculty",
            "room",

            "subject_name",
            "faculty_name",
            "room_name",

            "is_lab",
            "batch",

            "locked",
            "source",
        )


# ---------------------------------------------------------
# CLASS COORDINATOR
# ---------------------------------------------------------
class ClassCoordinatorSerializer(serializers.ModelSerializer):
    class Meta:
        model = ClassCoordinator
        fields = "__all__"


# ---------------------------------------------------------
# USER SERIALIZER
# ---------------------------------------------------------
class UserSerializer(serializers.ModelSerializer):
    role = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ("id", "username", "email", "role")

    def get_role(self, obj):
        return getattr(obj.role, "role", None)


# ---------------------------------------------------------
# JWT LOGIN (ROLE AWARE)
# ---------------------------------------------------------
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from django.contrib.auth import get_user_model
from timetable.models import UserProfile

User = get_user_model()


class MyTokenObtainPairSerializer(TokenObtainPairSerializer):

    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)

        # Safe role fetch
        role = getattr(user.role, "role", None)

        token["role"] = role
        token["username"] = user.username
        token["email"] = user.email

        return token

    def validate(self, attrs):

        username_input = (attrs.get("username") or "").strip()
        password = (attrs.get("password") or "").strip()

        user = None

        # -----------------------------------
        # Allow login using username OR college_id
        # -----------------------------------
        try:
            user = User.objects.get(username=username_input)
        except User.DoesNotExist:
            try:
                profile = UserProfile.objects.get(college_id=username_input)
                user = profile.user
            except UserProfile.DoesNotExist:
                raise serializers.ValidationError("Invalid username or password.")

        profile = user.profile

        # -----------------------------------
        # Password Validation
        # -----------------------------------
        valid_password = user.check_password(password)

        # Allow DOB only if first login
        if not valid_password and profile.is_first_login and profile.dob:
            if password == profile.dob.strftime("%d%m%Y"):
                valid_password = True

        if not valid_password:
            raise serializers.ValidationError("Invalid username or password.")

        # -----------------------------------
        # Role Resolution
        # -----------------------------------
        if user.is_superuser:
            resolved_role = "admin"
        else:
            resolved_role = getattr(user.role, "role", None)

        if not resolved_role:
            raise serializers.ValidationError("Unauthorized: role not assigned.")

        # -----------------------------------
        # Generate Token
        # -----------------------------------
        refresh = self.get_token(user)

        from timetable.models import Faculty

        faculty = Faculty.objects.filter(college_id=user.username).first()

        return {
            "refresh": str(refresh),
            "access": str(refresh.access_token),
            "user": {
                "id": user.id,
                "username": user.username,  # College ID
                "name": faculty.name if faculty else "",  # 🔥 ADD THIS
                "email": user.email,
                "role": resolved_role,
            },
            "must_change_password": profile.is_first_login,
        }





# ---------------------------------------------------------
# ACADEMIC LOAD SERIALIZER (WITH NAMES)
# ---------------------------------------------------------


class AcademicLoadSerializer(serializers.ModelSerializer):
    faculty_name = serializers.CharField(source="faculty.name")
    subject_name = serializers.CharField(source="subject.name")
    class_name = serializers.CharField(source="class_group.name")

    class Meta:
        model = AcademicLoad
        fields = [
            "id",
            "faculty_name",
            "subject_name",
            "class_name",
            "university_L",
            "university_T",
            "university_P",
            "required_load",
            "actual_load",
            "difference",
        ]



# ---------------------------------------------------------
# STUDENT SERIALIZER (WITH CLASS NAME)
# ---------------------------------------------------------


from rest_framework import serializers
from .models import Student, ClassGroup


class StudentSerializer(serializers.ModelSerializer):

    class_name = serializers.CharField(write_only=True, required=False)
    class_display = serializers.CharField(
        source="class_group.name",
        read_only=True
    )

    dob = serializers.DateField(required=False, allow_null=True)  # ✅ ADD THIS
    class_id = serializers.IntegerField(source="class_group.id", read_only=True)
    class Meta:
        model = Student
        fields = [
            "id",
            "college_id",
            "roll_number",
            "name",
            "email",
            "batch",
            "dob",
            "class_id",# ✅ ADD HERE
            "class_name",
            "class_display",
        ]

    def create(self, validated_data):
        class_name = validated_data.pop("class_name")

        try:
            class_group = ClassGroup.objects.get(name=class_name)
        except ClassGroup.DoesNotExist:
            raise serializers.ValidationError(
                {"class_name": "Class does not exist"}
            )

        return Student.objects.create(
            class_group=class_group,
            **validated_data
        )

    def update(self, instance, validated_data):
        class_name = validated_data.pop("class_name", None)

        if class_name:
            try:
                instance.class_group = ClassGroup.objects.get(name=class_name)
            except ClassGroup.DoesNotExist:
                raise serializers.ValidationError(
                    {"class_name": "Class does not exist"}
                )

        for attr, value in validated_data.items():
            setattr(instance, attr, value)

        instance.save()
        return instance