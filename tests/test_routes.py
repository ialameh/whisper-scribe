"""Tests for API routes."""

import os
import pytest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient

os.environ["OPENAI_API_KEY"] = "test-api-key"

from whisper_scribe.app import app
from whisper_scribe.routes.transcribe import jobs
from whisper_scribe.models import JobStatus


client = TestClient(app)


class TestTranscribeRoutes:
    def setup_method(self):
        jobs.clear()

    def test_create_transcription_success(self):
        with patch('whisper_scribe.routes.transcribe.Thread') as mock_thread:
            with patch('whisper_scribe.routes.transcribe.get_api_key', return_value="test-key"):
                mock_thread.return_value = MagicMock()
                response = client.post("/api/transcribe", json={"url": "https://youtube.com/test"})
                assert response.status_code == 200
                assert "job_id" in response.json()

    def test_get_status_not_found(self):
        response = client.get("/api/status/nonexistent")
        assert response.status_code == 404

    def test_get_status_success(self):
        jobs["test-job"] = {
            "status": JobStatus.PENDING,
            "progress": 0,
            "title": "",
            "text": "",
            "message": None,
            "file_path": None
        }
        response = client.get("/api/status/test-job")
        assert response.status_code == 200
        assert response.json()["status"] == "pending"

    def test_get_result_not_complete(self):
        jobs["test-job"] = {
            "status": JobStatus.TRANSCRIBING,
            "progress": 50,
            "title": "",
            "text": "",
            "message": None,
            "file_path": None
        }
        response = client.get("/api/result/test-job")
        assert response.status_code == 400

    def test_get_result_success(self):
        jobs["test-job"] = {
            "status": JobStatus.COMPLETE,
            "progress": 100,
            "title": "Test",
            "text": "Hello",
            "message": None,
            "file_path": "/tmp/test.txt"
        }
        response = client.get("/api/result/test-job")
        assert response.status_code == 200
        assert response.json()["text"] == "Hello"


class TestSettingsRoutes:
    def test_get_settings(self):
        with patch('whisper_scribe.routes.settings.load_config') as mock_load:
            mock_load.return_value = MagicMock(openai_api_key="key", output_directory="/tmp")
            response = client.get("/api/settings")
            assert response.status_code == 200
            assert response.json()["openai_api_key_set"] is True

    def test_update_settings(self, tmp_path):
        with patch('whisper_scribe.routes.settings.load_config') as mock_load:
            with patch('whisper_scribe.routes.settings.save_config'):
                mock_load.return_value = MagicMock(openai_api_key="", output_directory=str(tmp_path))
                response = client.post("/api/settings", json={"output_directory": str(tmp_path)})
                assert response.status_code == 200


class TestApiInfo:
    def test_api_info(self):
        response = client.get("/api")
        assert response.status_code == 200
        assert "Whisper Scribe" in response.json()["name"]
