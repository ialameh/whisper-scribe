"""Pytest configuration and fixtures."""

import os
import sys
import pytest

# Add src to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))


@pytest.fixture
def temp_audio_file(tmp_path):
    """Create a temporary audio file for testing."""
    audio_file = tmp_path / "test_audio.mp3"
    mp3_header = bytes([0xFF, 0xFB, 0x90, 0x00] * 100)
    audio_file.write_bytes(mp3_header)
    return str(audio_file)


@pytest.fixture
def mock_config(tmp_path, monkeypatch):
    """Set up a temporary config directory."""
    config_dir = tmp_path / ".whisper-scribe"
    config_dir.mkdir()
    monkeypatch.setattr('whisper_scribe.config.get_config_dir', lambda: config_dir)
    return config_dir
