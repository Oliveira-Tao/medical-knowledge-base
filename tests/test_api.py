import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient


class FakeKnowledgeBase:
    def __init__(self):
        self.last_scenario = None

    def status(self):
        return {"ready": True, "documents": 2, "chunks": 8}

    def ask(self, question, scenario):
        self.last_scenario = scenario
        return {
            "answer": f"answer: {question}",
            "sources": [],
            "scenario": scenario,
        }


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        env = {
            "APP_ACCESS_TOKEN": "test-token",
            "DATA_DIR": str(Path(self.temp_dir.name) / "data"),
            "CHROMA_DIR": str(Path(self.temp_dir.name) / "chroma"),
        }
        self.env = patch.dict(os.environ, env)
        self.env.start()
        self.addCleanup(self.env.stop)

        from server import create_app

        self.knowledge_base = FakeKnowledgeBase()
        self.client = TestClient(create_app(self.knowledge_base))

    def test_health_does_not_require_authentication(self):
        response = self.client.get("/health")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ok")

    def test_business_api_requires_configured_bearer_token(self):
        response = self.client.get("/api/status")

        self.assertEqual(response.status_code, 401)

    def test_empty_question_is_rejected_before_querying(self):
        response = self.client.post(
            "/api/chat",
            headers={"Authorization": "Bearer test-token"},
            json={"question": "   ", "scenario": "report_interpretation"},
        )

        self.assertEqual(response.status_code, 422)

    def test_ivd_scenarios_are_exposed_to_clients(self):
        response = self.client.get(
            "/api/scenarios",
            headers={"Authorization": "Bearer test-token"},
        )

        self.assertEqual(response.status_code, 200)
        scenario_ids = {item["id"] for item in response.json()["items"]}
        self.assertEqual(
            scenario_ids,
            {
                "general",
                "marketing_support",
                "pre_analytics_quality",
                "report_interpretation",
                "incident_resolution",
            },
        )

    def test_chat_passes_selected_scenario_to_knowledge_base(self):
        response = self.client.post(
            "/api/chat",
            headers={"Authorization": "Bearer test-token"},
            json={"question": "这个项目适用什么标本？", "scenario": "marketing_support"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.knowledge_base.last_scenario, "marketing_support")


if __name__ == "__main__":
    unittest.main()
