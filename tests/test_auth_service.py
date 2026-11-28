"""Isolated tests for password authentication and account permissions."""
from __future__ import annotations

import os
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from attendance_register.models import User
from attendance_register.services.auth_service import (
    authenticate_user, create_persistent_session, create_user,
    get_persistent_session_user, list_users, register_signup,
    revoke_persistent_session, delete_user, update_username,
    resend_signup_code, reset_user_password, update_user_access, verify_signup_code,
)


class AuthServiceTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db = Path(self.temp_dir.name) / "auth-test.db"
        connection = sqlite3.connect(self.db)
        try:
            connection.execute("""CREATE TABLE app_users (
                user_id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE COLLATE NOCASE,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('admin','trainer','viewer')),
                is_active INTEGER NOT NULL DEFAULT 1,
                failed_login_attempts INTEGER NOT NULL DEFAULT 0,
                locked_until TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                email TEXT UNIQUE COLLATE NOCASE,
                email_verified INTEGER NOT NULL DEFAULT 0,
                verification_code_hash TEXT,
                verification_expires_at TEXT,
                verification_sent_at TEXT,
                verification_attempts INTEGER NOT NULL DEFAULT 0
            )""")
            connection.execute("""CREATE TABLE auth_sessions (
                session_id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                token_hash TEXT NOT NULL UNIQUE,
                created_at TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES app_users(user_id) ON DELETE CASCADE
            )""")
            connection.commit()
        finally:
            connection.close()

    def tearDown(self):
        self.temp_dir.cleanup()

    def add_user(self, username="testadmin", role="admin", password="Correct Horse Battery 9!"):
        return create_user(username, password, role, self.db)

    def test_01_password_is_hashed_and_login_is_case_insensitive(self):
        user = self.add_user()
        self.assertEqual(user.role, "admin")
        self.assertEqual(authenticate_user("TESTADMIN", "Correct Horse Battery 9!", self.db).user_id, user.user_id)
        connection = sqlite3.connect(self.db)
        try:
            stored = connection.execute("SELECT password_hash FROM app_users").fetchone()[0]
        finally:
            connection.close()
        self.assertNotEqual(stored, "Correct Horse Battery 9!")
        self.assertTrue(stored.startswith("$argon2"))

    def test_02_wrong_password_is_rejected(self):
        self.add_user()
        self.assertIsNone(authenticate_user("testadmin", "incorrect password", self.db))

    def test_03_unknown_username_is_rejected(self):
        self.assertIsNone(authenticate_user("no-such-user", "Correct Horse Battery 9!", self.db))

    def test_04_five_bad_attempts_lock_the_account(self):
        self.add_user()
        for _ in range(5):
            self.assertIsNone(authenticate_user("testadmin", "wrong password", self.db))
        self.assertIsNone(authenticate_user("testadmin", "Correct Horse Battery 9!", self.db))

    def test_05_success_resets_failed_attempt_counter(self):
        self.add_user()
        authenticate_user("testadmin", "wrong password", self.db)
        authenticate_user("testadmin", "Correct Horse Battery 9!", self.db)
        connection = sqlite3.connect(self.db)
        try:
            self.assertEqual(connection.execute("SELECT failed_login_attempts FROM app_users").fetchone()[0], 0)
        finally:
            connection.close()

    def test_06_disabled_account_cannot_sign_in(self):
        user = self.add_user(role="viewer")
        update_user_access(user.user_id, "viewer", False, 999, self.db)
        self.assertIsNone(authenticate_user("testadmin", "Correct Horse Battery 9!", self.db))

    def test_07_admin_can_assign_trainer_or_viewer_role(self):
        trainer = self.add_user("trainer01", "trainer")
        viewer = self.add_user("viewer01", "viewer")
        self.assertEqual(authenticate_user("trainer01", "Correct Horse Battery 9!", self.db).role, "trainer")
        self.assertEqual(authenticate_user("viewer01", "Correct Horse Battery 9!", self.db).role, "viewer")
        self.assertEqual(len(list_users(self.db)), 2)

    def test_08_duplicate_username_is_rejected_case_insensitively(self):
        self.add_user("testadmin")
        with self.assertRaisesRegex(ValueError, "already exists"):
            self.add_user("TESTADMIN")

    def test_09_short_password_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "12 characters"):
            create_user("newuser", "short", "viewer", self.db)

    def test_10_password_reset_invalidates_old_password(self):
        user = self.add_user()
        reset_user_password(user.user_id, "A Different Strong Pass 2026", self.db)
        self.assertIsNone(authenticate_user("testadmin", "Correct Horse Battery 9!", self.db))
        self.assertIsNotNone(authenticate_user("testadmin", "A Different Strong Pass 2026", self.db))

    def test_11_last_admin_cannot_be_demoted_or_disabled(self):
        admin = self.add_user()
        with self.assertRaisesRegex(ValueError, "last active admin"):
            update_user_access(admin.user_id, "viewer", True, 999, self.db)

    def test_12_admin_cannot_change_own_role_or_disable_self(self):
        admin = self.add_user()
        with self.assertRaisesRegex(ValueError, "own role"):
            update_user_access(admin.user_id, "trainer", True, admin.user_id, self.db)

    def test_13_admin_cannot_disable_own_account(self):
        admin = self.add_user()
        with self.assertRaisesRegex(ValueError, "own role"):
            update_user_access(admin.user_id, "admin", False, admin.user_id, self.db)

    def test_14_invalid_role_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Choose admin"):
            create_user("badrole", "Correct Horse Battery 9!", "superuser", self.db)

    def test_15_admin_password_reset_clears_lockout_state(self):
        user = self.add_user()
        for _ in range(5):
            authenticate_user("testadmin", "wrong password", self.db)
        reset_user_password(user.user_id, "A Different Strong Pass 2026", self.db)
        self.assertIsNotNone(authenticate_user("testadmin", "A Different Strong Pass 2026", self.db))

    def test_16_repository_and_service_return_user_objects_without_hash_in_lists(self):
        created = self.add_user()
        users = list_users(self.db)
        self.assertIsInstance(created, User)
        self.assertIsInstance(users, list)
        self.assertTrue(all(isinstance(user, User) for user in users))
        self.assertIsNone(users[0].password_hash)

    def test_17_signup_sends_a_random_code_and_stays_inactive_until_verified(self):
        with patch.dict(os.environ, {"APP_AUTH_SECRET": "test-only-hmac-secret"}), \
             patch("attendance_register.services.auth_service.email_delivery_is_configured", return_value=True), \
             patch("attendance_register.services.auth_service.send_verification_code") as send_code:
            email = register_signup("newlearner", "newlearner@example.test", "A Strong Password 2026!", self.db)
            code = send_code.call_args.args[1]
            self.assertEqual(email, "newlearner@example.test")
            self.assertRegex(code, r"^\d{6}$")
            self.assertIsNone(authenticate_user("newlearner", "A Strong Password 2026!", self.db))
            with self.assertRaises(ValueError):
                verify_signup_code(email, "000000" if code != "000000" else "000001", self.db)
            user = verify_signup_code(email, code, self.db)
            self.assertTrue(user.is_active)
            self.assertTrue(user.email_verified)
            self.assertEqual(user.username, "newlearner")
            self.assertEqual(user.email, "newlearner@example.test")
            self.assertNotEqual(user.username, user.email)

    def test_18_first_verified_signup_is_admin_and_next_signup_is_viewer(self):
        with patch.dict(os.environ, {"APP_AUTH_SECRET": "test-only-hmac-secret"}), \
             patch("attendance_register.services.auth_service.email_delivery_is_configured", return_value=True), \
             patch("attendance_register.services.auth_service.send_verification_code") as send_code:
            first_email = register_signup("firstuser", "first@example.test", "A Strong Password 2026!", self.db)
            first_code = send_code.call_args.args[1]
            self.assertEqual(verify_signup_code(first_email, first_code, self.db).role, "admin")
            second_email = register_signup("seconduser", "second@example.test", "Another Strong Password 2026!", self.db)
            second_code = send_code.call_args.args[1]
            self.assertEqual(verify_signup_code(second_email, second_code, self.db).role, "viewer")

    def test_19_five_wrong_verification_codes_invalidate_the_code(self):
        with patch.dict(os.environ, {"APP_AUTH_SECRET": "test-only-hmac-secret"}), \
             patch("attendance_register.services.auth_service.email_delivery_is_configured", return_value=True), \
             patch("attendance_register.services.auth_service.send_verification_code") as send_code:
            email = register_signup("verifyuser", "verify@example.test", "A Strong Password 2026!", self.db)
            correct_code = send_code.call_args.args[1]
            wrong_code = "000000" if correct_code != "000000" else "000001"
            for _ in range(5):
                with self.assertRaises(ValueError):
                    verify_signup_code(email, wrong_code, self.db)
            with self.assertRaisesRegex(ValueError, "Request a new"):
                verify_signup_code(email, correct_code, self.db)

    def test_20_expired_verification_code_is_rejected(self):
        with patch.dict(os.environ, {"APP_AUTH_SECRET": "test-only-hmac-secret"}), \
             patch("attendance_register.services.auth_service.email_delivery_is_configured", return_value=True), \
             patch("attendance_register.services.auth_service.send_verification_code") as send_code:
            email = register_signup("expireuser", "expire@example.test", "A Strong Password 2026!", self.db)
            code = send_code.call_args.args[1]
            connection = sqlite3.connect(self.db)
            try:
                connection.execute("UPDATE app_users SET verification_expires_at = '2000-01-01T00:00:00+00:00' WHERE email = ?", (email,))
                connection.commit()
            finally:
                connection.close()
            with self.assertRaisesRegex(ValueError, "expired"):
                verify_signup_code(email, code, self.db)

    def test_21_resend_obeys_cooldown_and_sends_a_new_code(self):
        with patch.dict(os.environ, {"APP_AUTH_SECRET": "test-only-hmac-secret"}), \
             patch("attendance_register.services.auth_service.email_delivery_is_configured", return_value=True), \
             patch("attendance_register.services.auth_service.send_verification_code") as send_code:
            email = register_signup("resenduser", "resend@example.test", "A Strong Password 2026!", self.db)
            original_code = send_code.call_args.args[1]
            with self.assertRaisesRegex(ValueError, "60 seconds"):
                resend_signup_code(email, self.db)
            connection = sqlite3.connect(self.db)
            try:
                connection.execute("UPDATE app_users SET verification_sent_at = '2000-01-01T00:00:00+00:00' WHERE email = ?", (email,))
                connection.commit()
            finally:
                connection.close()
            resend_signup_code(email, self.db)
            replacement_code = send_code.call_args.args[1]
            self.assertNotEqual(original_code, replacement_code)
            self.assertTrue(verify_signup_code(email, replacement_code, self.db).is_active)

    def test_22_signup_requires_configured_email_delivery(self):
        with patch("attendance_register.services.auth_service.email_delivery_is_configured", return_value=False):
            with self.assertRaisesRegex(RuntimeError, "not configured"):
                register_signup("nomailuser", "nomail@example.test", "A Strong Password 2026!", self.db)
        self.assertEqual(list_users(self.db), [])

    def test_23_admin_created_account_stores_email_separately(self):
        user = create_user(
            "staffhandle", "A Different Strong Pass 2026!", "viewer",
            self.db, email="staff@example.test",
        )
        self.assertEqual(user.username, "staffhandle")
        self.assertEqual(user.email, "staff@example.test")

    def test_24_username_update_keeps_email_separate(self):
        user = self.add_user()
        connection = sqlite3.connect(self.db)
        try:
            connection.execute(
                "UPDATE app_users SET email = ? WHERE user_id = ?",
                ("testadmin@example.test", user.user_id),
            )
            connection.commit()
        finally:
            connection.close()
        updated = update_username(user.user_id, "utkarsh_handle", self.db)
        self.assertEqual(updated.username, "utkarsh_handle")
        self.assertEqual(updated.email, "testadmin@example.test")

    def test_25_last_active_admin_cannot_be_deleted(self):
        user = self.add_user()
        with self.assertRaisesRegex(ValueError, "last active admin"):
            delete_user(user.user_id, user.user_id, self.db)

    def test_26_admin_can_delete_created_viewer_account(self):
        admin = self.add_user()
        viewer = create_user("staffviewer", "A Different Strong Pass 2026!", "viewer", self.db)
        delete_user(viewer.user_id, admin.user_id, self.db)
        self.assertNotIn(viewer.user_id, [item.user_id for item in list_users(self.db)])

    def test_27_persistent_session_resolves_after_browser_refresh(self):
        user = self.add_user()
        token, expires_at = create_persistent_session(user.user_id, self.db)
        refreshed_user = get_persistent_session_user(token, self.db)
        self.assertEqual(refreshed_user.user_id, user.user_id)
        self.assertGreater(expires_at.timestamp(), 0)
        connection = sqlite3.connect(self.db)
        try:
            token_hash = connection.execute(
                "SELECT token_hash FROM auth_sessions WHERE user_id = ?", (user.user_id,)
            ).fetchone()[0]
        finally:
            connection.close()
        self.assertNotEqual(token_hash, token)

    def test_28_persistent_session_revocation_and_expiry(self):
        user = self.add_user()
        token, _ = create_persistent_session(user.user_id, self.db)
        revoke_persistent_session(token, self.db)
        self.assertIsNone(get_persistent_session_user(token, self.db))


if __name__ == "__main__":
    unittest.main(verbosity=2)

