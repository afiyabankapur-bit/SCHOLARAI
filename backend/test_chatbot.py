"""BOT-001: authenticated conversation boundaries and provider fallback."""
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Event
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.chatbot import scholar_bot
from app.db.database import Base, get_db
from app.db.models import ChatMessage, DocumentVerification, Scholarship
from app.db.seed import SAMPLE_SCHOLARSHIPS
from app.routers import auth, chatbot

API = "/api/chatbot/"
GENERATE = "app.routers.chatbot.generate_scholarbot_reply"


class ChatTests(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.engine = create_engine("sqlite:///" + (root / "bot.db").as_posix())
        self.addCleanup(self.engine.dispose)
        Base.metadata.create_all(self.engine)
        self.session = sessionmaker(bind=self.engine)
        with self.session() as db:
            db.add(Scholarship(**dict(SAMPLE_SCHOLARSHIPS[0], last_date="2099-01-01")))
            db.commit()

        def test_db():
            with self.session() as db:
                yield db

        app = FastAPI()
        for module in (auth, chatbot):
            app.include_router(module.router)
        app.dependency_overrides[get_db] = test_db
        self.client = self.enterContext(TestClient(app))
        self.enterContext(patch.object(scholar_bot.settings, "GEMINI_API_KEY", ""))
        self.student = self.register("student@example.test")

    def register(self, email):
        response = self.client.post("/api/auth/register", json={
            "full_name": "Test Student", "email": email, "password": "student-password",
            "mobile": "0000000000",
        })
        response.raise_for_status()
        return {"Authorization": "Bearer " + response.json()["access_token"]}

    def ask(self, message="deadlines", **fields):
        return self.client.post(API + "ask", headers=self.student, json={"message": message, **fields})

    def history(self):
        return self.client.get(API + "history", headers=self.student).json()["messages"]

    def test_invalid(self):
        self.assertIn(self.client.get(API + "history").status_code, (401, 403))
        for message in [None, "", " \n ", 42, [], "\u200b", "a" * 1501]:
            self.assertEqual(self.ask(message).status_code, 422)
        self.assertEqual(self.ask(use_profile_context="yes").status_code, 422)
        self.assertEqual(self.ask(request_id="bad").status_code, 422)
        self.assertEqual(self.history(), [])

    def test_consent_and_isolation(self):
        other = self.register("other@example.test")
        with patch(GENERATE, return_value=("OK", "verified-catalog")) as generate:
            self.ask(use_profile_context=True).raise_for_status()
            self.assertFalse(generate.call_args.kwargs["use_profile"])
            self.client.put(API + "consent", json={"enabled": True}, headers=self.student).raise_for_status()
            self.ask("match", use_profile_context=True).raise_for_status()
            self.assertTrue(generate.call_args.kwargs["use_profile"])
            self.ask("general").raise_for_status()
            self.assertFalse(generate.call_args.kwargs["use_profile"])
        self.assertFalse(self.client.get(API + "consent", headers=other).json()["enabled"])
        self.assertTrue(self.client.get(API + "consent", headers=self.student).json()["enabled"])
        self.assertEqual(self.client.get(API + "history", headers=other).json()["messages"], [])
        self.client.delete(API + "history", headers=other).raise_for_status()
        self.assertEqual(len(self.history()), 6)

    def test_retry(self):
        key = "a" * 32
        with patch(GENERATE, return_value=("OK", "verified-catalog")) as generate:
            first = self.ask(" test ", request_id=key)
            first.raise_for_status()
            self.ask().raise_for_status()
            self.ask().raise_for_status()
            self.assertEqual(self.ask("test", request_id=key).json(), first.json())
            self.assertEqual(self.ask("changed", request_id=key).status_code, 409)
            self.assertEqual(generate.call_count, 2)
        self.assertEqual([m["text"] for m in self.history()], ["test", "OK", "deadlines", "OK"])

    def test_clear_during_generation(self):
        started, release = Event(), Event()

        def blocked(**kwargs):
            started.set()
            self.assertTrue(release.wait(10))
            return "late", "verified-catalog"

        with patch(GENERATE, side_effect=blocked), ThreadPoolExecutor(1) as pool:
            pending = pool.submit(self.ask)
            try:
                self.assertTrue(started.wait(5))
                self.assertEqual(self.ask().status_code, 409)
                self.client.delete(API + "history", headers=self.student).raise_for_status()
            finally:
                release.set()
            self.assertEqual(pending.result().status_code, 409)
        self.assertEqual(self.history(), [])
        self.ask().raise_for_status()

    def test_failure_releases_turn(self):
        with patch(GENERATE, side_effect=RuntimeError), self.assertRaises(RuntimeError):
            self.ask()
        self.assertEqual(self.history(), [])
        self.ask().raise_for_status()

    def test_latest_history(self):
        with self.session() as db:
            db.add_all(ChatMessage(user_id=1, sender="user", text=str(i)) for i in range(84))
            db.commit()
        self.assertEqual([m["text"] for m in self.history()], [str(i) for i in range(4, 84)])

    def test_provider(self):
        with patch.object(scholar_bot.settings, "GEMINI_API_KEY", "test"), \
                patch.object(scholar_bot, "_HAS_GENAI", True), \
                patch.object(scholar_bot, "genai", create=True) as sdk:
            generate = sdk.Client.return_value.__enter__.return_value.models.generate_content
            for value in (" ", None, [], "x" * 6001):
                generate.return_value.text = value
                self.assertEqual(self.ask("question " + str(generate.call_count)).json()["provider"], "verified-catalog")
            generate.return_value.text = " OK "
            self.assertEqual(self.ask("hello").json(), {"reply": "OK", "provider": "gemini"})
            self.client.put(API + "consent", json={"enabled": True}, headers=self.student).raise_for_status()
            self.ask("personal", use_profile_context=True).raise_for_status()
            self.client.put(API + "consent", json={"enabled": False}, headers=self.student).raise_for_status()
            self.ask("stale browser", use_profile_context=True).raise_for_status()
            self.assertEqual(generate.call_count, 5)

    def test_shortcuts(self):
        name = SAMPLE_SCHOLARSHIPS[0]["name"]
        self.assertIn(name, self.ask(f'Tell me the documents for "{name}".').json()["reply"])
        self.assertIn("Ineligibility", self.ask("Why am I not eligible?").json()["reply"])
        docs = [DocumentVerification(document_label=label, status="Invalid", issues_json="{")
                for label in ("Other", "Marks")]
        answer, _ = scholar_bot.generate_scholarbot_reply(
            query='What does my document verification result "Invalid" for "Marks" mean?',
            scholarships=[], profile=None, eligibility_summary=None, docs=docs, use_profile=True)
        self.assertIn("Marks", answer)
        self.assertIn("No details available", answer)
