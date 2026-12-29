"""Test the default zone, retry semantics and namespace without contacting a source."""

from unittest import TestCase
from unittest.mock import patch
from uuid import uuid4

import settings


class Placement(TestCase):
    def test_local_retry_and_routing(self):
        nonce = uuid4().hex
        with patch.object(settings, "beta", False):
            rid = settings.local_id("river", nonce)
            self.assertEqual(settings.owner_for(rid), "river")
            self.assertEqual(settings.zone_for(rid), "drafts")
            self.assertEqual(rid, settings.local_id("river", nonce))
            self.assertNotEqual(
                settings.local_guid(rid),
                settings.local_guid(settings.local_id("ciroh", nonce)),
            )
            self.assertEqual(
                settings.zone_for(settings.zones["river"]["resource"]), "river"
            )
            with patch.object(settings, "default_zone", "other"):
                self.assertEqual(settings.zone_for(rid), "drafts")
            self.assertIsNone(settings.owner_for(rid.replace(".drafts.", ".beta.")))
            self.assertIsNone(settings.owner_for(rid.replace(".river.", ".overlay.")))
            with self.assertRaises(ValueError):
                settings.local_id("river", "../remote")

    def test_source_is_not_a_creation_zone(self):
        with (
            patch.object(settings, "beta", True),
            patch.object(settings, "beta_rid", ""),
        ):
            self.assertEqual(settings.zone_for("c" * 32), "overlay")
            rid = settings.local_id("overlay", uuid4().hex)
            self.assertEqual(settings.zone_for(rid), "drafts")
            self.assertEqual(settings.owner_for(rid), "overlay")
            self.assertIsNone(settings.owner_for(rid.replace(".overlay.", ".river.")))
            self.assertNotEqual(settings.zones["drafts"]["bucket_name"], settings.META)
