"""Integration probes on fresh local resources only. Never uses a provider transport."""

import time
from unittest.mock import patch
import unittest

from fastapi.testclient import TestClient
from repository_api.main import app
from repository_api.dependencies import current
from repository_api.routers.discovery import catalog
from repository_api.db import User
from repository_api import doi


class Publication(unittest.TestCase):
    @classmethod
    def tearDownClass(cls):
        catalog.database.client.close()

    def setUp(self):
        self.assertEqual(doi.MODE, "mock")
        self.client = TestClient(app)
        self.addCleanup(self.client.close)
        self.addCleanup(app.dependency_overrides.clear)
        self.login("asdf")
        result = self.client.post("/api/resources", json={"name": "Publication test"})
        self.assertEqual(result.status_code, 202)
        self.pk = result.json()["id"]
        self.path = "/api/resources/" + self.pk
        for _ in range(60):
            if self.client.get(self.path + "/metadata").status_code == 200:
                break
            time.sleep(0.25)
        else:
            self.fail("No canonical record")

    def login(self, name):
        app.dependency_overrides[current] = lambda: User.objects.get(username=name)

    def test_unconfirmed(self):
        with patch.object(doi, "deposit", side_effect=doi.DepositError) as send:
            self.login("bob")
            self.assertEqual(self.client.post(self.path + "/publish").status_code, 403)
            send.assert_not_called()
            self.login("asdf")
            self.assertEqual(self.client.post(self.path + "/publish").status_code, 502)
            self.assertEqual(self.client.post(self.path + "/publish").status_code, 409)
            send.assert_called_once()
            self.assertEqual(
                self.client.put(
                    self.path + "/files/demo.txt",
                    content=b"demo",
                    headers={"Content-Type": "application/octet-stream"},
                ).status_code,
                403,
            )
            self.login("visitor")
            self.assertEqual(self.client.get(self.path + "/metadata").status_code, 403)

    def test_active_membership(self):
        from hs_access_control.models import GroupAccess, UserGroupPrivilege
        from django.contrib.auth.models import Group

        # Isolated membership fixture, never change existing groups.
        group = Group.objects.create(name="probe-" + self.pk)
        self.addCleanup(group.delete)
        state = GroupAccess.objects.create(group=group)
        owner = User.objects.get(username="asdf")
        for name in ("asdf", "bob"):
            UserGroupPrivilege.objects.create(
                group=group, user=User.objects.get(username=name), grantor=owner
            )
        result = self.client.post(
            f"/api/resources/{self.pk}/share/view/group/{group.pk}/"
        )
        self.assertEqual(result.status_code, 204)
        self.login("bob")
        self.assertEqual(self.client.get(self.path + "/metadata").status_code, 200)
        state.active = False
        state.save()
        self.assertEqual(self.client.get(self.path + "/metadata").status_code, 403)


if __name__ == "__main__":
    unittest.main()
