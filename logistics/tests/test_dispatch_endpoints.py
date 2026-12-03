import json
from datetime import timedelta

from django.db import connection
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from logistics.missions.dispatch import issue_mission_offer
from logistics.operations.models import LogisticsOperationsMembership
from logistics.tests.test_dispatch import MissionDispatchFixture


@override_settings(
    LOGISTICS_COURIER_ELIGIBILITY_PROVIDER="logistics.tests.test_dispatch.FakeEligibilityProvider"
)
class DispatchEndpointTests(TestCase):
    def setUp(self):
        self.fixture = MissionDispatchFixture()
        self.dispatch_user = User.objects.create_user(mobile="+989121234501", password="pw")
        LogisticsOperationsMembership.objects.create(
            user=self.dispatch_user,
            role=LogisticsOperationsMembership.Role.DISPATCH_OPERATOR,
            is_active=True,
        )
        self.courier = User.objects.create_user(mobile="+989121234502", password="pw")

    def test_offer_create_requires_dispatch_permission(self):
        mission, _, _ = self.fixture.make_mission(101)
        self.client.force_login(self.courier)
        response = self.client.post(
            reverse("logistics:mission_offer_create"),
            data=json.dumps({
                "mission_reference": str(mission.reference),
                "courier_principal_ref": str(self.courier.pk),
                "idempotency_key": "endpoint-offer-denied",
                "expires_at": (timezone.now() + timedelta(minutes=10)).isoformat(),
            }),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 403)

    def test_dispatch_operator_can_issue_offer_through_endpoint(self):
        mission, manifest, _ = self.fixture.make_mission(102)
        self.client.force_login(self.dispatch_user)
        response = self.client.post(
            reverse("logistics:mission_offer_create"),
            data=json.dumps({
                "mission_reference": str(mission.reference),
                "courier_principal_ref": str(self.courier.pk),
                "idempotency_key": "endpoint-offer-102",
                "expires_at": (timezone.now() + timedelta(minutes=10)).isoformat(),
            }),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 201)
        payload = response.json()
        self.assertEqual(payload["mission_reference"], str(mission.reference))
        self.assertEqual(payload["manifest_revision_reference"], str(manifest.reference))
        self.assertEqual(payload["courier_principal_ref"], str(self.courier.pk))

    def test_offer_create_fails_closed_when_eligibility_source_is_not_configured(self):
        mission, _, _ = self.fixture.make_mission(103)
        self.client.force_login(self.dispatch_user)
        with override_settings(LOGISTICS_COURIER_ELIGIBILITY_PROVIDER=""):
            response = self.client.post(
                reverse("logistics:mission_offer_create"),
                data=json.dumps({
                    "mission_reference": str(mission.reference),
                    "courier_principal_ref": str(self.courier.pk),
                    "idempotency_key": "endpoint-offer-103",
                    "expires_at": (timezone.now() + timedelta(minutes=10)).isoformat(),
                }),
                content_type="application/json",
            )
        self.assertEqual(response.status_code, 503)

    def test_only_offered_authenticated_courier_can_accept(self):
        mission, _, _ = self.fixture.make_mission(104)
        offer, _ = issue_mission_offer(
            mission_reference=mission.reference,
            courier_principal_ref=str(self.courier.pk),
            idempotency_key="endpoint-offer-104",
            expires_at=timezone.now() + timedelta(minutes=10),
            eligibility_provider=__import__(
                "logistics.tests.test_dispatch", fromlist=["FakeEligibilityProvider"]
            ).FakeEligibilityProvider(),
        )
        self.client.force_login(self.dispatch_user)
        response = self.client.post(
            reverse("logistics:mission_offer_accept", kwargs={"offer_reference": offer.reference}),
            data=json.dumps({"idempotency_key": "endpoint-accept-104"}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)

        self.client.force_login(self.courier)
        response = self.client.post(
            reverse("logistics:mission_offer_accept", kwargs={"offer_reference": offer.reference}),
            data=json.dumps({"idempotency_key": "endpoint-accept-104"}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["courier_principal_ref"], str(self.courier.pk))

    def test_acceptance_replay_is_idempotent_through_endpoint(self):
        mission, _, _ = self.fixture.make_mission(105)
        offer, _ = issue_mission_offer(
            mission_reference=mission.reference,
            courier_principal_ref=str(self.courier.pk),
            idempotency_key="endpoint-offer-105",
            expires_at=timezone.now() + timedelta(minutes=10),
            eligibility_provider=__import__(
                "logistics.tests.test_dispatch", fromlist=["FakeEligibilityProvider"]
            ).FakeEligibilityProvider(),
        )
        self.client.force_login(self.courier)
        url = reverse("logistics:mission_offer_accept", kwargs={"offer_reference": offer.reference})
        body = json.dumps({"idempotency_key": "endpoint-accept-105"})
        first = self.client.post(url, data=body, content_type="application/json")
        replay = self.client.post(url, data=body, content_type="application/json")
        self.assertEqual(first.status_code, 201)
        self.assertEqual(replay.status_code, 200)
        self.assertEqual(first.json()["reference"], replay.json()["reference"])


    def test_offer_create_requires_authentication(self):
        mission, _, _ = self.fixture.make_mission(106)
        response = self.client.post(
            reverse("logistics:mission_offer_create"),
            data=json.dumps({
                "mission_reference": str(mission.reference),
                "courier_principal_ref": str(self.courier.pk),
                "idempotency_key": "endpoint-offer-106",
                "expires_at": (timezone.now() + timedelta(minutes=10)).isoformat(),
            }),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 401)

    def test_offer_create_rejects_malformed_json(self):
        self.client.force_login(self.dispatch_user)
        response = self.client.post(
            reverse("logistics:mission_offer_create"),
            data="{not-json",
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("valid JSON", response.json()["error"])

    def test_acceptance_ignores_caller_supplied_courier_identity(self):
        mission, _, _ = self.fixture.make_mission(107)
        offer, _ = issue_mission_offer(
            mission_reference=mission.reference,
            courier_principal_ref=str(self.courier.pk),
            idempotency_key="endpoint-offer-107",
            expires_at=timezone.now() + timedelta(minutes=10),
            eligibility_provider=__import__(
                "logistics.tests.test_dispatch", fromlist=["FakeEligibilityProvider"]
            ).FakeEligibilityProvider(),
        )
        self.client.force_login(self.courier)
        response = self.client.post(
            reverse("logistics:mission_offer_accept", kwargs={"offer_reference": offer.reference}),
            data=json.dumps({
                "idempotency_key": "endpoint-accept-107",
                "courier_principal_ref": str(self.dispatch_user.pk),
            }),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["courier_principal_ref"], str(self.courier.pk))


    def test_courier_offer_discovery_requires_authentication(self):
        response = self.client.get(reverse("logistics:mission_offer_create"))
        self.assertEqual(response.status_code, 401)

    def test_courier_offer_discovery_returns_only_active_offers_for_authenticated_courier(self):
        own_mission, own_manifest, _ = self.fixture.make_mission(108)
        other_mission, _, _ = self.fixture.make_mission(109)
        own_offer, _ = issue_mission_offer(
            mission_reference=own_mission.reference,
            courier_principal_ref=str(self.courier.pk),
            idempotency_key="endpoint-offer-108",
            expires_at=timezone.now() + timedelta(minutes=10),
            eligibility_provider=__import__(
                "logistics.tests.test_dispatch", fromlist=["FakeEligibilityProvider"]
            ).FakeEligibilityProvider(),
        )
        issue_mission_offer(
            mission_reference=other_mission.reference,
            courier_principal_ref=str(self.dispatch_user.pk),
            idempotency_key="endpoint-offer-109",
            expires_at=timezone.now() + timedelta(minutes=10),
            eligibility_provider=__import__(
                "logistics.tests.test_dispatch", fromlist=["FakeEligibilityProvider"]
            ).FakeEligibilityProvider(),
        )
        expired_mission, _, _ = self.fixture.make_mission(110)
        expired_offer, _ = issue_mission_offer(
            mission_reference=expired_mission.reference,
            courier_principal_ref=str(self.courier.pk),
            idempotency_key="endpoint-offer-110",
            expires_at=timezone.now() + timedelta(minutes=1),
            eligibility_provider=__import__(
                "logistics.tests.test_dispatch", fromlist=["FakeEligibilityProvider"]
            ).FakeEligibilityProvider(),
        )
        expired_offer.expires_at = timezone.now() - timedelta(seconds=1)
        with connection.cursor() as cursor:
            cursor.execute(
                "UPDATE logistics_missionoffer SET expires_at = %s WHERE id = %s",
                [expired_offer.expires_at, expired_offer.pk],
            )

        self.client.force_login(self.courier)
        response = self.client.get(reverse("logistics:mission_offer_create"))
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(len(payload["offers"]), 1)
        discovered = payload["offers"][0]
        self.assertEqual(discovered["reference"], str(own_offer.reference))
        self.assertEqual(discovered["mission_reference"], str(own_mission.reference))
        self.assertEqual(discovered["manifest_revision_reference"], str(own_manifest.reference))
        self.assertEqual(discovered["status"], "ISSUED")
        self.assertEqual(discovered["shipment_count"], 1)
        self.assertNotIn("eligibility_snapshot", discovered)
        self.assertNotIn("eligibility_sha256", discovered)

    def test_courier_offer_discovery_excludes_accepted_offer(self):
        mission, _, _ = self.fixture.make_mission(111)
        offer, _ = issue_mission_offer(
            mission_reference=mission.reference,
            courier_principal_ref=str(self.courier.pk),
            idempotency_key="endpoint-offer-111",
            expires_at=timezone.now() + timedelta(minutes=10),
            eligibility_provider=__import__(
                "logistics.tests.test_dispatch", fromlist=["FakeEligibilityProvider"]
            ).FakeEligibilityProvider(),
        )
        self.client.force_login(self.courier)
        accept_url = reverse("logistics:mission_offer_accept", kwargs={"offer_reference": offer.reference})
        accepted = self.client.post(
            accept_url,
            data=json.dumps({"idempotency_key": "endpoint-accept-111"}),
            content_type="application/json",
        )
        self.assertEqual(accepted.status_code, 201)

        response = self.client.get(reverse("logistics:mission_offer_create"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["offers"], [])
