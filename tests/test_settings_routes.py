"""Tests for settings routes."""

import pytest
from unittest.mock import patch, MagicMock
from pathlib import Path
from fastapi.testclient import TestClient

from whisper_scribe.app import app


@pytest.fixture
def client():
    return TestClient(app)


class TestGetSettings:
    def test_get_settings_no_key(self, client):
        mock_config = MagicMock()
        mock_config.openai_api_key = None
        mock_config.output_directory = "/output"

        with patch('whisper_scribe.routes.settings.load_config', return_value=mock_config):
            response = client.get('/api/settings')

        assert response.status_code == 200
        data = response.json()
        assert data['openai_api_key_set'] is False
        assert data['output_directory'] == "/output"

    def test_get_settings_with_key(self, client):
        mock_config = MagicMock()
        mock_config.openai_api_key = "sk-test-key"
        mock_config.output_directory = "/output"

        with patch('whisper_scribe.routes.settings.load_config', return_value=mock_config):
            response = client.get('/api/settings')

        assert response.status_code == 200
        data = response.json()
        assert data['openai_api_key_set'] is True


class TestUpdateSettings:
    def test_update_api_key(self, client, tmp_path):
        mock_config = MagicMock()
        mock_config.openai_api_key = None
        mock_config.output_directory = str(tmp_path)

        with patch('whisper_scribe.routes.settings.load_config', return_value=mock_config):
            with patch('whisper_scribe.routes.settings.save_config'):
                response = client.post('/api/settings', json={'openai_api_key': 'sk-new-key'})

        assert response.status_code == 200
        assert mock_config.openai_api_key == 'sk-new-key'

    def test_update_output_directory(self, client, tmp_path):
        mock_config = MagicMock()
        mock_config.openai_api_key = "sk-test"
        mock_config.output_directory = "/old"

        new_dir = tmp_path / "new_output"

        with patch('whisper_scribe.routes.settings.load_config', return_value=mock_config):
            with patch('whisper_scribe.routes.settings.save_config'):
                response = client.post('/api/settings', json={'output_directory': str(new_dir)})

        assert response.status_code == 200
        assert new_dir.exists()

    def test_update_invalid_directory(self, client):
        mock_config = MagicMock()
        mock_config.openai_api_key = "sk-test"
        mock_config.output_directory = "/valid"

        with patch('whisper_scribe.routes.settings.load_config', return_value=mock_config):
            with patch('pathlib.Path.mkdir', side_effect=PermissionError("Access denied")):
                response = client.post('/api/settings', json={'output_directory': '/invalid/path'})

        assert response.status_code == 400


class TestValidateApiKey:
    def test_validate_valid_key(self, client):
        mock_client = MagicMock()
        mock_client.models.list.return_value = []

        with patch('openai.OpenAI', return_value=mock_client):
            response = client.post('/api/settings/validate-key', json={'openai_api_key': 'sk-valid-key'})

        assert response.status_code == 200
        data = response.json()
        assert data['valid'] is True
        assert 'valid' in data['message'].lower()

    def test_validate_invalid_key(self, client):
        with patch('openai.OpenAI') as mock_openai:
            mock_openai.side_effect = Exception("Invalid API key")
            response = client.post('/api/settings/validate-key', json={'openai_api_key': 'sk-invalid'})

        assert response.status_code == 200
        data = response.json()
        assert data['valid'] is False

    def test_validate_no_key(self, client):
        response = client.post('/api/settings/validate-key', json={})
        assert response.status_code == 400
