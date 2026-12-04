from datetime import timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from api_tcc.models import LinkSample, Machine, Membership, Organization


class LinkSampleApiTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("operator", password="test-password")
        self.org = Organization.objects.create(nome="Org A")
        Membership.objects.create(user=self.user, organization=self.org, role="admin")
        self.machine = Machine.objects.create(external_code="M-001", organization=self.org)
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    def test_list_is_tenant_scoped_and_keeps_missing_values_null(self):
        LinkSample.objects.create(
            organization=self.org, machine=self.machine, device_id="M-001",
            link_type="wifi", link_id="primary", observed_status="ACTIVE",
            observed_at=timezone.now(), last_contact_at=timezone.now(),
            measurement_source="gateway", measurement_status="MEASURED", sample_id="sample-1",
        )
        response = self.client.get("/api/v1/links/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["results"][0]["latency_ms"], None)
        self.assertEqual(response.json()["results"][0]["observed_status"], "ACTIVE")

    def test_old_observation_is_stale_not_inactive(self):
        LinkSample.objects.create(
            organization=self.org, machine=self.machine, device_id="M-001",
            link_type="wifi", link_id="primary", observed_status="ACTIVE",
            observed_at=timezone.now() - timedelta(minutes=6),
            measurement_source="gateway", measurement_status="MEASURED", sample_id="sample-2",
        )
        item = self.client.get("/api/v1/links/").json()["results"][0]
        self.assertEqual(item["observed_status"], "STALE")

    def test_duplicate_sample_id_is_rejected(self):
        body = {
            "machine_id": "M-001", "device_id": "M-001", "link_type": "wifi",
            "link_id": "primary", "observed_at": timezone.now().isoformat(),
            "measurement_source": "gateway", "measurement_status": "MEASURED", "sample_id": "sample-3",
        }
        self.assertEqual(self.client.post("/api/v1/links/", body, format="json").status_code, 201)
        self.assertEqual(self.client.post("/api/v1/links/", body, format="json").status_code, 409)
