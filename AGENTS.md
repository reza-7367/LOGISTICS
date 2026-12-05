# Repository Working Instructions

These instructions govern work in this repository. The repository owner's explicit scope, decisions and approvals take precedence.

## 1. Work in bounded, reviewable batches

- Work only on the requested repository and domain. Do not modify unrelated domains to make progress.
- Group related changes into a coherent, reviewable batch; do not combine unrelated changes merely to reduce commit count.
- Keep the working tree internally consistent. Record architectural decisions and implementation evidence in their canonical documents.
- Do not repeat a completed audit or qualification unless new evidence contradicts it.

## 2. Testing policy — owner-controlled, focused only

- Run tests only for files and behaviors changed in the current batch, plus the minimum directly affected integration boundary when technically necessary.
- Do not run unrelated tests, broad suites, or duplicate tests merely as routine.
- A documentation-only change does not require tests unless the documentation change affects executable workflow configuration or another testable artifact.
- Full Suite is exceptional. Run it only when a specific technical risk cannot be adequately covered by focused tests and only after the repository owner separately approves that run.
- Before any test or CI run, state the exact test labels/scope and why they are necessary, then wait for the owner's explicit approval.
- Never dispatch GitHub Actions, SQL concurrency tests, or other CI jobs without that approval.
- CI is manual-only. Do not add push, pull_request, schedule, or other automatic test triggers unless the owner explicitly changes this policy.
- Do not infer that a test passed from a workflow file, a commit, or a previous run. Record the exact tested commit, run ID, scope, result, test count, and skipped jobs when available.

## 3. Risk and evidence discipline

- For authorization, security, money, inventory, custody, delivery, irreversible transitions, migrations, concurrency and locking, identify the exact affected invariant and failure mode before changing code.
- Prefer the smallest focused regression test that proves the changed behavior.
- Distinguish source inspection, generated SQL, catalog evidence, executed tests, CI qualification and production evidence. They are not interchangeable.
- A test pass does not prove an unimplemented workflow, cross-domain ownership, production readiness, or a design gate.
- Do not claim a feature, stage, physical design or contract is complete without its stated acceptance evidence.

## 4. CI and commit discipline

- All remaining GitHub Actions workflows are manual-dispatch only. The owner must explicitly authorize every run.
- For an approved run, use the narrowest sufficient scope and explicit test labels. Targeted dispatch without labels must fail closed.
- Full Suite remains deferred unless separately approved for a clearly stated acceptance reason.
- Inspect the workflow configuration before proposing a run. Do not rerun an unchanged suite without a new reason.
- If an approved test fails, stop expanding the batch, inspect the failure, and rerun only the smallest relevant test after correction.
- Update the Roadmap, Implementation Status and Decision Log only to reflect actual changes and evidence.

## 5. Reporting

For each batch, report:
1. files and domains changed;
2. behavior or documentation corrected;
3. tests/CI actually run — or explicitly state none;
4. exact commit and run identifiers where applicable;
5. remaining gaps, gates and the next bounded action.

## 6. Scope and ownership

- The active project scope must be taken from the owner's latest instruction. For Logistics work, the canonical repository is reza-7367/LOGISTICS, branch main, unless the owner explicitly selects another branch for a bounded task.
- Orders owns commercial orders, status and fulfillment authorization.
- Stores owns Store records, Store authority, readiness and Store handover evidence.
- Accounts owns identity and login.
- Geo owns shared geographic data/contracts.
- Logistics owns Shipment, Mission, Dispatch, Assignment, Pickup/Custody, delivery operations, recovery and logistics evidence.
- Do not transfer ownership across these boundaries or invent evidence on behalf of another domain.
- Logistics is a modular monolith inside one Django app/package boundary; do not create separate Django apps for internal Logistics submodules without explicit approval.

## 7. Logistics Cloud handoff

For Cloud-agent work in this repository, also read LOGISTICS_CLOUD_HANDOFF.md. It defines the current baseline, active task and restrictions and does not override the owner's explicit approvals or the rules in this file.

## 8. Current owner-controlled CI instruction

LOG-857 (2026-12-03) is binding for execution: no automatic CI, no unapproved manual dispatch, focused tests only for changed files/behaviors, and Full Suite only with a separate explicit owner approval. If any older document or workflow note conflicts with this section, follow LOG-857 and the owner's latest instruction.
