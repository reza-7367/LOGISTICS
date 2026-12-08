# LOG-884 — A4 Harness Failure Analysis and Correction

**Date:** 2026-12-08  
**Repository:** reza-7367/LOGISTICS  
**Failed run:** [48061551859](https://github.com/reza-7367/LOGISTICS/actions/runs/48061551859)  
**Failed-run commit:** 707f6bdf6abb34e7785e5fc1da5791f12378159b  
**Correction branch:** cloud/log-884-a4-harness-session-fix

## 1. Runtime result

The first owner-authorized A4 execution failed in both cases before the real orders.views.order_create request could be observed waiting at COMMIT behind the Store holder. The job successfully provisioned the disposable PostgreSQL 18.6/PostGIS 3.6.4 service, applied exactly the pinned 47-migration schema, ran the FK preflight and uploaded partial evidence. In both cases the worker failed during Django test-client client.force_login(buyer) with ProgrammingError: relation "django_session" does not exist. The case summaries consequently reported INCONCLUSIVE_CHECKOUT_REQUEST_NOT_SUCCESSFUL, wait_observed=false, and user_probe=null.

The migration helper intentionally applies only the pinned E1 manifest using MigrationExecutor, without post-migrate handlers. The manifest contains exactly 47 migrations and its pinned SHA-256 remains 37926ce7c4941280459aad97ee9f971458ed5cf45e64932416e3a1b05bb3e943. The missing session table is therefore a mismatch between the harness's test-client authentication mechanism and its deliberately bounded schema, not a missing application migration and not evidence of an application defect.

A second, independent harness defect appeared during report finalization: aggregate reporting called .get("outcome") on a null user_probe. The per-case acceptance path had the same latent assumption. This obscured the already-known inconclusive result with an avoidable report-stage exception.

## 2. Narrow correction

The harness setup now sets settings.SESSION_ENGINE = "django.contrib.sessions.backends.signed_cookies" after django.setup() and before constructing the Django test Client. The temporary test-client login and cart session are thus carried by Django's signed-cookie session backend; no django_session database table is required. This is scoped to the disposable A4 observation process and does not change project settings, runtime configuration, or application behavior.

Both nullable probe reads now use (result.get("user_probe") or {}).get("outcome") / (item.get("user_probe") or {}).get("outcome"). Missing evidence remains missing and cannot be mistaken for a passing probe; it simply produces the intended inconclusive/failed acceptance report.

## 3. Invariants preserved

- Exactly 47 pinned migrations; no migration is added and the manifest/hash is unchanged.
- The three FK catalog checks remain preflight evidence only; no claim is made about deferred trigger execution order.
- No application model, view, ORM query, migration, schema, or production setting is modified.
- The two A4 variants remain unchanged: Checkout with and without optional saved-address insertion.
- The intended observation remains: hold Store S, observe real Checkout waiting at COMMIT, and independently probe buyer User N with FOR UPDATE NOWAIT.
- Either NOWAIT outcome is a valid observation if all protocol checks pass; this is not a reciprocal deadlock reproduction.

## 4. Validation and remaining execution

The corrected source and documentation are committed on the correction branch for review. The workflow itself already includes python -m py_compile before database setup, so the next manual run will compile the corrected harness before provisioning. No workflow was dispatched by this correction step. The connected GitHub integration exposes no workflow_dispatch action; after merge, the owner must manually run the existing workflow against main once. The new run and artifact must be independently inspected before accepting A4.

## 5. Disposition

Run 48061551859 is FAILED / INCONCLUSIVE for both cases. It did not observe a Checkout COMMIT wait and proves neither the presence nor absence of a reverse User-before-Store edge. No deadlock was reproduced or ruled out. O1/C2 remain OPEN / EVIDENCE-FIRST. Physical Design Freeze remains NO and global Implementation Authorization remains NO-GO outside separately approved narrow slices. No Full Suite, reciprocal deadlock test, production action, or broad application change is part of this correction.
