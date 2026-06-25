from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth.models import User

from timetable.models import Student, Faculty, UserProfile, UserRole


# ---------------------------
# STUDENT SIGNAL
# ---------------------------
@receiver(post_save, sender=Student)
def create_user_for_student(sender, instance, created, **kwargs):

    # ✅ Run only on create
    if not created:
        return

    username = instance.college_id

    # ✅ Skip if no college_id
    if not username:
        return

    # ✅ Create or get user
    user, user_created = User.objects.get_or_create(username=username)

    # ✅ Ensure password is set
    # ✅ Ensure password is set (DOB based)
    if user_created or not user.has_usable_password():

        if instance.dob:
            password = instance.dob.strftime("%d%m%Y")  # DDMMYYYY
        else:
            password = "123456"  # fallback if DOB missing

        user.set_password(password)
        user.save()


    # ✅ Create/update profile
    profile, _ = UserProfile.objects.get_or_create(user=user)
    profile.college_id = instance.college_id

    # ✅ Always set first login true for new student
    profile.is_first_login = True
    profile.save()

    # ✅ Assign role
    role, _ = UserRole.objects.get_or_create(user=user)
    role.role = "student"
    role.save()

    # ✅ SAFELY LINK USER (IMPORTANT FIX)
    if hasattr(instance, "user") and instance.user is None:
        Student.objects.filter(pk=instance.pk).update(user=user)


# ---------------------------
# FACULTY SIGNAL
# ---------------------------
@receiver(post_save, sender=Faculty)
def create_user_for_faculty(sender, instance, created, **kwargs):

    # ✅ Run only on create
    if not created:
        return

    username = instance.college_id

    # ✅ Skip if no college_id
    if not username:
        return

    # ✅ Create or get user
    user, user_created = User.objects.get_or_create(username=username)

    # ✅ Ensure password is set
    if user_created or not user.has_usable_password():
        user.set_password("123456")
        user.save()

    # ✅ Create/update profile
    profile, created_profile = UserProfile.objects.get_or_create(user=user)
    profile.college_id = instance.college_id

    # ✅ Only first time
    if created_profile:
        profile.is_first_login = True

    profile.save()

    # ✅ Assign role
    role, _ = UserRole.objects.get_or_create(user=user)
    role.role = "faculty"
    role.save()

    # ✅ SAFELY LINK USER (IMPORTANT FIX)
    if hasattr(instance, "user") and instance.user is None:
        Faculty.objects.filter(pk=instance.pk).update(user=user)