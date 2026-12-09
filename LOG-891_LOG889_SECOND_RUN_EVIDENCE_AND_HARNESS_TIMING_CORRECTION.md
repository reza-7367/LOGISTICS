# LOG-891 — LOG-889 second execution evidence and harness timing correction

**Date:** 2026-12-09  
**Repository:** `reza-7367/LOGISTICS`  
**Run:** [48230707602](https://github.com/reza-7367/LOGISTICS/actions/runs/48230707602)  
**Run attempt:** 1  
**Commit under test:** `220ca5499600cc31ad835a46d7ce5257d6473031`  
**Job:** `148053521631` — LOG-889 real Checkout/review reciprocal lock schedule  
**Artifact:** `wp02-log889-reciprocal-deadlock-evidence`, ID `16249902591`  
**GitHub artifact digest:** `sha256:dd02234c8e1f731af8c5a17cfbf340cbfe0a6a3d20d999926a6672f64ccce4f3`

## 1. Executive result

**PostgreSQL independently proved a real deadlock for this exact controlled interleaving between the real Checkout view and the real Store edit-request review service.** The server log records the reciprocal transaction wait edges and SQLSTATE `40P01`. This is the first runtime proof of the LOG-888 cross-workflow candidate.

The GitHub Actions run nevertheless concluded **FAILED**, and the harness report remains `INCONCLUSIVE` / `deadlock_proven=false` / `protocol_completed=false` / `cleanup_passed=false`. This is not a contradiction: the observer timed out just before the Review wait reached its predicate. The harness's `finally` safety path then released Checkout; that resumed the real VendorOrder insert and caused the actual deferred Store-FK COMMIT check to enter the reciprocal wait and PostgreSQL to detect the deadlock. Because the main observation path had already aborted, the harness did not record its expected pre-deadlock snapshots or set its normal release marker.

**Evidence classification:** `POSTGRESQL_DEADLOCK_PROVEN / HARNESS_OBSERVATION_PROTOCOL_INCOMPLETE`. Accept the server's deadlock evidence for this exact schedule; do not mark the complete LOG-889 harness protocol accepted yet.

## 2. Artifact integrity and environment

The ZIP was independently downloaded. Its GitHub digest matches the downloaded archive SHA-256. All seven entries in `SHA256SUMS` independently verify:

- `a4-schema-manifest.json`
- `harness.log`
- `migrate.log`
- `postgres-service.log`
- `reciprocal-deadlock-report.json`
- `run-context.json`
- `run-context.txt`

Environment: PostgreSQL 18.6, PostGIS 3.6.4, Django 6.1.3, READ COMMITTED, exact A4 51-migration disposable schema. The review locking SQL SHA-256 is `9040630bea974d975478746dce2b1233de23349ddc020f09a40d75aea587f43b`, matching the pinned A5 hash exactly. The job used its own disposable PostgreSQL service; no shared or production database was involved.

## 3. PostgreSQL deadlock evidence

Backend identities:

- Checkout: PID `171`, application name `log889-checkout`.
- Review: PID `173`, application name `log889-review`.

The User `FOR UPDATE NOWAIT` probe, before Review started, returned SQLSTATE `55P03`, confirming Checkout held a conflicting lock on the buyer/submitter User.

PostgreSQL service log records Review PID 173 executing the real joined `SELECT ... FROM stores_storeeditrequest INNER JOIN stores_store INNER JOIN accounts_user ... FOR UPDATE` and waiting for a ShareLock on Checkout's transaction 863. It was still waiting after approximately 1 second and 10 seconds.

At `2026-12-09 04:45:55.531 UTC`, PostgreSQL reported:

- PID 171 (Checkout) waits for ShareLock on transaction 864, blocked by PID 173.
- PID 173 (Review) waits for ShareLock on transaction 863, blocked by PID 171.
- Checkout's statement is `COMMIT`; the FK trigger context is `SELECT 1 FROM ONLY public.stores_store ... FOR KEY SHARE`.
- Review's statement is the joined StoreEditRequest/Store/User `SELECT ... FOR UPDATE`.
- PostgreSQL logs `ERROR: deadlock detected`; the Checkout Django worker records SQLSTATE `40P01`.

Review subsequently acquired the ShareLock on Checkout's transaction after approximately 46.008 seconds, consistent with Checkout being aborted as the deadlock victim. This is a genuine reciprocal wait graph recorded by PostgreSQL, not an inference from elapsed time or a synthetic lock.

## 4. Why the harness marked the run inconclusive

The harness's observer timeout was 45 seconds. PostgreSQL shows the Review query remained blocked for approximately 46.008 seconds. The observer therefore exited just before the expected Review wait snapshot could be returned and raised:

`RuntimeError: Review did not reach the expected joined-query wait on Checkout's User`.

The exception entered the safety `finally` path, which released the Checkout pause. Checkout then resumed the real VendorOrder INSERT; its deferred Store FK check reached COMMIT while Review still held Store, producing the reciprocal edge and PostgreSQL's `40P01`.

Consequences in the artifact:

- `review_wait_on_checkout_user` is null, although `review_last_activity` records PID 173 active on a Lock/transactionid wait with `blocking_pids=[171]`.
- The Store NOWAIT probe and explicit Checkout COMMIT wait snapshot were not captured.
- `reciprocal_wait_graph` was not captured by the harness, though PostgreSQL's own deadlock DETAIL records both directions.
- Both workers finished and `residual_experiment_backends=[]`.
- `cleanup_passed=false` because the safety `finally` released the event but did not set the normal-path `checkout_vendor_insert_released` marker. This is a cleanup-reporting defect; the disposable service container was subsequently stopped and removed by Actions.
- The workflow's reciprocal schedule step failed, while log collection, evidence finalization, artifact upload and service teardown succeeded.

The failure is therefore a narrow timing/observability defect plus a false-negative cleanup marker, not a failure of PostgreSQL to reproduce the lock cycle.

## 5. Bounded harness-only correction

LOG-891 changes only `.github/scripts/wp02_log889_reciprocal_deadlock.py` and documentation:

1. Increase the PID-scoped observer window from 45 to 75 seconds, exceeding the observed 46-second first wait with margin.
2. Increase Checkout's bounded pause from 75 to 105 seconds and worker join from 60 to 90 seconds.
3. Explicitly set `deadlock_timeout='5s'` on both disposable worker sessions and record the actual value. This provides a bounded observation window for the reciprocal COMMIT wait and cycle snapshot before PostgreSQL resolves the deadlock.
4. Record that the Checkout release signal was sent in the `finally` path; base cleanup acceptance on that signal, completed workers and zero residual experiment backends. This separates resource cleanup from successful completion of the intended observation protocol.

No application view/service, ORM query, model, migration, production setting, schema, shared database or workflow trigger changes. The workflow remains manual-only and main-only; PostgreSQL remains job-local and disposable.

## 6. Evidence boundary and governance

- **Deadlock:** PROVEN by PostgreSQL for the exact tested real Checkout/Review pair, same Store/User fixture, 51-migration schema, PostgreSQL 18.6 and controlled FK-lock interleaving.
- **Harness protocol:** INCOMPLETE in run 48230707602; expected observer snapshots were not captured.
- **Cleanup:** no residual experiment backends; service container teardown succeeded. The report's cleanup flag was false due to the missing finally-path release marker.
- **Natural timing:** not established. The harness deliberately stages the real deferred User FK check earlier than natural COMMIT timing. A4 separately observed the natural Checkout User-before-Store prefix; this LOG-889 run demonstrates the reciprocal deadlock under the documented controlled interleaving, not that every unmodified production request naturally reaches this exact schedule.
- **Architecture:** A4/C2 and A5 remain closed only for their exact evidence scopes. O1 broader writer inventory remains OPEN. C3/C4 and remaining global writer inventory remain separate.
- **Authorization:** Physical Design Freeze = **NO**; Global Implementation Authorization = **NO-GO**. This evidence does not authorize an ORM change, migration, production rollout or global lock-order policy. Any remediation requires a separate proposal and owner decision.
- No Full Suite was run.

## 7. Next gate

LOG-891's harness-only timing correction was merged via PR #21 at `60ad42ed61e69b1bbc91dd5d95c4860183fb6c3c`. The owner may now manually dispatch the same bounded workflow on `main`. Do not dispatch automatically or run Full Suite. The next artifact must show the Review wait snapshot, Review's Store lock probe, Checkout's reciprocal COMMIT wait, captured reciprocal graph/locks, SQLSTATE `40P01`, completed workers and successful cleanup.


## 8. LOG-893 follow-up — reciprocal deadlock independently proven; observer predicate corrected (2026-12-09)

The corrected timing run [48280684066](https://github.com/reza-7367/LOGISTICS/actions/runs/48280684066) reached the real reciprocal deadlock. PostgreSQL logged both transaction wait edges (Checkout PID 183 ↔ Review PID 185) and SQLSTATE `40P01`; the Review SQL hash exactly matched A5. The report's observer path failed earlier because it required `FOR UPDATE` in `pg_stat_activity.query`, whose 1,023-character value was truncated before the clause. The last activity row still showed Review waiting on Checkout's transaction. Both workers finished, no experiment backend remained, and cleanup passed.

This supersedes §7's pending-deadlock-evidence expectation: the deadlock itself is now proven for the exact controlled interleaving, but structured observer capture is still incomplete. LOG-893 prepares a harness-only correction that does not depend on the truncated query tail. Natural production timing remains unproven; no application or production change is authorized. See [LOG-893_LOG889_RECIPROCAL_DEADLOCK_EVIDENCE_AND_QUERY_TRUNCATION_FIX.md](LOG-893_LOG889_RECIPROCAL_DEADLOCK_EVIDENCE_AND_QUERY_TRUNCATION_FIX.md).
