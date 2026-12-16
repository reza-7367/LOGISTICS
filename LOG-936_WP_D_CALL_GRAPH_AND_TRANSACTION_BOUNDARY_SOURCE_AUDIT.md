# LOG-936 — WP-D Call Graph and Transaction Boundary Source Audit

- Repository: reza-7367/LOGISTICS
- Audited branch: main
- Base commit: 3dfba36bb81dbb251bb8ad7e6c662ef575a74529 (LOG-933 merged)
- Review branch: chatgpt/log-934-wp-c-transaction-boundary-review
- Date: 2026-12-16
- Nature: read-only source audit and documentation reconciliation. No code, model, migration, SQL, settings, test, CI, workflow, command, deployment or runtime action was performed.
- Evidence class: source inspection only. No SQL, PostgreSQL catalog, concurrency runtime or production evidence is claimed.

## 1. Executive finding

WP-D Mission Planning orchestration is not implemented and has no operational entry point in the inspected repository state. The domain-level Mission creation helper exists, but the current Logistics URLconf exposes only Offer listing/creation and Offer acceptance. The Orders Outbox/Inbox path creates/resolves Shipments and handles revocation; it does not create Missions. The approved D-14..D-17 transaction model therefore remains a target design, not an executable path that can yet be qualified.

## 2. Current call graph

### 2.1 Existing Mission helper

logistics/missions/services.py::create_mission_with_manifest(*, idempotency_key, shipment_references) exists.

Source-confirmed behavior:
- The function is decorated with @transaction.atomic.
- It validates a non-empty idempotency key and unique non-empty Shipment references.
- It performs a preliminary global Mission.objects.filter(idempotency_key=key).first() lookup before locking Shipments.
- It locks Shipments using Shipment.objects.select_for_update().filter(reference__in=refs) with no explicit order_by("pk").
- It builds the ordered manifest snapshot and digest, then performs exact replay comparison if the preliminary key lookup found a Mission.
- For new creation it checks the durable Orders revocation Inbox and active-Mission membership.
- It has an additional nested with transaction.atomic() around Mission, ManifestRevision and ManifestItem creation/sealing, and catches IntegrityError around that inner block for the existing idempotency-winner path.
- It does not lock or revalidate the Accounts User or Operations Membership, set transaction isolation, call the Stores readiness Read Port, or write WP-C Planning Record/Evidence.

The function's blob SHA on the audited main is fe570b0401fee34f484e09607a5f5d9273a13e23, matching the source SHA recorded in LOG-928 §11. The earlier LOG-928 source audit found no production caller; the current URL and view inspection below confirms there is still no HTTP Mission-creation caller in the exposed Logistics routes.

### 2.2 Existing HTTP surface

- logistics/urls.py exposes only:
  - dispatch/offers/ → mission_offer_create
  - dispatch/offers/<uuid:offer_reference>/accept/ → mission_offer_accept
- logistics/dispatch_views.py imports and calls issue_mission_offer and accept_mission_offer; it does not import or call create_mission_with_manifest.
- FreshMarket/urls.py mounts logistics.urls at /logistics/.
- Therefore no POST /logistics/dispatch/missions/ or other Mission-planning endpoint exists in the current URLconf.

### 2.3 Existing authorization is not the approved A0 lock protocol

- logistics/operations/services.py::has_permission validates authenticated/active User and active Membership, but reads Membership using ordinary .get(user_id=actor.pk); it does not use select_for_update() and does not own a transaction.
- The existing Offer-creation view calls has_permission before calling the separately atomic Offer service. That is not evidence of an A0-U/A0-M locked revalidation protocol for WP-D.
- LogisticsOperationsMembership.user is a OneToOne relation to the Accounts User.
- No inspected Mission-planning code locks the Accounts User row (A0-U) or the Operations Membership row (A0-M).

### 2.4 Request transaction configuration

- FreshMarket/settings.py does not set DATABASES["default"]["ATOMIC_REQUESTS"].
- The configured MIDDLEWARE list contains no transaction middleware.
- The inspected settings/database options contain no WP-D-specific SET TRANSACTION ISOLATION LEVEL READ COMMITTED mechanism.
- This establishes only the repository's current tracked Django configuration. It does not prove that every external deployment wrapper or test harness cannot introduce an outer transaction. WP-D must still enforce and fail closed on its own outermost-transaction precondition.

### 2.5 Orders integration is not a Mission caller

The existing common/management/commands/dispatch_orders_outbox.py is a bounded one-shot Outbox dispatcher. The Logistics dispatch/consumer path persists and processes Orders events, resolves authorized Shipments, and reconciles revocation. It does not invoke create_mission_with_manifest or create a Mission. Do not add Mission planning to that worker: LOG-928 explicitly keeps operator Mission planning separate from the Orders Outbox/Inbox path.

## 3. WP-C persistence and migration status

- The current main tree contains Logistics migrations through 0015_courier_custody_database_guards.py.
- No logistics/migrations/0016_*.py exists on the audited main.
- No MissionPlanningRecord or MissionPlanningEvidence model/table implementation exists in the inspected Logistics source tree.
- Consequently there is no generated migration-0016 SQL or deployed catalog evidence to inspect yet. FK deferral, unique-index waits and commit-time behavior remain unverified qualification gates; they cannot be inferred from migration 0015 or from the general historical catalog observation.

## 4. Reconciliation required by D-14..D-17

The approved target remains:

A0-U → A0-M → replay-key lookup → B → savepoint { admission + C1 creation } → rejection/success finalization → outer commit

Replay has two distinct moments and the documents must not conflate them:

1. After A0-U/A0-M, perform the preliminary idempotency-key lookup. It must not bypass current authority validation.
2. Resolve and lock the complete Shipment set B in ascending PK order.
3. Build the exact ordered manifest snapshot and verify the digest against the existing Mission if the key lookup found one. Exact replay returns without applying new-creation admission gates.
4. For a new key, keep admission and C1 creation inside the D-15 savepoint. Preserve A0-U/A0-M/B locks across savepoint rollback and rejected-record/Evidence insertion.

This two-stage description matches the existing helper's source behavior (preliminary key lookup before Shipment locks; exact snapshot comparison after Shipment locks) while making the target orchestration order explicit.

### Required WP-D design/implementation reconciliation

1. WP-D must own the outermost transaction and set D-12 READ COMMITTED before the first query; fail closed if already inside a transaction or if a query has already run.
2. Lock and revalidate the Accounts User (A0-U), then the Operations Membership (A0-M), before replay lookup or Shipment locks. Do not treat the current unlocked has_permission query as satisfying A0-M.
3. Lock the complete Shipment set B in ascending PK order and verify exact set equality. Keep request order separately for manifest positions.
4. Reconcile the helper's @transaction.atomic and its inner transaction.atomic() with the single D-15 admission/C1 savepoint. The final implementation must make the intended rollback boundary obvious; it must not accidentally release A0/B locks or catch an unclassified IntegrityError as ambiguous data.
5. The helper's unordered select_for_update must be corrected or constrained so the target cannot be reached through a direct unordered writer. A prelocked B set does not make the helper's standalone lock query deterministic for other callers.
6. Implement the explicit ambiguous-data result path separately from ValidationError, IntegrityError, readiness infrastructure errors and unexpected exceptions. Rejection record/Evidence persistence must occur after inner rollback and before outer commit; HTTP 409 is returned only after commit.
7. Only after WP-C model/migration implementation exists can the generated migration 0016 SQL and catalog be inspected for every FK, unique constraint/index, immediate/deferred check and commit-time wait edge.

## 5. Confirmed gaps and non-claims

- WP-D orchestration service/caller: not implemented.
- Mission-planning HTTP route: not implemented.
- A0-U/A0-M locking and in-transaction authority revalidation: not implemented.
- D-12 transaction isolation setup/fail-closed behavior: not implemented.
- Ordered B locking in the existing Mission helper: not implemented.
- WP-C Planning Record/Evidence models and migration 0016: not implemented.
- No claim is made that the transaction graph is deadlock-free, that migration FK constraints are deferred, or that the proposed rejection path works at runtime.
- Physical Design Freeze: NO.
- WP-C implementation authorization: NO.
- WP-D implementation/runtime-test authorization: not granted by this source audit.
- Global Implementation Authorization: NO-GO.
- Logistics implementation progress remains 40%. This audit/documentation does not increase implementation progress.

## 6. Source files inspected

| File | Main blob SHA |
|---|---|
| logistics/missions/services.py | fe570b0401fee34f484e09607a5f5d9273a13e23 |
| logistics/dispatch_views.py | 181026c8f39253de49278e11265b1fa1381f577d |
| logistics/urls.py | bdefefc6831ed22ba44fbc0a46472422633d0e83 |
| FreshMarket/urls.py | da783ef5e9914a525d94666651d6397ad75621c5 |
| FreshMarket/settings.py | 58f73a893cb087c862207e18add4f1b7cd321a41 |
| logistics/operations/services.py | 516fc2de9e62788f00041b22ffc48d5dd6f749f2 |
| logistics/operations/models.py | b815145ed46fd9f1aa85f14f2963621e07977e0f |
| logistics/migrations/0015_courier_custody_database_guards.py | ef927ceb8e80882f3d3dbd1391cf0ce8e27e92dd |
| logistics/integrations/dispatch.py | b0ca7f8eaf50a73e2759d6004519e42580d8390b |
| logistics/integrations/consumer.py | da31a424f691307f9e0a37093e36fd9e7d2d37ee |
| common/management/commands/dispatch_orders_outbox.py | 4a63166f1d4ab6b8b0c6bbdc2c63c0ec2ad028cc |
| LOG-928_MISSION_ORCHESTRATION_AND_OPERATIONAL_ENTRYPOINT_DESIGN.md | b4584b6f253b04bbb69498f |

No tests, CI, workflows, Django commands, SQL or deployment actions were run.
