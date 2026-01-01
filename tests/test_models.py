"""Tests for Pydantic models."""

import pytest
from whisper_scribe.models import (
    JobStatus, TranscribeRequest, TranscribeResponse,
    StatusResponse, ResultResponse, SettingsRequest, SettingsResponse
)


class TestJobStatus:
    def test_job_status_values(self):
        assert JobStatus.PENDING == "pending"
        assert JobStatus.DOWNLOADING == "downloading"
        assert JobStatus.TRANSCRIBING == "transcribing"
        assert JobStatus.COMPLETE == "complete"
        assert JobStatus.ERROR == "error"


class TestTranscribeRequest:
    def test_valid_request(self):
        request = TranscribeRequest(url="https://youtube.com/watch?v=123")
        assert request.url == "https://youtube.com/watch?v=123"


class TestTranscribeResponse:
    def test_valid_response(self):
        response = TranscribeResponse(job_id="test-uuid", status=JobStatus.PENDING)
        assert response.job_id == "test-uuid"
        assert response.status == JobStatus.PENDING


class TestStatusResponse:
    def test_status_response_defaults(self):
        response = StatusResponse(status=JobStatus.PENDING)
        assert response.progress == 0
        assert response.message is None


class TestResultResponse:
    def test_valid_result(self):
        response = ResultResponse(text="Hello", title="Test", file_path="/path/to/file.txt")
        assert response.text == "Hello"
        assert response.file_path == "/path/to/file.txt"


class TestSettingsRequest:
    def test_settings_request(self):
        request = SettingsRequest(openai_api_key="sk-test", output_directory="/tmp")
        assert request.openai_api_key == "sk-test"


class TestSettingsResponse:
    def test_settings_response(self):
        response = SettingsResponse(openai_api_key_set=True, output_directory="/tmp")
        assert response.openai_api_key_set is True
