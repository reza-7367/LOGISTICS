"""Small, fail-closed permission map for Logistics operations."""
from logistics.operations.models import LogisticsOperationsMembership


DISPATCH_MANAGE = "dispatch.manage"
ASSIGNMENT_CLOSE = "assignment.close"
AUDIT_READ = "audit.read"

ROLE_PERMISSIONS = {
    LogisticsOperationsMembership.Role.LOGISTICS_ADMIN: frozenset({
        DISPATCH_MANAGE, ASSIGNMENT_CLOSE, AUDIT_READ,
    }),
    LogisticsOperationsMembership.Role.DISPATCH_OPERATOR: frozenset({
        DISPATCH_MANAGE,
    }),
    LogisticsOperationsMembership.Role.DISPATCH_SUPERVISOR: frozenset({
        DISPATCH_MANAGE, ASSIGNMENT_CLOSE, AUDIT_READ,
    }),
    LogisticsOperationsMembership.Role.LOGISTICS_AUDITOR: frozenset({
        AUDIT_READ,
    }),
}


def has_permission(*, actor, permission):
    """Return True only for an authenticated, active user with active membership."""
    if (
        actor is None
        or not getattr(actor, "is_authenticated", False)
        or not getattr(actor, "is_active", False)
        or getattr(actor, "pk", None) is None
    ):
        return False
    try:
        membership = LogisticsOperationsMembership.objects.get(user_id=actor.pk)
    except LogisticsOperationsMembership.DoesNotExist:
        return False
    if not membership.is_active:
        return False
    return permission in ROLE_PERMISSIONS.get(membership.role, frozenset())


def can_close_assignment(*, actor, assignment):
    """Authorize only Logistics Admin or Dispatch Supervisor for final closure."""
    if assignment is None:
        return False
    return has_permission(actor=actor, permission=ASSIGNMENT_CLOSE)


from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction


def _require_platform_superuser(*, actor):
    """Membership administration is a platform-bootstrap privilege, not a Dispatch role."""
    if (
        actor is None
        or not getattr(actor, "is_authenticated", False)
        or not getattr(actor, "is_active", False)
        or not getattr(actor, "is_superuser", False)
    ):
        raise PermissionDenied("Only an active platform superuser may manage Logistics memberships.")


@transaction.atomic
def grant_or_update_membership(*, user, role, is_active, actor):
    """Create/update one Logistics membership; never delete membership history."""
    _require_platform_superuser(actor=actor)

    valid_roles = {choice for choice, _label in LogisticsOperationsMembership.Role.choices}
    if role not in valid_roles:
        raise ValidationError({"role": "Unknown Logistics Operations role."})
    if is_active and not getattr(user, "is_active", False):
        raise ValidationError("An inactive Accounts user cannot receive an active Logistics membership.")

    # Serialize all active-admin demotions/deactivations to prevent concurrent lockout.
    active_admins = list(
        LogisticsOperationsMembership.objects.select_for_update()
        .filter(
            role=LogisticsOperationsMembership.Role.LOGISTICS_ADMIN,
            is_active=True,
        )
        .order_by("pk")
    )
    membership = (
        LogisticsOperationsMembership.objects.select_for_update()
        .filter(user_id=user.pk)
        .first()
    )

    removing_active_admin = (
        membership is not None
        and membership.is_active
        and membership.role == LogisticsOperationsMembership.Role.LOGISTICS_ADMIN
        and (not is_active or role != LogisticsOperationsMembership.Role.LOGISTICS_ADMIN)
    )
    if removing_active_admin and len(active_admins) <= 1:
        raise ValidationError("The last active Logistics Admin membership cannot be deactivated or demoted.")

    if membership is None:
        return LogisticsOperationsMembership.objects.create(
            user=user,
            role=role,
            is_active=is_active,
        )

    membership.role = role
    membership.is_active = is_active
    membership.save(update_fields=["role", "is_active", "updated_at"])
    return membership
