# HTTP exercises — local lab only

Start the API with `uvicorn app.main:app --host 127.0.0.1 --port 8002` and use a **second** terminal for the commands below. `python3 -m json.tool` formats the independent Oracle output.

All endpoints are **fictional and local-only**. They must not be deployed publicly.

## A. Product/price binding

```bash
curl -s -X POST http://127.0.0.1:8002/lab/reset
curl -s -X POST http://127.0.0.1:8002/vulnerable/cart/add \
  -H 'Content-Type: application/json' \
  -d '{"sku":"sku-premium","price_id":"price-basic","quantity":1}'
curl -s http://127.0.0.1:8002/oracle/vulnerable | python3 -m json.tool

curl -s -X POST http://127.0.0.1:8002/safe/cart/add \
  -H 'Content-Type: application/json' \
  -d '{"sku":"sku-premium","price_id":"price-basic","quantity":1}'
curl -s http://127.0.0.1:8002/oracle/safe | python3 -m json.tool
```

**Oracle:** `vulnerable.total_cents = 2200`; `safe.total_cents = 9000`. In both records the item SKU is `sku-premium`.

## B. Coupon stacking

Reset before each exercise. Add a premium product with correct `price-premium` to each mode. Apply the same code twice:

```bash
curl -s -X POST http://127.0.0.1:8002/lab/reset
for mode in vulnerable safe; do
  curl -s -X POST "http://127.0.0.1:8002/$mode/cart/add" \
    -H 'Content-Type: application/json' \
    -d '{"sku":"sku-premium","price_id":"price-premium","quantity":1}' >/dev/null
  for n in 1 2; do
    curl -s -o /dev/null -w "${mode} attempt ${n}: HTTP %{http_code}\n" \
      -X POST "http://127.0.0.1:8002/$mode/coupon/apply" \
      -H 'Content-Type: application/json' -d '{"code":"SAVE10"}'
  done
  curl -s "http://127.0.0.1:8002/oracle/$mode" | python3 -m json.tool
done
```

**Oracle:** vulnerable: 2 applications and 7200 cents; safe: 1 application and 8100 cents, second application HTTP 409.

## C. Checkout state

```bash
curl -s -X POST http://127.0.0.1:8002/lab/reset
curl -s -X POST http://127.0.0.1:8002/vulnerable/checkout/advance \
  -H 'Content-Type: application/json' -d '{"next_state":"PLACED"}'
curl -s http://127.0.0.1:8002/oracle/vulnerable | python3 -m json.tool

curl -s -i -X POST http://127.0.0.1:8002/safe/checkout/advance \
  -H 'Content-Type: application/json' -d '{"next_state":"PLACED"}'
curl -s http://127.0.0.1:8002/oracle/safe | python3 -m json.tool
```

**Oracle:** vulnerable: `PLACED` with `payment_authorized=false`; safe: remains `CART`.

The secure transition can be completed in this *simulation* only after adding an item and calling `POST /safe/payment/authorize`. **This is not a real payment authorization.**

## Safety note

All routes deliberately simplify real commerce and are provided solely to study server-side invariants. Test against `127.0.0.1`; never expose the lab on `0.0.0.0` or a public host.
