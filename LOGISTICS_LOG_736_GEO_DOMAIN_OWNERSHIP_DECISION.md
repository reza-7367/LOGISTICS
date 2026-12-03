# LOG-736 — Geo/Location Domain Ownership Decision

**Date:** 2026-12-02  
**Repository:** `reza-bagheri66/LOGISTICS` / `main`  
**Status:** OWNER DECISION RECORDED / DOMAIN CONTRACT ACCEPTANCE STILL PENDING

## 1. Owner decision

The Product/Platform Owner explicitly approved the recommendation to define **Geo/Location as an independent domain in the PinMarket architecture** and confirmed that **the Product/Platform Owner retains ownership and decision authority for this domain**.

This approval establishes the domain boundary and accountable owner. It does not mean that every downstream technical proposal in LOG-735 has been accepted, nor does it authorize implementation in Accounts, Orders, Geo or Logistics.

## 2. Scope of the decision

Geo/Location is to be treated as the authoritative domain for geographic reference data, subject to a later accepted contract. Its expected responsibility includes geographic entities, supported hierarchy/relationships, stable identifiers, aliases/localized labels, lifecycle/revision semantics, provenance and coverage metadata.

Geo/Location does **not** own:
- users' reusable personal address books;
- Order-specific submitted destination facts or immutable fulfillment snapshots;
- recipient identity/contact data;
- building/unit/floor/access instructions or private delivery notes;
- private exact delivery coordinates merely because they are spatial values.

The proposed separation remains:
- Geo/Location: geographic reference authority;
- Accounts or a separately appointed Address owner: reusable personal addresses;
- Orders: checkout-submitted destination facts and immutable fulfillment-generation snapshots;
- Logistics: consumption of pinned, validated snapshots only;
- Privacy/Security: cross-domain access and disclosure controls.

## 3. What remains undecided

This ownership decision does not select:
- a geographic dataset or commercial/open-data provider;
- initial country coverage or street/alley completeness targets;
- first-party directory curation/import governance details;
- database schema, API contract/transport or service deployment topology;
- freshness SLA, update cadence, licensing or provider exit strategy.

These decisions require evidence and a separate design/acceptance step. LOG-735 remains a proposal for the technical contract; acceptance of its detailed model and interfaces is still pending.

## 4. Consequences for Logistics V1

LOG-734's structured destination contract remains dependent on the Geo/Location contract and Orders' snapshot contract. LOG-733's preview policy is unchanged: city, neighborhood and street must be authoritatively resolved and pinned; alley must be a valid component or explicitly not applicable; unknown/missing/untrusted components trigger Option A (no pre-acceptance destination preview).

No Logistics Mission detail endpoint is authorized by this ownership decision. No code, schema, migration, API, provider integration or endpoint was changed or authorized.

## 5. Stage result

**Geo/Location independent-domain ownership: OWNER APPROVED.**  
**Accountable owner: Product/Platform Owner (user).**  
**Detailed Geo contract and provider strategy: PENDING.**  
**LOG-734/LOG-735 cross-domain acceptance: PENDING.**  
Documentation-only decision record; no CI run is applicable.
