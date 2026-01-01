"""Tests for services."""

import os
import pytest
from unittest.mock import patch, MagicMock

from whisper_scribe.services.downloader import download_audio
from whisper_scribe.services.transcriber import (
    split_audio, transcribe_audio, cleanup_audio, MAX_FILE_SIZE
)


class TestDownloadAudio:
    def test_download_audio_success(self, tmp_path):
        mock_info = {
            'id': 'test123',
            'title': 'Test Video',
            'thumbnail': 'https://example.com/thumb.jpg',
            'duration': 125,
            'channel': 'Test Channel'
        }

        with patch('whisper_scribe.services.downloader.yt_dlp.YoutubeDL') as mock_ydl:
            instance = MagicMock()
            instance.__enter__ = MagicMock(return_value=instance)
            instance.__exit__ = MagicMock(return_value=False)
            instance.extract_info.return_value = mock_info
            mock_ydl.return_value = instance

            file_path, title, video_info = download_audio("https://youtube.com/test", str(tmp_path))

            assert title == "Test Video"
            assert "test123.mp3" in file_path
            assert video_info['thumbnail'] == "https://example.com/thumb.jpg"
            assert video_info['channel'] == "Test Channel"
            assert video_info['duration'] == "2:05"


class TestSplitAudio:
    def test_small_file_no_split(self, tmp_path):
        audio_file = tmp_path / "small.mp3"
        audio_file.write_bytes(b"x" * 1000)

        result = split_audio(str(audio_file))
        assert result == [str(audio_file)]

    def test_max_file_size_constant(self):
        assert MAX_FILE_SIZE == 25 * 1024 * 1024


class TestTranscribeAudio:
    def test_transcribe_single_file(self, tmp_path):
        audio_file = tmp_path / "audio.mp3"
        audio_file.write_bytes(b"x" * 1000)

        mock_client = MagicMock()
        mock_client.audio.transcriptions.create.return_value = "Hello world"

        with patch('whisper_scribe.services.transcriber.OpenAI', return_value=mock_client):
            with patch('whisper_scribe.services.transcriber.split_audio', return_value=[str(audio_file)]):
                result = transcribe_audio(str(audio_file), "test-key")
                assert result == "Hello world"


class TestCleanupAudio:
    def test_cleanup_existing_file(self, tmp_path):
        audio_file = tmp_path / "audio.mp3"
        audio_file.write_bytes(b"test")

        cleanup_audio(str(audio_file))
        assert not audio_file.exists()

    def test_cleanup_nonexistent_file(self, tmp_path):
        cleanup_audio(str(tmp_path / "nonexistent.mp3"))
