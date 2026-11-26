import os

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from rest_framework.test import APIClient


class LocalTimeServiceTest(TestCase):
    def test_time_endpoint_requires_authentication(self):
        response = APIClient().get("/api/v1/time")
        self.assertIn(response.status_code, {401, 403})

    @override_settings(NODE_ID="edge-mobile-01")
    def test_authenticated_time_contract_is_explicit(self):
        user = get_user_model().objects.create_user(username="time-user", password="secret")
        client = APIClient()
        client.force_authenticate(user=user)
        with self.settings(NODE_ID="edge-mobile-01"):
            with self.subTest(source="unsynced"):
                os.environ.pop("FIELDNODE_TIME_SOURCE", None)
                response = client.get("/api/v1/time")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["contract_version"], "time.v1")
        self.assertEqual(response.data["node_id"], "edge-mobile-01")
        self.assertEqual(response.data["time_source"], "unsynced")
        self.assertIsNone(response.data["clock_skew_ms"])
