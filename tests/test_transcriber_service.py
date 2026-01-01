"""Tests for transcriber service."""

import os
import pytest
from unittest.mock import patch, MagicMock, mock_open


class TestSplitAudio:
    def test_small_file_no_split(self, tmp_path):
        audio_file = tmp_path / "small.mp3"
        audio_file.write_bytes(b"x" * 1000)  # Small file

        with patch('whisper_scribe.services.transcriber.os.path.getsize', return_value=1000):
            from whisper_scribe.services.transcriber import split_audio
            result = split_audio(str(audio_file))

        assert result == [str(audio_file)]

    def test_large_file_split(self, tmp_path):
        audio_file = tmp_path / "large.mp3"
        audio_file.write_bytes(b"x" * 100)

        mock_audio = MagicMock()
        mock_audio.__len__ = MagicMock(return_value=60000)  # 60 seconds
        mock_audio.__getitem__ = MagicMock(return_value=mock_audio)
        mock_audio.export = MagicMock()

        with patch('whisper_scribe.services.transcriber.os.path.getsize', return_value=30 * 1024 * 1024):  # 30 MB
            with patch('whisper_scribe.services.transcriber.AudioSegment.from_mp3', return_value=mock_audio):
                from whisper_scribe.services.transcriber import split_audio
                result = split_audio(str(audio_file))

        assert len(result) >= 2  # Should be split into at least 2 chunks


class TestTranscribeAudio:
    def test_transcribe_single_chunk(self, tmp_path):
        audio_file = tmp_path / "audio.mp3"
        audio_file.write_bytes(b"x" * 100)

        mock_response = "This is the transcription"
        mock_client = MagicMock()
        mock_client.audio.transcriptions.create.return_value = mock_response

        with patch('whisper_scribe.services.transcriber.os.path.getsize', return_value=1000):
            with patch('whisper_scribe.services.transcriber.OpenAI', return_value=mock_client):
                from whisper_scribe.services.transcriber import transcribe_audio
                result = transcribe_audio(str(audio_file), 'test-key')

        assert result == mock_response

    def test_transcribe_with_progress_callback(self, tmp_path):
        audio_file = tmp_path / "audio.mp3"
        audio_file.write_bytes(b"x" * 100)

        progress_calls = []

        def callback(percent, msg):
            progress_calls.append((percent, msg))

        mock_response = "Transcribed text"
        mock_client = MagicMock()
        mock_client.audio.transcriptions.create.return_value = mock_response

        with patch('whisper_scribe.services.transcriber.os.path.getsize', return_value=1000):
            with patch('whisper_scribe.services.transcriber.OpenAI', return_value=mock_client):
                from whisper_scribe.services.transcriber import transcribe_audio
                transcribe_audio(str(audio_file), 'test-key', progress_callback=callback)

        assert len(progress_calls) >= 2  # Start and completion

    def test_transcribe_multiple_chunks_cleans_up(self, tmp_path):
        # Create multiple chunk files to simulate split
        chunk_0 = tmp_path / "audio_chunk_0.mp3"
        chunk_1 = tmp_path / "audio_chunk_1.mp3"
        chunk_0.write_bytes(b"x" * 100)
        chunk_1.write_bytes(b"x" * 100)

        mock_client = MagicMock()
        mock_client.audio.transcriptions.create.return_value = "Chunk text"

        # Mock split_audio to return the chunk files
        with patch('whisper_scribe.services.transcriber.split_audio', return_value=[str(chunk_0), str(chunk_1)]):
            with patch('whisper_scribe.services.transcriber.OpenAI', return_value=mock_client):
                from whisper_scribe.services.transcriber import transcribe_audio
                result = transcribe_audio(str(tmp_path / "audio.mp3"), 'test-key')

        # Verify chunk files were cleaned up
        assert not chunk_0.exists()
        assert not chunk_1.exists()
        assert result == "Chunk text Chunk text"


class TestCleanupAudio:
    def test_cleanup_existing_file(self, tmp_path):
        audio_file = tmp_path / "audio.mp3"
        audio_file.write_bytes(b"x" * 100)

        from whisper_scribe.services.transcriber import cleanup_audio
        cleanup_audio(str(audio_file))

        assert not audio_file.exists()

    def test_cleanup_nonexistent_file(self, tmp_path):
        from whisper_scribe.services.transcriber import cleanup_audio
        # Should not raise an error
        cleanup_audio(str(tmp_path / "nonexistent.mp3"))


class TestTextToSrt:
    def test_basic_conversion(self):
        from whisper_scribe.services.transcriber import text_to_srt
        result = text_to_srt("This is a short test")

        assert "1\n" in result
        assert "-->" in result
        assert "This is a short test" in result

    def test_long_text_splits(self):
        from whisper_scribe.services.transcriber import text_to_srt
        long_text = " ".join(["word"] * 25)  # 25 words = ~3 segments
        result = text_to_srt(long_text)

        assert "2\n" in result  # At least 2 segments
        assert "-->" in result

    def test_empty_text(self):
        from whisper_scribe.services.transcriber import text_to_srt
        result = text_to_srt("")
        assert result == ""


class TestTextToVtt:
    def test_basic_conversion(self):
        from whisper_scribe.services.transcriber import text_to_vtt
        result = text_to_vtt("This is a short test")

        assert "WEBVTT" in result
        assert "-->" in result
        assert "This is a short test" in result

    def test_long_text_splits(self):
        from whisper_scribe.services.transcriber import text_to_vtt
        long_text = " ".join(["word"] * 25)
        result = text_to_vtt(long_text)

        assert "WEBVTT" in result
        assert result.count("-->") >= 2

    def test_empty_text(self):
        from whisper_scribe.services.transcriber import text_to_vtt
        result = text_to_vtt("")
        assert "WEBVTT" in result
