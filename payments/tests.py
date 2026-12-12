import base64
import hashlib
import hmac

from django.test import SimpleTestCase, override_settings
from rest_framework.test import APIRequestFactory

from .views import CashfreeWebhookAPIView


@override_settings(CASHFREE_CLIENT_SECRET="test-cashfree-secret")
class CashfreeWebhookSignatureTests(SimpleTestCase):
    def setUp(self):
        self.factory = APIRequestFactory()
        self.view = CashfreeWebhookAPIView.as_view()
        self.timestamp = "1735689600"
        self.payload = b'{"type":"UNRELATED_EVENT"}'

    def make_signature(self, signed_data):
        return base64.b64encode(
            hmac.new(
                b"test-cashfree-secret",
                signed_data,
                hashlib.sha256,
            ).digest()
        ).decode()

    def post_webhook(self, signature=None, timestamp=None):
        headers = {}
        if signature is not None:
            headers["HTTP_X_WEBHOOK_SIGNATURE"] = signature
        if timestamp is not None:
            headers["HTTP_X_WEBHOOK_TIMESTAMP"] = timestamp

        request = self.factory.post(
            "/api/payments/webhook/",
            data=self.payload,
            content_type="application/json",
            **headers,
        )
        return self.view(request)

    def test_accepts_timestamp_and_raw_body_signature(self):
        signature = self.make_signature(self.timestamp.encode() + self.payload)

        response = self.post_webhook(signature, self.timestamp)

        self.assertEqual(response.status_code, 200)

    def test_rejects_signature_without_timestamp(self):
        signature = self.make_signature(self.payload)

        response = self.post_webhook(signature)

        self.assertEqual(response.status_code, 400)

    def test_rejects_signature_that_does_not_include_timestamp(self):
        signature = self.make_signature(self.payload)

        response = self.post_webhook(signature, self.timestamp)

        self.assertEqual(response.status_code, 400)
