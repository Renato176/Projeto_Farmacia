import unittest
from decimal import Decimal

import httpx

from farmacia.asaas import (
    AsaasClient, AsaasConfig, AsaasError, AsaasUncertainError,
    authenticated_checkout_event, checkout_payload,
)


CHECKOUT_ID = "c7b1c696-b27b-4d3d-80b9-d1c018e387f8"
WEBHOOK_TOKEN = "a-separate-webhook-secret-for-tests-12345"


def quote(**overrides):
    values = dict(reference="sale-1", total=Decimal("86.00"), billing_type="PIX",
                  return_url="https://farmacia.example/vendas")
    values.update(overrides)
    return checkout_payload(**values)


class PayloadTests(unittest.TestCase):
    def test_quote_total_and_no_customer_data(self):
        payload = quote()
        self.assertEqual(payload["items"][0]["value"], 86.0)
        self.assertEqual(payload["externalReference"], "sale-1")
        self.assertEqual(payload["chargeTypes"], ["DETACHED"])
        self.assertNotIn("customerData", payload)

    def test_reject_invalid_money_before_provider_call(self):
        for total in [0, 1.2, Decimal("NaN"), Decimal("Infinity"),
                      Decimal("-1"), Decimal("0"), Decimal("0.001"),
                      Decimal("1E+1000"), Decimal("99999999999999999.99")]:
            with self.subTest(total=total), self.assertRaises(ValueError):
                quote(total=total)

    def test_only_supported_payment_methods(self):
        self.assertEqual(quote(billing_type="CREDIT_CARD")["billingTypes"], ["CREDIT_CARD"])
        for method in ["DEBIT_CARD", "dinheiro", "PIX "]:
            with self.subTest(method=method), self.assertRaises(ValueError):
                quote(billing_type=method)

    def test_reject_unsafe_callback_and_expiration(self):
        for url in ["http://example.com", "https://user:secret@example.com",
                    "https://example.com?a=1", "https://example.com/#paid", "//example.com"]:
            with self.subTest(url=url), self.assertRaises(ValueError):
                quote(return_url=url)
        for minutes in [9, 1441, True, 30.5]:
            with self.subTest(minutes=minutes), self.assertRaises(ValueError):
                quote(expires_in_minutes=minutes)

    def test_config_is_explicit_and_secret_is_not_represented(self):
        config = AsaasConfig("test-secret")
        self.assertNotIn("test-secret", repr(config))
        self.assertEqual(config.api_url, "https://api-sandbox.asaas.com/v3")
        self.assertIn("sandbox.asaas.com/", config.checkout_url(CHECKOUT_ID))
        with self.assertRaises(ValueError):
            AsaasConfig("")
        with self.assertRaises(ValueError):
            AsaasConfig("secret", "prod-typo")


class ClientTests(unittest.IsolatedAsyncioTestCase):
    async def test_sandbox_request_and_checkout_link(self):
        def handler(request):
            self.assertEqual(str(request.url), "https://api-sandbox.asaas.com/v3/checkouts")
            self.assertEqual(request.headers["access_token"], "test-key")
            self.assertEqual(request.method, "POST")
            return httpx.Response(200, json={"id": CHECKOUT_ID, "status": "ACTIVE"})
        client = AsaasClient(AsaasConfig("test-key"), transport=httpx.MockTransport(handler))
        result = await client.create_checkout(quote())
        self.assertEqual(result.id, CHECKOUT_ID)
        self.assertEqual(result.url, f"https://sandbox.asaas.com/checkoutSession/show?id={CHECKOUT_ID}")

    async def test_ambiguous_response_is_not_retried(self):
        for response in [httpx.Response(502), httpx.Response(200, text="invalid"),
                         httpx.Response(201, json={}), httpx.Response(200, json={"id": "bad"})]:
            calls = []
            def handler(request):
                calls.append(request)
                return response
            client = AsaasClient(AsaasConfig("key"), transport=httpx.MockTransport(handler))
            with self.subTest(status=response.status_code), self.assertRaises(AsaasUncertainError):
                await client.create_checkout(quote())
            self.assertEqual(len(calls), 1)

    async def test_network_timeout_is_uncertain(self):
        def handler(request):
            raise httpx.ReadTimeout("provider-secret", request=request)
        client = AsaasClient(AsaasConfig("key"), transport=httpx.MockTransport(handler))
        with self.assertRaises(AsaasUncertainError) as caught:
            await client.create_checkout(quote())
        self.assertNotIn("provider-secret", str(caught.exception))

    async def test_rejection_does_not_expose_body(self):
        client = AsaasClient(AsaasConfig("key"), transport=httpx.MockTransport(
            lambda request: httpx.Response(401, json={"message": "sensitive-customer-data"})))
        with self.assertRaises(AsaasError) as caught:
            await client.create_checkout(quote())
        self.assertNotIn("sensitive-customer-data", str(caught.exception))


class WebhookTests(unittest.TestCase):
    def event(self, event="CHECKOUT_PAID", **overrides):
        payload = {"id": "evt-1", "event": event, "checkout": {"id": CHECKOUT_ID}}
        payload.update(overrides)
        return authenticated_checkout_event(payload, received_token=WEBHOOK_TOKEN,
                                            expected_token=WEBHOOK_TOKEN)

    def test_paid_event_keeps_ids_for_durable_deduplication(self):
        event = self.event(extra_field="ignored")
        self.assertEqual((event.event_id, event.checkout_id, event.status),
                         ("evt-1", CHECKOUT_ID, "paid"))

    def test_only_paid_checkout_confirms_payment(self):
        for name, status in [("CHECKOUT_CREATED", "pending"), ("CHECKOUT_CANCELED", "canceled"),
                             ("CHECKOUT_EXPIRED", "expired")]:
            self.assertEqual(self.event(name).status, status)
        self.assertIsNone(self.event("PAYMENT_CREATED"))

    def test_bad_token_and_missing_identifiers_are_rejected(self):
        with self.assertRaises(PermissionError):
            authenticated_checkout_event({}, received_token="wrong", expected_token=WEBHOOK_TOKEN)
        with self.assertRaises(ValueError):
            authenticated_checkout_event({}, received_token="short", expected_token="short")
        for overrides in [{"id": ""}, {"checkout": {}}, {"checkout": {"id": "bad"}}]:
            with self.subTest(overrides=overrides), self.assertRaises(ValueError):
                self.event(**overrides)


if __name__ == "__main__":
    unittest.main()
