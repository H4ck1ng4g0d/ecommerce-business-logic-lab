# Economic Integrity in E-commerce APIs: Three Business Logic Boundaries

**Application Security case study · fictional educational laboratory · Python / FastAPI / SQLite**

## Executive summary

This case study examines three independent economic invariants: a SKU must be charged at its authoritative price, a single-use coupon must not accumulate, and an order cannot transition to `PLACED` without satisfying prerequisites. Each scenario includes a deliberately vulnerable route, a secure route, a legitimate baseline, one controlled mutation and an independently queried SQLite state oracle.

The laboratory uses fictional products. It neither targets a real merchant nor processes payments. Consequently, the impact descriptions concern **local persisted cart or checkout state**, not an actual purchase or financial loss.

## Architecture and trust boundary

```text
HTTP client / proxy
        |
        v
FastAPI endpoints -----> SQLite baskets + lines
        |                       ^
        +---- GET /oracle/{mode}+

Client-controlled: sku, price_id, quantity, coupon code, requested transition.
Server-authoritative: catalog unit price, coupon uniqueness, legal state transitions.
```

The security boundary is crossed when client-supplied values are treated as authority for economic state instead of being checked against server-side rules.

## Scenario A — Broken product / price binding

**Rule:** The premium jacket (`sku-premium`) costs 9000 cents regardless of any client-provided `price_id`. The basic hoodie costs 2200 cents.

**Hypothesis:** If the backend looks up an item using `sku` but separately chooses its amount from `price_id`, mismatching these identifiers can persist an expensive SKU at a cheap price.

**Baseline:** Sending `sku-premium` and `price-premium` creates a 9000-cent line.

**One-variable mutation:** Keep `sku-premium`, change only `price_id` to `price-basic`.

**Oracle:** `GET /oracle/vulnerable` records the line as `sku-premium` at 2200 cents. `GET /oracle/safe` records 9000 cents for the same mutated input.

**Root cause:** The vulnerable implementation resolves identity and price independently. The secure implementation derives the charged unit price from the authoritative catalog record for `sku`, ignoring the conflicting client price identifier.

## Scenario B — Coupon stacking

**Rule:** Coupon `SAVE10` is allowed once per basket. The synthetic calculation grants 10% off the current subtotal.

**Hypothesis:** Applying the same valid code twice may incorrectly grant a second discount if the backend records each application without checking prior use.

**Baseline:** Add one premium item at 9000 cents; apply `SAVE10` once; expected total 8100 cents.

**One-variable test:** Repeat the same coupon application.

**Oracle:** The vulnerable basket persists `coupon_applications=2` and `total_cents=7200`. The secure basket returns 409 on the second application and preserves `coupon_applications=1`, `total_cents=8100`.

**Root cause / fix:** Missing idempotency or one-use enforcement. The secure path checks the stored coupon count. Real systems should enforce uniqueness transactionally and maintain deterministic rounding and eligibility rules.

## Scenario C — Checkout state bypass

**Rule:** `PLACED` requires an item in the cart and a successful lab-only payment authorization marker.

**Hypothesis:** A client-provided state transition may move an order directly to `PLACED` without satisfying prerequisites.

**Baseline:** Reset to `CART`, with no items and no authorization marker.

**Minimal test:** Request `PLACED` directly.

**Oracle:** Vulnerable mode persists `checkout_state=PLACED` while `payment_authorized=false`. Secure mode returns 409 and retains `CART`; after adding an item and setting the synthetic authorization marker, the transition succeeds.

**Caveat:** The authorization marker is a **fictional boolean**. No actual payment provider is contacted, and `PLACED` does not mean payment was executed.

## Hunter's Loop / independent Oracle

1. Select the operation and business invariant.
2. Define the boundary: **Value** for pricing/promotions, **State** for checkout.
3. Capture a legitimate baseline.
4. Change one controlled input or repeat one operation.
5. Read the stored state independently using `GET /oracle/{mode}`.
6. Mark the *local lab scenario* `CONFIRMED` only when the invariant is violated; mark the secure implementation `PASSED` only when persistence remains valid.

An HTTP 200 response is not enough. A failure response is also insufficient if persistent state has already changed. Always interrogate the Oracle.

## Remediation summary

- **Price integrity:** Resolve price from the server-side SKU/variant catalog; never accept arbitrary client price mapping as authoritative. Revalidate at checkout.
- **Coupon integrity:** Store redemption/usage state and enforce uniqueness under a transaction. Validate eligibility, stacking rules and limits.
- **Checkout integrity:** Use a server-owned state machine; verify trusted payment status, current state, inventory and basket ownership; execute state changes transactionally.
- **Testing:** Cover expected and unauthorized transitions with automated database-state assertions.

## Try it

Follow [HTTP exercises](HTTP-EXERCISES.md) and run `python -m unittest discover -s tests -v` to reproduce the nine regression checks.

**Takeaway:** Economic invariants belong on the backend, and correctness is measured by persisted state rather than a response code.
