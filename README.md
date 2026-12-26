# E-commerce Business Logic Lab 🛒

**A local-only, reproducible Application Security lab for economic integrity in APIs.**

[English writeup](docs/WRITEUP-EN.md) · [Artículo en español](docs/WRITEUP-ES.md) · [HTTP exercises](docs/HTTP-EXERCISES.md)

[![Python tests](https://img.shields.io/badge/tests-9%20passing-success)](#verification) ![Python](https://img.shields.io/badge/Python-3.12%2B-blue) ![License](https://img.shields.io/badge/license-MIT-lightgrey)

## What the lab demonstrates

A fictional storefront has two independent environments, `vulnerable` and `safe`, backed by SQLite. You can compare the same inputs and verify the resulting **persisted economic state** using `GET /oracle/{mode}`.

| Security boundary | Vulnerable behavior | Secure behavior |
| --- | --- | --- |
| Product / price binding | Premium SKU persisted at basic-item price | Unit price determined by authoritative SKU catalog |
| Coupon application | `SAVE10` applies twice (20% total) | Second application rejected; state unchanged |
| Checkout state | `PLACED` reached without payment authorization | Requires item and lab authorization marker |

**All products, identifiers, payment markers and vulnerabilities are fictional. No third-party data or real bug-bounty PoCs are included.** The checkout step changes a lab-local state flag and does **not** make a purchase, charge a card or connect to a payment provider.

## Quick start (Kali Linux / Linux)

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
uvicorn app.main:app --host 127.0.0.1 --port 8002
```

Open <http://127.0.0.1:8002/docs> or use the examples in [HTTP exercises](docs/HTTP-EXERCISES.md).

**Bind only to `127.0.0.1`.** The `/vulnerable/` routes are intentionally insecure and `/lab/reset` has no authentication; this is not deployable production software.

## API overview

- `GET /catalog` — static fictional catalog.
- `POST /lab/reset` — reset both simulated baskets.
- `GET /oracle/{mode}` — independently read basket lines, totals, coupons and state.
- `POST /{mode}/cart/add` — client sends `sku`, `price_id`, `quantity`.
- `POST /{mode}/coupon/apply` — simulate `SAVE10` coupon.
- `POST /{mode}/payment/authorize` — set a fictional authorization marker.
- `POST /{mode}/checkout/advance` — attempt transition to `PLACED`.

Here `{mode}` is either `vulnerable` or `safe`.

## Verification

```bash
python -m unittest discover -s tests -v
```

Nine tests cover legitimate baselines, server-side price binding, coupon stacking, checkout preconditions and persisted-state oracles. Tests instantiate isolated databases.

## Threat model and limitations

- Demonstrates **business-logic invariants**, not authentication, BOLA, concurrency, or payment-provider security.
- Vulnerable and secure modes are deliberately separated for educational clarity.
- `SAVE10` is a synthetic coupon with deliberately simplified arithmetic; real promotions need richer eligibility rules and exact financial rounding.
- Price persistence is demonstrated in the SQLite **cart**; no production payment-manipulation claim is made.
- The secure examples illustrate the stated invariants; production systems additionally need authorization, stock reservation, audit trails, transactions and payment verification.

## Contents

```text
app/main.py                 FastAPI + SQLite vulnerable/secure logic
tests/test_business_logic.py 9 regression tests
docs/WRITEUP-EN.md          English case study
docs/WRITEUP-ES.md          Spanish case study
docs/HTTP-EXERCISES.md     curl requests and expected Oracles
.github/workflows/tests.yml GitHub Actions
```

MIT-licensed educational code. Do not deploy the intentionally vulnerable routes to any public interface.
