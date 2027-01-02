import sqlite3
import unittest
from pathlib import Path
from staff_membership_store import SCHEMA as MEMBERSHIP_SCHEMA

IDENTITY_MIGRATION = Path(__file__).with_name("migrations") / "2026-12-10_staff_identity.sql"
MAPPING_MIGRATION = Path(__file__).with_name("migrations") / "2027-01-02_staff_identity_venue_mapping.sql"
NOW = "2027-01-02T00:00:00+00:00"

class StaffIdentityVenueMappingTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.execute("PRAGMA foreign_keys = ON")
        self.db.executescript(MEMBERSHIP_SCHEMA)
        self.db.executescript(IDENTITY_MIGRATION.read_text(encoding="utf-8"))
        self.db.executescript(MAPPING_MIGRATION.read_text(encoding="utf-8"))
        self.add_staff_member("member-a", "venue-a")
        self.add_membership("identity-a", "venue-a", "business-a")

    def tearDown(self):
        self.db.close()

    def add_staff_member(self, member_id, venue_id):
        self.db.execute("INSERT INTO staff_member VALUES (?,?,?,?,?,?)",
            (member_id, venue_id, "Fictional worker", "active", NOW, NOW))

    def add_membership(self, identity_id, venue_id, business_id="business-a"):
        self.db.execute("""INSERT INTO staff_venue_memberships
            (membership_id,business_id,venue_id,staff_identity_id,state,revision,created_at,updated_at)
            VALUES (?,?,?,?, 'active',1,?,?)""",
            (f"membership-{identity_id}", business_id, venue_id, identity_id, NOW, NOW))

    def link(self, mapping_id="map-a", business_id="business-a", venue_id="venue-a",
             identity_id="identity-a", member_id="member-a", reason="MANAGER_VERIFIED"):
        self.db.execute("""INSERT INTO staff_identity_venue_member_map
            (mapping_id,business_id,venue_id,staff_identity_id,staff_member_id,
             created_at_utc,created_by_actor_id,reason_code) VALUES (?,?,?,?,?,?,?,?)""",
            (mapping_id,business_id,venue_id,identity_id,member_id,NOW,"manager-fictional",reason))

    def audit_link(self, mapping_id="map-a", business_id="business-a", venue_id="venue-a",
                   identity_id="identity-a", member_id="member-a", reason="MANAGER_VERIFIED"):
        self.db.execute("""INSERT INTO staff_identity_venue_member_map_audit
            (event_id,mapping_id,business_id,venue_id,staff_identity_id,staff_member_id,
             action,actor_id,occurred_at_utc,reason_code)
            VALUES (?,?,?,?,?,?,'LINKED',?,?,?)""",
            ("map-event-a",mapping_id,business_id,venue_id,identity_id,member_id,
             "manager-fictional",NOW,reason))

    def test_explicit_mapping_and_provenance_are_persisted(self):
        self.link()
        self.audit_link()
        row=self.db.execute("""SELECT m.business_id,m.venue_id,m.staff_identity_id,m.staff_member_id,
            a.actor_id,a.reason_code FROM staff_identity_venue_member_map m
            JOIN staff_identity_venue_member_map_audit a USING(mapping_id)""").fetchone()
        self.assertEqual(row,("business-a","venue-a","identity-a","member-a","manager-fictional","MANAGER_VERIFIED"))

    def test_mapping_requires_existing_membership_and_same_venue_member(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.link(identity_id="identity-missing")
        self.add_staff_member("member-b","venue-b")
        with self.assertRaises(sqlite3.IntegrityError):
            self.link(member_id="member-b")

    def test_business_scope_must_match_existing_membership(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.link(business_id="business-other")

    def test_one_identity_and_one_legacy_member_can_be_linked_per_venue(self):
        self.link()
        self.add_staff_member("member-c","venue-a")
        with self.assertRaises(sqlite3.IntegrityError):
            self.link(mapping_id="map-b",member_id="member-c")
        self.add_membership("identity-b","venue-a")
        with self.assertRaises(sqlite3.IntegrityError):
            self.link(mapping_id="map-c",identity_id="identity-b")

    def test_mapping_and_provenance_are_immutable(self):
        self.link()
        self.audit_link()
        with self.assertRaisesRegex(sqlite3.IntegrityError,"immutable"):
            self.db.execute("UPDATE staff_identity_venue_member_map SET staff_member_id='other' WHERE mapping_id='map-a'")
        with self.assertRaisesRegex(sqlite3.IntegrityError,"retained"):
            self.db.execute("DELETE FROM staff_identity_venue_member_map WHERE mapping_id='map-a'")
        with self.assertRaisesRegex(sqlite3.IntegrityError,"append-only"):
            self.db.execute("UPDATE staff_identity_venue_member_map_audit SET actor_id='other' WHERE event_id='map-event-a'")
        with self.assertRaisesRegex(sqlite3.IntegrityError,"append-only"):
            self.db.execute("DELETE FROM staff_identity_venue_member_map_audit WHERE event_id='map-event-a'")

    def test_mapping_audit_must_match_the_explicit_link(self):
        self.link()
        with self.assertRaisesRegex(sqlite3.IntegrityError,"scope mismatch"):
            self.audit_link(member_id="different-member")

if __name__ == "__main__":
    unittest.main()
