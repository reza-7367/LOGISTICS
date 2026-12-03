"""Small authenticated HTTP boundary for Mission dispatch services."""
import json

from django.conf import settings
from django.core.exceptions import ValidationError
from django.http import JsonResponse
from django.utils.dateparse import parse_datetime
from django.db.models import Count
from django.utils.timezone import now
from django.views.decorators.http import require_http_methods, require_POST

from logistics.eligibility.ports import EligibilityUnavailable
from logistics.missions.dispatch import accept_mission_offer, issue_mission_offer
from logistics.missions.dispatch_models import MissionOffer
from logistics.operations.services import DISPATCH_MANAGE, has_permission


def _json_body(request):
    try:
        body = json.loads(request.body.decode("utf-8") or "{}")
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise ValidationError("Request body must be valid JSON.")
    if not isinstance(body, dict):
        raise ValidationError("Request body must be a JSON object.")
    return body


def _error(message, status):
    return JsonResponse({"error": message}, status=status)


def _configured_eligibility_provider():
    path = getattr(settings, "LOGISTICS_COURIER_ELIGIBILITY_PROVIDER", "")
    if not path:
        raise EligibilityUnavailable("Courier eligibility source is not configured.")
    from django.utils.module_loading import import_string
    return import_string(path)()


@require_http_methods(["GET", "POST"])
def mission_offer_create(request):
    if request.method == "GET":
        if not getattr(request.user, "is_authenticated", False):
            return _error("Authentication required.", 401)
        offers = (
            MissionOffer.objects
            .filter(
                courier_principal_ref=str(request.user.pk),
                status=MissionOffer.Status.ISSUED,
                expires_at__gt=now(),
            )
            .select_related("mission", "manifest_revision")
            .annotate(shipment_count=Count("manifest_revision__items"))
            .order_by("expires_at", "created_at", "pk")
        )
        return JsonResponse({
            "offers": [
                {
                    "reference": str(offer.reference),
                    "mission_reference": str(offer.mission.reference),
                    "manifest_revision_reference": str(offer.manifest_revision.reference),
                    "status": offer.status,
                    "expires_at": offer.expires_at.isoformat(),
                    "created_at": offer.created_at.isoformat(),
                    "shipment_count": offer.shipment_count,
                }
                for offer in offers
            ]
        })

    if not getattr(request.user, "is_authenticated", False):
        return _error("Authentication required.", 401)
    if not has_permission(actor=request.user, permission=DISPATCH_MANAGE):
        return _error("Dispatch permission required.", 403)

    try:
        body = _json_body(request)
        mission_reference = body.get("mission_reference")
        courier_principal_ref = str(body.get("courier_principal_ref") or "").strip()
        idempotency_key = str(body.get("idempotency_key") or "").strip()
        expires_at = parse_datetime(str(body.get("expires_at") or ""))
        if not mission_reference or not courier_principal_ref or not idempotency_key or expires_at is None:
            raise ValidationError("mission_reference, courier_principal_ref, idempotency_key and expires_at are required.")
        offer, created = issue_mission_offer(
            mission_reference=mission_reference,
            courier_principal_ref=courier_principal_ref,
            idempotency_key=idempotency_key,
            expires_at=expires_at,
            eligibility_provider=_configured_eligibility_provider(),
        )
    except EligibilityUnavailable as exc:
        return _error(str(exc), 503)
    except (ValidationError, ValueError, TypeError) as exc:
        return _error(str(exc), 400)

    return JsonResponse(
        {
            "reference": str(offer.reference),
            "mission_reference": str(offer.mission.reference),
            "manifest_revision_reference": str(offer.manifest_revision.reference),
            "courier_principal_ref": offer.courier_principal_ref,
            "status": offer.status,
            "expires_at": offer.expires_at.isoformat(),
            "created": created,
        },
        status=201 if created else 200,
    )


@require_POST
def mission_offer_accept(request, offer_reference):
    if not getattr(request.user, "is_authenticated", False):
        return _error("Authentication required.", 401)

    courier_principal_ref = str(request.user.pk)
    try:
        body = _json_body(request)
        idempotency_key = str(body.get("idempotency_key") or "").strip()
        if not idempotency_key:
            raise ValidationError("idempotency_key is required.")
        assignment, created = accept_mission_offer(
            offer_reference=offer_reference,
            authenticated_courier_principal_ref=courier_principal_ref,
            idempotency_key=idempotency_key,
        )
    except (ValidationError, ValueError, TypeError) as exc:
        return _error(str(exc), 400)

    return JsonResponse(
        {
            "reference": str(assignment.reference),
            "mission_reference": str(assignment.mission.reference),
            "manifest_revision_reference": str(assignment.manifest_revision.reference),
            "courier_principal_ref": assignment.courier_principal_ref,
            "status": assignment.status,
            "created": created,
        },
        status=201 if created else 200,
    )
