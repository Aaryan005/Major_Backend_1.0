from rest_framework import permissions
from rest_framework.permissions import BasePermission

# ============================================================
# 🔸 SHARED HELPER — Avoids repeated code in all role checks
# ============================================================
def user_has_role(request, role_name: str) -> bool:
    return (
        hasattr(request.user, "role") and
        request.user.role and
        request.user.role.role == role_name
    )

# ============================================================
# 🔹 STANDARD PERMISSIONS
# ============================================================
class IsAdminOrReadOnly(permissions.BasePermission):
    """
    Allow read-only to any user.
    Allow write operations only to admin users (Django admin/staff).
    """
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        return bool(request.user and request.user.is_staff)


class IsAdminForCoordinatorCreate(permissions.BasePermission):
    """
    Only admin users can create coordinator instances.
    Others can only list or retrieve.
    """
    def has_permission(self, request, view):
        if getattr(view, "action", None) == "create":
            return bool(request.user and request.user.is_staff)
        return True


# ============================================================
# 🔹 RBAC ROLE PERMISSIONS
# ============================================================
class IsAdmin(BasePermission):
    def has_permission(self, request, view):
        return user_has_role(request, "admin")


class IsCoordinator(BasePermission):
    def has_permission(self, request, view):
        return user_has_role(request, "coordinator")


class IsHOD(BasePermission):
    def has_permission(self, request, view):
        return user_has_role(request, "hod")


class IsDirector(BasePermission):
    def has_permission(self, request, view):
        return user_has_role(request, "director")


class IsFaculty(BasePermission):
    def has_permission(self, request, view):
        return user_has_role(request, "faculty")


class IsCR(BasePermission):
    def has_permission(self, request, view):
        return user_has_role(request, "cr")


class IsSR(BasePermission):
    def has_permission(self, request, view):
        return user_has_role(request, "sr")
