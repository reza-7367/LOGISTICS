"""Superuser-only administration for Logistics operational memberships."""
from django.contrib import admin
from django.core.exceptions import PermissionDenied

from logistics.operations.models import LogisticsOperationsMembership
from logistics.operations.services import grant_or_update_membership


@admin.register(LogisticsOperationsMembership)
class LogisticsOperationsMembershipAdmin(admin.ModelAdmin):
    list_display = ("user", "role", "is_active", "granted_at", "updated_at")
    list_filter = ("role", "is_active")
    search_fields = ("user__mobile", "user__first_name", "user__last_name")
    autocomplete_fields = ("user",)
    ordering = ("-granted_at",)
    readonly_fields = ("granted_at", "updated_at")

    def has_module_permission(self, request):
        return bool(request.user.is_active and request.user.is_superuser)

    def has_view_permission(self, request, obj=None):
        return bool(request.user.is_active and request.user.is_superuser)

    def has_add_permission(self, request):
        return bool(request.user.is_active and request.user.is_superuser)

    def has_change_permission(self, request, obj=None):
        return bool(request.user.is_active and request.user.is_superuser)

    def has_delete_permission(self, request, obj=None):
        # Revoke access by deactivation; retain the membership record for audit.
        return False

    def get_readonly_fields(self, request, obj=None):
        fields = list(super().get_readonly_fields(request, obj))
        if obj is not None:
            fields.append("user")
        return fields

    def save_model(self, request, obj, form, change):
        if not request.user.is_active or not request.user.is_superuser:
            raise PermissionDenied("Only an active platform superuser may manage Logistics memberships.")
        saved = grant_or_update_membership(
            user=obj.user,
            role=obj.role,
            is_active=obj.is_active,
            actor=request.user,
        )
        obj.pk = saved.pk
        obj.granted_at = saved.granted_at
        obj.updated_at = saved.updated_at


from logistics.operations.models import LogisticsOperationsRecoveryAudit


@admin.register(LogisticsOperationsRecoveryAudit)
class LogisticsOperationsRecoveryAuditAdmin(admin.ModelAdmin):
    list_display = ("created_at", "action_code", "outcome", "actor", "actor_role",
                    "assignment_reference", "shipment_reference")
    list_filter = ("action_code", "outcome", "actor_role")
    search_fields = ("reason", "inbox_event__event_id")
    readonly_fields = ("inbox_event", "actor", "actor_role", "action_code", "outcome",
                       "assignment_reference", "mission_reference", "shipment_reference",
                       "evidence_manifest", "reason", "created_at")
    ordering = ("-created_at",)

    def has_add_permission(self, request):
        return False
    def has_change_permission(self, request, obj=None):
        return False
    def has_delete_permission(self, request, obj=None):
        return False


from logistics.pickup.models import CourierPickupReconciliationAttestation


@admin.register(CourierPickupReconciliationAttestation)
class CourierPickupReconciliationAttestationAdmin(admin.ModelAdmin):
    list_display = ("attested_at", "pickup_attempt", "courier_principal_ref", "outcome", "attested_by")
    list_filter = ("outcome", "attested_at")
    search_fields = ("courier_principal_ref", "reason", "pickup_attempt__reference")
    readonly_fields = (
        "pickup_attempt", "courier_principal_ref", "outcome", "attested_by",
        "idempotency_key", "reason", "attested_at",
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
