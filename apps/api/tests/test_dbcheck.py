import unittest

from app.dbcheck import check_policy, REQUIRED_TABLE_PRIVILEGES


class RuntimePrivilegePolicyTests(unittest.TestCase):
    def setUp(self):
        self.role = "network_sentinel_runtime"
        self.flags = dict(superuser=False, create_role=False, create_db=False,
                          replication=False, bypass_rls=False, migration_membership=False,
                          schema_usage=True, schema_create=False, database_create=False)
        self.table_rights = {name: set(rights) for name, rights in REQUIRED_TABLE_PRIVILEGES.items()}
        # Existing defaults grant INSERT on sensors; policy allows it until a
        # reviewed migration tightens the grant.
        self.table_rights["sensors"].add("INSERT")
        self.sequence_usage = {"security_events_id_seq": True, "user_accounts_id_seq": True}

    def check(self):
        return check_policy(self.role, self.flags, self.table_rights, self.sequence_usage)

    def test_least_privilege_passes(self):
        self.assertEqual(self.check(), [])

    def test_privileged_role_rejected(self):
        self.role = "postgres"
        self.flags["superuser"] = True
        self.flags["schema_create"] = True
        failures = self.check()
        self.assertTrue(any("role identity" in f for f in failures))
        self.assertTrue(any("superuser" in f for f in failures))
        self.assertTrue(any("schema_create" in f for f in failures))

    def test_missing_permissions_rejected(self):
        self.table_rights["security_events"].remove("INSERT")
        self.sequence_usage["security_events_id_seq"] = False
        self.assertIn("security_events missing INSERT", self.check())
        self.assertIn("security_events_id_seq missing USAGE", self.check())

    def test_dangerous_permissions_rejected(self):
        self.table_rights["security_events"].update(("DELETE", "TRUNCATE"))
        self.flags["migration_membership"] = True
        failures = self.check()
        self.assertIn("security_events unexpectedly allows DELETE", failures)
        self.assertIn("security_events unexpectedly allows TRUNCATE", failures)
        self.assertTrue(any("migration_membership" in f for f in failures))
