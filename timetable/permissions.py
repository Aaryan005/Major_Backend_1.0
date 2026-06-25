# ============================================================
# 🔐 DYNAMIC ROLE-BASED PERMISSION (RBAC)
# ============================================================
from rest_framework.permissions import BasePermission


class HasRole(BasePermission):

    def has_permission(self, request, view):

        if not request.user or not request.user.is_authenticated:
            return False

        required_role = getattr(view, "required_role", None)

        if required_role:
            return getattr(request.user, "role", None) == required_role

        return True