# LOG-886 — A4 schema-closure correction after run 48122390961

**Date:** 2026-12-08  
**Repository:** `reza-7367/LOGISTICS`  
**Observed run:** [48122390961](https://github.com/reza-7367/LOGISTICS/actions/runs/48122390961)  
**Observed commit:** `8f71b81f0aa24cc02c71346b3cffc61bc7caffa8`  
**Artifact:** `wp02-a4-checkout-deferred-fk-order-observation` (ID `16195083161`)  
**Artifact digest:** `sha256:573fa047d0899466aa034f74c6f8d99acd651f655f917255c875edc78c81885b`

## 1. Run result

The workflow infrastructure, disposable PostgreSQL 18.6/PostGIS 3.6.4 service, environment checks, Python compilation, fresh-database guard and migration application all completed. The 47-migration base manifest remained exact, with SHA-256:

`37926ce7c4941280459aad97ee9f971458ed5cf45e64932416e3a1b05bb3e943`.

Both Checkout variants reached the real `orders.views.order_create` view, but failed while evaluating:

`UserAddress.objects.filter(user=request.user).order_by(...)`

PostgreSQL reported:

`ProgrammingError: column accounts_useraddress.location does not exist`.

Both cases therefore ended as `INCONCLUSIVE_CHECKOUT_REQUEST_NOT_SUCCESSFUL`; `wait_observed=false`, `user_probe=null`. No Store-blocked COMMIT, independent User NOWAIT observation, lock-order conclusion or deadlock evidence was produced.

## 2. Root cause

This is a mismatch between the A4 disposable schema closure and the current Accounts model—not a Checkout lock-order result and not evidence that the Accounts model itself is incorrect.

The existing shared LOG-865 manifest intentionally pins 47 migrations and targets Stores, Orders and Cart heads. Its Accounts closure stops at `accounts.0001_initial`. The current `accounts.models.UserAddress` declares:

`location = generated_geography_point('longitude', 'latitude')`

That field is introduced by `accounts.0004_useraddress_location_generated`; Accounts migrations `0002` through `0005` are not dependencies of the existing Stores/Orders/Cart targets, so they were absent from the 47-migration A4 database. The actual Checkout view selects all UserAddress model fields and consequently references the missing generated column before reaching the intended order-creation transaction.

The source evidence is explicit:
- `accounts/models.py` declares the generated `location` field.
- `accounts/migrations/0004_useraddress_location_generated.py` adds the stored geography column.
- `accounts/migrations/0005_useraddress_coordinates_check_not_valid.py` adds the current coordinate constraint.
- The run's PostgreSQL service log and both worker tracebacks report the missing column.

## 3. Bounded correction prepared

A4 now has a dedicated, immutable 51-migration manifest:
`.github/scripts/wp02_a4_checkout_schema_manifest.json`.

It preserves the exact original 47-migration manifest as its prefix and adds only:
1. `accounts.0002_alter_useraddress_postal_code`
2. `accounts.0003_useraddress_latitude_longitude`
3. `accounts.0004_useraddress_location_generated`
4. `accounts.0005_useraddress_coordinates_check_not_valid`

A4 manifest SHA-256:
`4705875d43aa394abf4924568a0b4d956b44ea700213121b51a9618227396b1c`.

New `.github/scripts/wp02_a4_migrate.py` validates both manifest hashes, exact 47-entry prefix, exact four-migration Accounts extension, app-head targets, migration DAG order, fresh disposable database, exact MigrationExecutor plan and final applied history. The A4 workflow now uses this dedicated migrator. The original shared 47-migration E0/E1 manifest and migrator remain unchanged.

The harness run context records both base and A4 manifest hashes and the 51-migration count.

## 4. Scope and safety

- No Accounts model, migration, Checkout view, ORM query, production setting or production database was changed.
- No migration was added to the application. The four existing Accounts migrations are applied only to the workflow's fresh job-local disposable PostgreSQL database.
- No application schema or business logic was altered.
- This is a harness/schema-closure correction only.
- No workflow was dispatched by this correction. A new manual A4 run is required after merge.

## 5. Evidence disposition and next gate

LOG-886 run `48122390961` is **INCONCLUSIVE** for A4 lock ordering. It must not be used to claim either presence or absence of a reverse User edge.

After the correction is merged and a fresh manual run completes, accept A4 only if both Checkout variants:
- reach a verified COMMIT wait blocked exactly by the Store holder;
- match the Checkout backend PID and expected client-backend set;
- complete the independent User `FOR UPDATE NOWAIT` probe; and
- commit successfully after Store release, with the expected Order/VendorOrder/saved-address counts.

A successful A4 observation remains scoped to its exact fixture, source commit, schema and PostgreSQL execution plan. It is not a deadlock reproduction and does not by itself close the broader O1 review.

**Governance remains unchanged:** O1/C2 OPEN; Physical Design Freeze = **NO**; global Implementation Authorization = **NO-GO** outside separately approved narrow slices; Full Suite and production actions are not authorized by this record.
