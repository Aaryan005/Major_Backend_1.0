from rest_framework import serializers
from django.contrib.auth import get_user_model
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .models import (
    Subject, Room, ClassGroup, Faculty, Student,
    TimetableEntry, ClassSubjectAssignment, ClassCoordinator,
    TimetableEditLog, UserProfile, UserRole
)

User = get_user_model()

# ---------------------------------------------------------
# SUBJECT
# ---------------------------------------------------------
class SubjectSerializer(serializers.ModelSerializer):
    class Meta:
        model = Subject
        fields = "__all__"

    def validate(self, data):
        name = (data.get("name") or "").strip()
        code = (data.get("code") or "").strip()

        if not name:
            raise serializers.ValidationError("Subject name is required.")

        qs = Subject.objects.filter(name__iexact=name)
        if self.instance:
            qs = qs.exclude(id=self.instance.id)
        if qs.exists():
            raise serializers.ValidationError("Subject already exists.")

        if code:
            qs = Subject.objects.filter(code__iexact=code)
            if self.instance:
                qs = qs.exclude(id=self.instance.id)
            if qs.exists():
                raise serializers.ValidationError("Subject code already exists.")

        data["name"] = name
        data["code"] = code or None
        data["is_lab"] = data.get("is_lab", False)  # ✅ default safety
        return data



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
        fields = ["id", "name", "strength"]
        read_only_fields = ["id"]




# ---------------------------------------------------------
# STUDENT
# ---------------------------------------------------------
class StudentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Student
        fields = "__all__"


# ---------------------------------------------------------
# FACULTY
# ---------------------------------------------------------
class FacultySerializer(serializers.ModelSerializer):
    subjects = SubjectSerializer(many=True, read_only=True)
    subject_ids = serializers.PrimaryKeyRelatedField(
        queryset=Subject.objects.all(),
        many=True,
        write_only=True,
        required=False
    )

    class Meta:
        model = Faculty
        fields = (
            "id", "name", "college_id",
            "subjects", "subject_ids",
            "unavailable_slots"
        )

    def create(self, validated_data):
        subject_ids = validated_data.pop("subject_ids", [])
        faculty = Faculty.objects.create(**validated_data)
        faculty.subjects.set(subject_ids)
        return faculty

    def update(self, instance, validated_data):
        subject_ids = validated_data.pop("subject_ids", None)
        instance = super().update(instance, validated_data)
        if subject_ids is not None:
            instance.subjects.set(subject_ids)
        return instance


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
class MyTokenObtainPairSerializer(TokenObtainPairSerializer):

    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token["role"] = getattr(user.role, "role", None)
        token["username"] = user.username
        token["email"] = user.email
        return token

    def validate(self, attrs):
        username_input = (attrs.get("username") or "").strip()
        password = (attrs.get("password") or "").strip()

        user = None
        try:
            user = User.objects.get(username=username_input)
        except User.DoesNotExist:
            try:
                profile = UserProfile.objects.get(college_id=username_input)
                user = profile.user
            except UserProfile.DoesNotExist:
                raise serializers.ValidationError("Invalid username or password.")

        profile = user.profile
        valid_password = user.check_password(password)

        if not valid_password and profile.dob:
            if password == profile.dob.strftime("%d%m%Y"):
                valid_password = True

        if not valid_password:
            raise serializers.ValidationError("Invalid username or password.")

        # ROLE RESOLUTION
        if user.is_superuser:
            resolved_role = "admin"
        elif ClassCoordinator.objects.filter(coordinator=user).exists():
            resolved_role = "coordinator"
        elif Faculty.objects.filter(college_id=profile.college_id).exists():
            resolved_role = "faculty"
        elif Student.objects.filter(college_id=profile.college_id).exists():
            resolved_role = "sr"
        else:
            resolved_role = getattr(user.role, "role", None)

        if not resolved_role:
            raise serializers.ValidationError("Unauthorized: role not assigned.")

        UserRole.objects.update_or_create(
            user=user,
            defaults={"role": resolved_role}
        )

        refresh = self.get_token(user)
        return {
            "refresh": str(refresh),
            "access": str(refresh.access_token),
            "user": {
                "id": user.id,
                "username": user.username,
                "email": user.email,
                "role": resolved_role,
            },
            "must_change_password": profile.is_first_login,
        }
