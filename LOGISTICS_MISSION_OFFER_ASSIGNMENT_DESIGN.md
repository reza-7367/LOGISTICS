# LOG-720 — Courier Eligibility Port, Mission Offer and Atomic Assignment

**Repository:** `reza-bagheri66/LOGISTICS` / `main`  
**Status:** implementation committed; focused PostgreSQL CI verified (GitHub Actions run `46702511903`, commit `aa3a97383397e0ca121436c66d0b7b566b1b4818`)

## Authority boundary
Logistics consumes Courier eligibility; it does not verify identity, grant PinMarket admission, activate Couriers, qualify vehicles or approve Store-nominated Couriers. The injected eligibility port requires source-backed facts for identity verification, PinMarket admission, operational activation, vehicle qualification, blocking restrictions, each Shipment's dispatch eligibility, Mission compatibility and Store nomination (or an evidence-backed NOT_REQUIRED result).

The default provider is unconfigured and fails closed. No Courier can receive an offer through the default runtime until an accountable source adapter is implemented and configured. Synthetic test providers are not real eligibility evidence.

## Offer
An offer pins one Courier principal, exact Mission and sealed manifest revision, complete eligibility snapshot/hash, idempotency key and caller-supplied expiry. Expiry is not calculated from an invented TTL; it cannot exceed the source evidence validity window. Same-key identical replay returns the same offer; conflicting replay is rejected.

## Acceptance and Assignment
Acceptance requires the authenticated Courier principal to equal the offer target. In one transaction the service locks Mission then Offer, verifies the offer is open/unexpired and still points to the current sealed manifest, creates one Assignment for the entire manifest, marks the winning offer accepted, withdraws every other still-ISSUED offer for that Mission, and marks Mission assigned. All changes commit atomically. The Mission row lock serializes this against competing acceptances and offer issuance. Mission row serialization plus OneToOne constraints prevent two Couriers from winning. Same-key same-content replay returns the original Assignment; conflicting key reuse is rejected.

Assignment acceptance is not Courier arrival, Store handover, Courier receipt or Custody transfer. No Shipment custody state changes.

## Competing offer closure

After one offer wins, all other offers for that Mission still in ISSUED state transition to WITHDRAWN in the same transaction. No competing offer remains persisted as open after the Mission becomes ASSIGNED. Already terminal offer states are not rewritten. This does not send notifications or define fan-out/delivery semantics.

## Deliberate exclusions
No Accounts/Identity adapter, Courier admission or vehicle source, Store nomination source adapter, notification delivery, offer fan-out policy, automatic expiry worker, SLA/TTL default, ranking, route/capacity policy, reassignment, Stops, Pickup, Custody, API or production configuration. These remain separate owner/source-backed slices.

## Verification
Focused GitHub Actions verification: run `46702511903` completed successfully. Django configuration check and migration consistency check passed; all 29 Logistics tests passed in 0.569s, including PostgreSQL concurrent acceptance proving exactly one winner. This is focused CI evidence for the current implementation, not production approval or evidence of a configured real eligibility provider.

The next Courier profile/availability slice remains conditional on a source-backed identity/admission/activation/vehicle eligibility adapter. Until that adapter is supplied by the accountable owner, the default provider remains fail-closed and no real Courier is dispatchable.


## LOG-721 Verification Addendum

GitHub Actions run `46703661444` on commit `bf2bd0d851bfc249e72fb6a25abaff1a07f2e2cd` completed successfully. Django configuration check and migration consistency check passed; all 29 Logistics tests passed in 0.740s. The focused regression verifies competing offer withdrawal; the PostgreSQL concurrent acceptance test still proves exactly one winner. No Full Suite was run.
