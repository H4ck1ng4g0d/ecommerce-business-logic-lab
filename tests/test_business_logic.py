import tempfile
import unittest
from pathlib import Path
from fastapi.testclient import TestClient
from app.main import create_app

class BusinessLogicTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.client = TestClient(create_app(str(Path(self.temp.name) / "lab.sqlite3")))

    def tearDown(self):
        self.client.close()
        self.temp.cleanup()

    def add(self, mode, sku="sku-premium", price_id="price-basic"):
        return self.client.post(f"/{mode}/cart/add", json={"sku": sku, "price_id": price_id, "quantity": 1})

    def oracle(self, mode):
        return self.client.get(f"/oracle/{mode}").json()

    def test_baseline_and_reset(self):
        self.assertEqual(self.oracle("safe")["total_cents"], 0)
        self.add("safe")
        self.assertEqual(self.oracle("safe")["total_cents"], 9000)
        self.client.post("/lab/reset")
        self.assertEqual(self.oracle("safe")["total_cents"], 0)

    def test_vulnerable_cross_product_price_binding(self):
        self.assertEqual(self.add("vulnerable").status_code, 200)
        state = self.oracle("vulnerable")
        self.assertEqual(state["items"][0]["sku"], "sku-premium")
        self.assertEqual(state["total_cents"], 2200)

    def test_safe_server_side_price_binding(self):
        self.assertEqual(self.add("safe").status_code, 200)
        state = self.oracle("safe")
        self.assertEqual(state["items"][0]["sku"], "sku-premium")
        self.assertEqual(state["total_cents"], 9000)

    def test_invalid_sku_and_price_identifiers_rejected(self):
        self.assertEqual(self.add("safe", sku="missing").status_code, 422)
        self.assertEqual(self.add("vulnerable", price_id="missing").status_code, 422)

    def test_coupon_stacking_vulnerable(self):
        self.add("vulnerable", price_id="price-premium")
        for _ in range(2):
            self.assertEqual(self.client.post("/vulnerable/coupon/apply", json={"code": "SAVE10"}).status_code, 200)
        state = self.oracle("vulnerable")
        self.assertEqual((state["coupon_applications"], state["total_cents"]), (2, 7200))

    def test_coupon_stacking_safe(self):
        self.add("safe")
        self.assertEqual(self.client.post("/safe/coupon/apply", json={"code": "SAVE10"}).status_code, 200)
        self.assertEqual(self.client.post("/safe/coupon/apply", json={"code": "SAVE10"}).status_code, 409)
        state = self.oracle("safe")
        self.assertEqual((state["coupon_applications"], state["total_cents"]), (1, 8100))

    def test_checkout_state_bypass_vulnerable(self):
        self.assertEqual(self.client.post("/vulnerable/checkout/advance", json={"next_state": "PLACED"}).status_code, 200)
        state = self.oracle("vulnerable")
        self.assertEqual(state["checkout_state"], "PLACED")
        self.assertFalse(state["payment_authorized"])

    def test_checkout_requires_preconditions_safe(self):
        payload = {"next_state": "PLACED"}
        self.assertEqual(self.client.post("/safe/checkout/advance", json=payload).status_code, 409)
        self.add("safe")
        self.assertEqual(self.client.post("/safe/checkout/advance", json=payload).status_code, 409)
        self.client.post("/safe/payment/authorize")
        self.assertEqual(self.client.post("/safe/checkout/advance", json=payload).status_code, 200)
        state = self.oracle("safe")
        self.assertTrue(state["payment_authorized"])
        self.assertEqual(state["checkout_state"], "PLACED")

    def test_unknown_coupon_has_no_effect(self):
        self.add("safe")
        self.assertEqual(self.client.post("/safe/coupon/apply", json={"code": "INVALID"}).status_code, 422)
        self.assertEqual(self.oracle("safe")["coupon_applications"], 0)

if __name__ == "__main__":
    unittest.main()
