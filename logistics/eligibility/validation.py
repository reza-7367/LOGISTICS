"""Validation of source-backed, mission-scoped Courier eligibility evidence."""
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from .ports import EligibilityRejected

SCHEMA = "pinmarket.logistics.courier-eligibility/v1"
GLOBAL_PREDICATES = ("identity_verification","pinmarket_admission","operational_activation","vehicle_qualification","blocking_restrictions")
SHIPMENT_PREDICATES = ("dispatch_eligibility","mission_compatibility","store_courier_nomination")

def _valid_source_fact(fact, allowed_statuses=("PASS",)):
    return (isinstance(fact,dict) and fact.get("status") in allowed_statuses
        and isinstance(fact.get("source_ref"),str) and bool(fact["source_ref"].strip())
        and isinstance(fact.get("source_revision"),str) and bool(fact["source_revision"].strip()))

def validate_eligibility_snapshot(snapshot, *, request, now=None):
    now=now or timezone.now()
    if not isinstance(snapshot,dict) or snapshot.get("schema")!=SCHEMA: raise EligibilityRejected("Unknown Courier eligibility snapshot schema.")
    if snapshot.get("decision")!="ELIGIBLE": raise EligibilityRejected("Courier is not eligible for this Mission.")
    if snapshot.get("courier_principal_ref")!=request.courier_principal_ref: raise EligibilityRejected("Eligibility evidence belongs to another Courier.")
    if snapshot.get("mission_reference")!=request.mission_reference: raise EligibilityRejected("Eligibility evidence belongs to another Mission.")
    if snapshot.get("manifest_reference")!=request.manifest_reference: raise EligibilityRejected("Eligibility evidence belongs to another manifest revision.")
    issuer=snapshot.get("issuer_ref")
    if not isinstance(issuer,str) or not issuer.strip(): raise EligibilityRejected("Eligibility issuer is missing.")
    evaluated=parse_datetime(snapshot.get("evaluated_at",""))
    valid_until=parse_datetime(snapshot.get("valid_until",""))
    if not evaluated or not valid_until or timezone.is_naive(evaluated) or timezone.is_naive(valid_until):
        raise EligibilityRejected("Eligibility timestamps must be timezone-aware.")
    if evaluated>now or valid_until<=now or valid_until<=evaluated: raise EligibilityRejected("Eligibility evidence is stale or has an invalid effective window.")
    predicates=snapshot.get("predicates")
    if not isinstance(predicates,dict): raise EligibilityRejected("Global eligibility predicates are missing.")
    for name in GLOBAL_PREDICATES:
        if not _valid_source_fact(predicates.get(name)): raise EligibilityRejected(f"Required Courier predicate is not source-backed: {name}.")
    decisions=snapshot.get("shipments")
    if not isinstance(decisions,list): raise EligibilityRejected("Shipment-specific eligibility evidence is missing.")
    by_ref={item.get("shipment_reference"):item for item in decisions if isinstance(item,dict)}
    if len(by_ref)!=len(decisions) or set(by_ref)!=set(request.shipment_references): raise EligibilityRejected("Eligibility evidence must cover the exact Mission manifest.")
    for ref in request.shipment_references:
        item=by_ref[ref]
        if item.get("decision")!="ELIGIBLE": raise EligibilityRejected("A Shipment is not eligible for this Courier/Mission.")
        facts=item.get("predicates")
        if not isinstance(facts,dict): raise EligibilityRejected("Shipment predicates are missing.")
        for name in SHIPMENT_PREDICATES:
            statuses=("PASS","NOT_REQUIRED") if name=="store_courier_nomination" else ("PASS",)
            if not _valid_source_fact(facts.get(name),statuses): raise EligibilityRejected(f"Required Shipment predicate is not source-backed: {name}.")
    return valid_until
