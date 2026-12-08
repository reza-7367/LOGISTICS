# LOG-885 — A4 Cart Session Persistence Failure and Correction

**Date:** 2026-12-08  
**Repository:** `reza-7367/LOGISTICS`  
**Run:** [48117888919](https://github.com/reza-7367/LOGISTICS/actions/runs/48117888919)  
**Run commit:** `39a43c464f48bdb2bb8137d16bd66bb3e574c32c`  
**Correction branch:** `cloud/log-885-a4-cart-session-persistence`

## 1. Second-run evidence

The run passed the main-branch/baseline guard, Python setup, dependencies, harness compilation, disposable PostgreSQL preflight and the exact pinned 47-migration provisioner. Both A4 worker cases completed without the prior missing-django_session exception. However, both POST requests returned HTTP 302 with Location `/`. Each SQL trace contains only the authenticated accounts_user SELECT; there is no product/cart/order query, COMMIT wait, or independent User NOWAIT probe.

The real Checkout view begins by constructing Cart(request) and redirects to stores:store_list when the cart is empty. The observed redirect to `/` is consistent with the request receiving no cart contents. The harness had set the cart on a session object and called session.save(), but LOG-884's signed-cookie backend does not persist this post-login mutation to the test client's cookie in the manner the harness assumed. Authentication itself progressed far enough for Django to load the buyer User, so this is a cart-session persistence issue, not the former django_session table issue.

Both cases are classified INCONCLUSIVE_CHECKOUT_REQUEST_NOT_SUCCESSFUL, wait_observed=false, user_probe=null. Run 48117888919 does not prove or disprove a User-before-Store edge and is not a deadlock test.

## 2. Narrow harness correction

The A4 worker now uses django.contrib.sessions.backends.cache for the disposable test-client session. The project settings module does not override CACHES, so Django's default LocMemCache is used; it is process-local, ephemeral, and shared by the test client within its worker process. This supports force_login's session cookie and subsequent session mutation/save without requiring a django_session table.

Immediately after setting the cart and saving the session, the harness reloads client.session and asserts that its cart equals the exact expected one-product fixture. If not, it raises a clear setup RuntimeError before the Checkout POST. This ensures future runs cannot mistake an empty-cart redirect for a valid observation.

## 3. Invariants

- The pinned 47-migration manifest and SHA-256 remain unchanged.
- No auxiliary database table is created.
- No application model, view, ORM, migration, production setting, or schema is changed.
- The two A4 cases and intended lock-observation protocol are unchanged.
- Null-safe report handling from LOG-884 remains intact.

## 4. Disposition and next gate

Run 48117888919 is FAILED / INCONCLUSIVE. It only demonstrates the session-table exception is gone and reveals the test cart did not persist into the request. O1/C2 remain OPEN / EVIDENCE-FIRST. Physical Design Freeze = NO; global Implementation Authorization = NO-GO outside separately approved narrow slices.

The LOG-885 correction is prepared on cloud/log-885-a4-cart-session-persistence. After review and merge, one manual A4 rerun is required. The round-trip assertion must pass before any Checkout lock observation can be accepted.