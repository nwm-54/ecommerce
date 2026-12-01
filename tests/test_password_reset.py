import os
import re
import shutil
import sqlite3
import sys
import tempfile
import time
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
TARGET_EMAIL = "john@gmail.com"
STORED_PASSWORD = "stored-secret-9182"


class PasswordResetTest(unittest.TestCase):
    """Password reset must bind a single-use, expiring token to one account."""

    @classmethod
    def setUpClass(cls):
        cls.workdir = tempfile.mkdtemp(prefix="ecommerce-test-")
        shutil.copy(REPO_ROOT / "app.py", cls.workdir)
        shutil.copy(REPO_ROOT / "database.py", cls.workdir)
        shutil.copytree(REPO_ROOT / "templates", os.path.join(cls.workdir, "templates"))
        cls._build_database()
        sys.path.insert(0, cls.workdir)
        cls.original_cwd = os.getcwd()
        os.chdir(cls.workdir)
        import app as app_module

        cls.app_module = app_module
        app_module.app.config["TESTING"] = True
        cls.sent = []
        app_module.send_email_protocol = cls._stub_send_email

    @classmethod
    def tearDownClass(cls):
        os.chdir(cls.original_cwd)
        sys.path.remove(cls.workdir)
        shutil.rmtree(cls.workdir, ignore_errors=True)

    @classmethod
    def _stub_send_email(cls, sender, sender_password, receiver, message):
        cls.sent.append({"received": receiver, "body": message.as_string()})

    @classmethod
    def _build_database(cls):
        conn = sqlite3.connect(os.path.join(cls.workdir, "ecommerce.db"))
        conn.execute(
            "CREATE TABLE accounts(email VARCHAR PRIMARY KEY, password VARCHAR NOT NULL, orders VARCHAR)"
        )
        conn.execute(
            "CREATE TABLE items(id int PRIMARY KEY, name VARCHAR NOT NULL, description VARCHAR,"
            " ref VARCHAR, price VARCHAR NOT NULL, day_to_arrive INTEGER NOT NULL)"
        )
        conn.execute(
            "CREATE TABLE ratings_reviews(id int PRIMARY KEY, product_id int NOT NULL,"
            " account_email VARCHAR NOT NULL, rating INTEGER NOT NULL, review VARCHAR NOT NULL)"
        )
        conn.execute(
            "CREATE TABLE password_reset_tokens(token_hash VARCHAR PRIMARY KEY,"
            " email VARCHAR NOT NULL, expires_at INTEGER NOT NULL)"
        )
        conn.execute("INSERT INTO accounts VALUES(?,?,?)", (TARGET_EMAIL, STORED_PASSWORD, " "))
        conn.execute("INSERT INTO accounts VALUES(?,?,?)", ("attacker@gmail.com", "attacker", " "))
        conn.commit()
        conn.close()

    def setUp(self):
        self.app_module.send_email_protocol = self._stub_send_email
        PasswordResetTest.sent = []
        self.reset_accounts()
        self.client = self.app_module.app.test_client()

    @classmethod
    def reset_accounts(cls):
        conn = sqlite3.connect(os.path.join(cls.workdir, "ecommerce.db"))
        conn.execute(
            "UPDATE accounts SET password=(?) WHERE email=(?)", (STORED_PASSWORD, TARGET_EMAIL)
        )
        conn.execute("DELETE FROM password_reset_tokens WHERE email=(?)", (TARGET_EMAIL,))
        conn.commit()
        conn.close()

    def request_reset(self, email=TARGET_EMAIL):
        return self.client.post("/login", data={"email": email, "forget": "1"})

    def emailed_token(self):
        self.assertTrue(PasswordResetTest.sent, "no recovery email was sent")
        body = PasswordResetTest.sent[-1]["body"]
        match = re.search(r"password_recovery/([A-Za-z0-9_\-]+)", body)
        self.assertIsNotNone(match, "the recovery email has no reset link")
        return match.group(1)

    def stored_password(self, email=TARGET_EMAIL):
        conn = sqlite3.connect(os.path.join(PasswordResetTest.workdir, "ecommerce.db"))
        row = conn.execute("SELECT password FROM accounts WHERE email=(?)", (email,)).fetchone()
        conn.close()
        return row[0]

    def test_reset_code_is_not_kept_in_the_client_cookie(self):
        self.request_reset()
        with self.client.session_transaction() as sess:
            self.assertNotIn("code", sess)
            self.assertNotIn("email_forgot_pwd", sess)

    def test_recovery_email_goes_to_the_address_on_file(self):
        self.request_reset()
        self.assertTrue(PasswordResetTest.sent, "no recovery email was sent")
        self.assertEqual(PasswordResetTest.sent[-1]["received"], TARGET_EMAIL)

    def test_reset_link_ignores_a_forged_host_header(self):
        self.client.post(
            "/login",
            data={"email": TARGET_EMAIL, "forget": "1"},
            headers={"Host": "evil.example"},
        )
        self.assertTrue(PasswordResetTest.sent, "no recovery email was sent")
        self.assertNotIn("evil.example", PasswordResetTest.sent[-1]["body"])

    def test_reset_page_does_not_disclose_the_stored_password(self):
        self.request_reset()
        page = self.client.get("/password_recovery/" + self.emailed_token())
        self.assertEqual(page.status_code, 200)
        self.assertNotIn(STORED_PASSWORD, page.get_data(as_text=True))

    def test_token_is_single_use(self):
        self.request_reset()
        token = self.emailed_token()
        first = self.client.post(
            "/password_recovery/" + token, data={"password": "new-secret"}
        )
        self.assertEqual(first.status_code, 302)
        after_first = self.stored_password()
        self.assertNotEqual(after_first, STORED_PASSWORD)

        second = self.app_module.app.test_client().post(
            "/password_recovery/" + token, data={"password": "second-secret"}
        )
        self.assertEqual(second.status_code, 200)
        self.assertEqual(self.stored_password(), after_first)

    def test_expired_token_is_rejected(self):
        token = "expired-token-value"
        self.app_module.db.create_password_reset_token(
            TARGET_EMAIL, token, int(time.time()) - 60
        )
        before = self.stored_password()
        response = self.client.post(
            "/password_recovery/" + token, data={"password": "new-secret"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.stored_password(), before)

    def test_unknown_token_is_rejected(self):
        before = self.stored_password()
        response = self.client.post(
            "/password_recovery/guessed-token", data={"password": "new-secret"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.stored_password(), before)


if __name__ == "__main__":
    unittest.main()
