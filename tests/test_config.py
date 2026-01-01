"""Tests for configuration module."""

import json
import pytest
from whisper_scribe.config import (
    AppConfig, load_config, save_config, get_api_key, get_output_directory,
    get_temp_dir, get_config_dir
)


class TestAppConfig:
    def test_default_config(self):
        config = AppConfig()
        assert config.openai_api_key == ""
        assert config.output_directory != ""


class TestLoadSaveConfig:
    def test_save_and_load_config(self, mock_config, monkeypatch):
        monkeypatch.delenv("OPENAI_API_KEY", raising=False)
        config = AppConfig(openai_api_key="test-key", output_directory="/tmp/test")
        save_config(config)

        loaded = load_config()
        assert loaded.openai_api_key == "test-key"

    def test_env_override(self, mock_config, monkeypatch):
        monkeypatch.setenv("OPENAI_API_KEY", "env-key")
        config = load_config()
        assert config.openai_api_key == "env-key"


class TestGetApiKey:
    def test_get_api_key(self, mock_config, monkeypatch):
        monkeypatch.delenv("OPENAI_API_KEY", raising=False)
        config = AppConfig(openai_api_key="my-api-key")
        save_config(config)
        assert get_api_key() == "my-api-key"


class TestGetOutputDirectory:
    def test_get_output_directory_creates_dir(self, mock_config):
        output_dir = get_output_directory()
        assert output_dir.exists()


class TestGetTempDir:
    def test_get_temp_dir_creates_dir(self, mock_config):
        temp_dir = get_temp_dir()
        assert temp_dir.exists()
        assert 'temp' in str(temp_dir)


class TestLoadConfigEdgeCases:
    def test_load_config_invalid_json(self, mock_config, monkeypatch):
        """Test that invalid JSON is handled gracefully."""
        monkeypatch.delenv("OPENAI_API_KEY", raising=False)
        config_file = get_config_dir() / "config.json"
        config_file.write_text("not valid json {{{")

        # Should not raise, returns default config
        config = load_config()
        assert config.openai_api_key == ""

    def test_load_config_env_output_dir(self, mock_config, monkeypatch):
        """Test that WHISPER_SCRIBE_OUTPUT_DIR env var is respected."""
        monkeypatch.setenv("WHISPER_SCRIBE_OUTPUT_DIR", "/custom/output")
        config = load_config()
        assert config.output_directory == "/custom/output"
