# LOG-873 — E1 tooling merge and execution status

**Date:** 2026-12-06  
**Repository:** `reza-7367/LOGISTICS`  
**Branch:** `main`  
**Merged commit:** `86295b4ba1a26dc110360b22ce7aef9f354575b2`  
**PR:** [#7 — LOG-873](https://github.com/reza-7367/LOGISTICS/pull/7)  
**PR head:** `0df999b7846776348bad4a450ea5fa1c1d8f6323`

## 1. Merge record

The Product Owner explicitly approved merging PR #7. GitHub reports the PR merged successfully using squash merge. The main branch now points to `86295b4ba1a26dc110360b22ce7aef9f354575b2`.

The PR introduced exactly four files:

- `.github/workflows/wp02-e1-c2-c4-fk-trigger-catalog.yml`
- `.github/scripts/wp02_e1_c2_c4_fk_trigger_report.sh`
- `.github/scripts/wp02_e1_migrate.py`
- `.github/scripts/wp02_e1_o1_query_evidence.py`

The merge contains no application/model/migration/schema change and does not modify E0 tooling. The workflow is manual-only (`workflow_dispatch`).

## 2. Validation performed before merge

The PR branch was compared with `main` immediately before merge: one commit ahead, zero behind, and exactly the four files listed above. The reviewed PR head matched the explicitly approved SHA.

Cloud's pre-merge report records shell syntax, Python compilation, YAML parsing, and synthetic PostgreSQL 16 catalog-query checks. These are implementation checks only; they are not execution against the pinned PostgreSQL 18 / PostGIS disposable schema. The Python scripts have not yet been qualified in the actual Django runtime.

## 3. E1 execution status

**Status at merge time (historical; superseded by §5): IMPLEMENTED AND MERGED / RUNTIME EVIDENCE PENDING.**

The connected GitHub operations available to this review session support PR merge and read-only workflow inspection, but do not expose an Actions `workflow_dispatch` operation. No E1 workflow run was created by this session. The earlier pre-merge dispatch attempt returned HTTP 404 because the workflow was not yet on the default branch; that attempt did not create a run and must not be counted as an execution.

Cloud must now dispatch `.github/workflows/wp02-e1-c2-c4-fk-trigger-catalog.yml` exactly once from `main`, using the merged commit above, then report the run URL/ID, head SHA, conclusion, job result, artifact ID/name/size and SHA-256. Inspect the artifact contents and reconcile them against LOG-872 acceptance criteria before claiming E1 PASS.

Do not re-run the workflow merely because an artifact/reporting step fails. Diagnose the exact run first and obtain a new explicit owner decision before any retry if the workflow's one-run evidence attempt is inconclusive.

## 4. Scope and gates

E1 is limited to the five FK/RI-trigger relationships and O1 SQL/EXPLAIN evidence defined in `LOG-872_BOUNDED_FK_TRIGGER_AND_O1_EVIDENCE_PLAN.md`. LOG-870 E0 remains immutable and is the evidence source for `stores_vendor.user_id → accounts_user.id` and its unique index.

E1 catalog metadata and EXPLAIN do not prove deferred-trigger firing order or actual row-lock acquisition order. C2 A4, O1 A5 lock observation, C3 S.2 and C4 S.3 remain separately gated and are not authorized by the merge approval. No Full Suite, unrelated workflow, production database action or application-code change is authorized here.

Until E1 artifact verification and the remaining bounded evidence are complete: C2/C3/C4/O1 remain open; global writer inventory remains incomplete; Physical Design Freeze = **NO**; global Implementation Authorization = **NO-GO** outside previously approved narrow slices.

## 5. E1 execution result (2026-12-07)

**Run:** [`47700284161`](https://github.com/reza-7367/LOGISTICS/actions/runs/47700284161), attempt 1, event `workflow_dispatch`, ref `main`, head SHA `c38626e9f8088256aa2e44579e323429fb88370f` (dispatched exactly once by Cloud; the four E1 files at that commit are byte-identical to the approved PR head `0df999b…`). **Job:** `146242530578`, conclusion **success**; all 14 steps succeeded (guard, preflight, 47-migration provisioning, context, read-only catalog, O1, acceptance, upload).
**Artifact:** `wp02-e1-c2-c4-fk-trigger-catalog`, id `16008453643`, 16,374 bytes, GitHub zip digest `sha256:f1819b5be39f1119ddc334d6c2a3ac085498e71132b76b92e0195d74a48bbe2f`, not expired.

**Environment (from job log and snapshot):** database `test_pinmarket_wp02_e1_disposable` on `127.0.0.1`; PostgreSQL 18.6 (`server_version_num` 180006); PostGIS 3.6.4; Django 6.1.3; image `postgis/postgis:18-3.6`; manifest SHA-256 `37926ce7c4941280459aad97ee9f971458ed5cf45e64932416e3a1b05bb3e943`; "Applied exactly 47 migrations"; the snapshot lists 47 applied migrations. The catalog session was verified read-only.

**Catalog evidence (PostgreSQL catalog evidence, disposable DB).** Exactly five FKs, one match per required relationship, each with exactly four RI triggers (this count is an observation, not an assumed constant):

| # | Cand. | FK (constraint name as found) | Definition |
|---|---|---|---|
| 1 | C2 | `orders_order.user_id → accounts_user.id` (`orders_order_user_id_e9b59eb1_fk_accounts_user_id`) | DEFERRABLE INITIALLY DEFERRED |
| 2 | C2 | `accounts_useraddress.user_id → accounts_user.id` (`accounts_useraddress_user_id_5348f16c_fk_accounts_user_id`) | DEFERRABLE INITIALLY DEFERRED |
| 3 | C2 | `orders_vendororder.store_id → stores_store.id` (`orders_vendororder_store_id_a2b862ac_fk_stores_store_id`) | DEFERRABLE INITIALLY DEFERRED |
| 4 | C4 | `stores_store.vendor_id → stores_vendor.id` (`stores_store_vendor_id_670285fa_fk_stores_vendor_id`) | DEFERRABLE INITIALLY DEFERRED |
| 5 | C3 | `stores_storemembership.store_id → stores_store.id` (`stores_storemembership_store_id_272feb71_fk_stores_store_id`) | DEFERRABLE INITIALLY DEFERRED |

For all five: `condeferrable`, `condeferred`, `convalidated`, `conenforced` = true; `confmatchtype` = `s` (simple); `confupdtype` = `confdeltype` = `a` (NO ACTION) — including the membership→Store FK, so any cascade on Store deletion is Django application-level (Collector), not a database `ON DELETE CASCADE`. Each FK has four internal RI triggers, all enabled (`O`), deferrable and initially deferred: `RI_FKey_check_ins`/`RI_FKey_check_upd` on the referencing table and `RI_FKey_noaction_del`/`RI_FKey_noaction_upd` on the referenced table. No E0 Vendor FK, Product FK or other relation was captured. Catalog metadata does not establish trigger firing order or lock-acquisition order.

**O1 evidence.** Generated SQL (captured from the real `.get()` call without executing the locking query): `SELECT <all StoreEditRequest, Store and User columns> FROM stores_storeeditrequest INNER JOIN stores_store ON … INNER JOIN accounts_user ON (stores_storeeditrequest.submitted_by_id = accounts_user.id) WHERE stores_storeeditrequest.id = %s LIMIT 21 FOR UPDATE` — plain `FOR UPDATE`, no `OF` clause (so, by PostgreSQL semantics, row marks apply to all three joined relations: source inference from the SQL). One integer parameter, recorded by type with the value redacted. `EXPLAIN (VERBOSE, COSTS, SETTINGS)` on the one-row-per-table fixture: `Limit → LockRows → Nested Loop → (Nested Loop → Seq Scan stores_storeeditrequest [Filter id = 1], Seq Scan stores_store), Seq Scan accounts_user`; `Settings: search_path = 'public'`; no index scan was chosen (an artifact of the tiny fixture, not a statement about production plans). No EXPLAIN ANALYZE and no lock probe was run. **EXPLAIN shows plan shape only; it does not prove the order in which row locks are acquired, a wait-for edge or a deadlock.**

**Acceptance (`e1-acceptance.json`):** `overall_passed: true`, 14 of 14 checks passed (identity/PostgreSQL 18; PostGIS recorded; run context complete; exactly 47 migrations equal to the pinned manifest; five relationships with one FK each; five FKs; every FK has ≥1 RI trigger; no out-of-scope relation; split reports consistent; O1 SQL has FOR UPDATE; parameters redacted; EXPLAIN shows LockRows; one StoreEditRequest fixture row; no EXPLAIN ANALYZE or lock probe).

**SHA-256 of output files** (printed by the job from `SHA256SUMS`): `e1-acceptance.json` 7582d13b…850f8; `e1-fk-catalog.json` 79b0798a…dc7; `e1-fk-trigger-snapshot.json` 46b72508…048; `e1-ri-triggers.json` 97d1dcd4…e77; `migrate.log` 2e1b5661…03a; `o1-explain.txt` db430608…a072; `o1-generated-sql.sql` 9040630b…f43b; `o1-parameters-redacted.json` 813e120b…c1b; `o1-report.json` 5bbc9020…b24; `o1-step.log` 1d71ad90…168; `pinned-manifest.json` 37926ce7…e943; `run-context.txt` 4c3b0549…df320 (full values in the run log).

**Verification at Cloud-report time.** Cloud could not download the artifact ZIP from its execution environment and therefore initially reviewed the job log only. This limitation was subsequently closed by an independent download of artifact `16008453643` through the GitHub artifact API during the architecture review. The ZIP was extracted and every entry listed in `SHA256SUMS` was checked with `sha256sum -c`; all 12 file checks passed. The locally computed ZIP SHA-256 exactly matches the GitHub API digest: `f1819b5be39f1119ddc334d6c2a3ac085498e71132b76b92e0195d74a48bbe2f`. The previously unprinted `o1-parameters-redacted.json` and `run-context.txt` bodies were also inspected directly.

**Status: E1 EXECUTED — RUN SUCCEEDED; ARTIFACT ZIP AND ALL 12 FILE CHECKSUMS INDEPENDENTLY VERIFIED.** This completes only the bounded FK/RI-trigger catalog and O1 SQL/EXPLAIN evidence. It does not prove or authorize C2 A4, O1 A5, C3 S.2 or C4 S.3, deferred-trigger firing order, any wait-for edge or deadlock, Physical Design Freeze or global Implementation Authorization. C2/C3/C4/O1 remain open; global Store/Product writer inventory remains incomplete; Physical Design Freeze = **NO**; Implementation Authorization = **NO-GO** outside approved narrow slices. No further E1 run is authorized.


## 6. Independent artifact verification and architectural reconciliation (2026-12-07)

**Artifact download and integrity:** The GitHub artifact ZIP was independently downloaded from artifact ID `16008453643` into the review environment. Exact archive size: 16,374 bytes. Its computed SHA-256 is `f1819b5be39f1119ddc334d6c2a3ac085498e71132b76b92e0195d74a48bbe2f`, exactly matching the Actions Artifacts API digest. The archive contains 13 entries: `SHA256SUMS` plus 12 evidence files. `sha256sum -c SHA256SUMS` returned **OK for all 12 evidence files**. The complete run context and redacted parameter file were inspected directly, closing Cloud's earlier artifact-download limitation.

**Confirmed artifact facts:**
- `run-context.txt` binds the evidence to commit `c38626e9f8088256aa2e44579e323429fb88370f`, run `47700284161`, attempt 1, `refs/heads/main`, PostgreSQL 18.6, PostGIS 3.6.4, Django 6.1.3, image `postgis/postgis:18-3.6`, and disposable database `test_pinmarket_wp02_e1_disposable` on `127.0.0.1`.
- The pinned migration manifest and `migrate.log` agree on exactly 47 migrations; manifest SHA-256 is `37926ce7c4941280459aad97ee9f971458ed5cf45e64932416e3a1b05bb3e943`.
- The five FK records each have one column on each side, are validated/enforced, DEFERRABLE INITIALLY DEFERRED, MATCH SIMPLE, and NO ACTION for UPDATE and DELETE. Each has four observed internal RI triggers; all four are enabled, deferrable and initially deferred. The trigger report and snapshot agree.
- In particular, `stores_storemembership.store_id → stores_store.id` is **database NO ACTION**, despite Django model `on_delete=CASCADE`; Store deletion therefore relies on Django's Collector to delete dependent membership rows. This reinforces, but does not prove, the C3 S.2 candidate.
- `stores_store.vendor_id → stores_vendor.id` is deferred NO ACTION; together with the separately qualified E0 Vendor→User relationship, the schema evidence required to frame C4 S.3 is now present. It does not prove a C4 wait edge or deadlock.
- O1's exact SQL is an inner join of `stores_storeeditrequest`, `stores_store` and `accounts_user`, ending in an unqualified `FOR UPDATE` with no `OF` target. Under PostgreSQL row-mark semantics, all lockable joined relations are in the lock scope. The one integer parameter is explicitly redacted. The plan contains `LockRows` above nested loops and sequential scans on the one-row fixture. This establishes the query's lock footprint, **not** the order in which the three relations' rows are locked.
- Acceptance is `overall_passed=true`, all 14 checks true. No EXPLAIN ANALYZE, explicit lock probe, trigger firing-order observation, wait-for edge or deadlock was produced.

**Architectural disposition:** LOG-873/E1 is now closed for its exact bounded evidence scope. C2, C3, C4 and O1 remain open. No application behavior or schema decision follows automatically from this evidence. The earlier sections' merge-time and Cloud-report-time limitations are historical and superseded by this independent artifact verification.

**Recommended next bounded stage (proposal only; not authorized):** prioritize O1/A5 as a disposable-database lock-footprint observation. The actual generated SQL proves an unqualified joined `FOR UPDATE` reaches the Store and submitter User relations, while neither SQL nor EXPLAIN identifies acquisition order. A narrowly controlled two-connection A5 observation can determine whether a blocked review statement already holds the submitter User row before it waits on Store, which is the missing fact needed before changing the lock target (for example, considering `of=(\"self\",)`). Do not change the ORM query based on the plan alone. After O1/A5 is resolved, prepare C3/S.2 and C4/S.3 in their existing narrow fixtures; C2/A4 remains separately evidence-first. Each observation/test requires its own explicit owner authorization. No A5, A4, S.2, S.3, Full Suite or additional workflow was run or authorized by this review.
