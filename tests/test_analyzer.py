"""Tests for analyzer service."""

import pytest
from unittest.mock import patch, MagicMock

from whisper_scribe.services.analyzer import (
    analyze_transcription,
    translate_text,
    format_transcription,
    _get_summary,
    _get_takeaways,
    _get_topics,
)


class TestAnalyzeTranscription:
    def test_full_analysis(self):
        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.choices = [MagicMock(message=MagicMock(content="Test response"))]
        mock_client.chat.completions.create.return_value = mock_response

        with patch('whisper_scribe.services.analyzer.OpenAI', return_value=mock_client):
            result = analyze_transcription("Test text", "test-key", "full")

        assert 'summary' in result
        assert 'takeaways' in result
        assert 'topics' in result

    def test_summary_only(self):
        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.choices = [MagicMock(message=MagicMock(content="Summary text"))]
        mock_client.chat.completions.create.return_value = mock_response

        with patch('whisper_scribe.services.analyzer.OpenAI', return_value=mock_client):
            result = analyze_transcription("Test text", "test-key", "summary")

        assert 'summary' in result
        assert 'takeaways' not in result
        assert 'topics' not in result

    def test_takeaways_only(self):
        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.choices = [MagicMock(message=MagicMock(content="1. Point one\n2. Point two"))]
        mock_client.chat.completions.create.return_value = mock_response

        with patch('whisper_scribe.services.analyzer.OpenAI', return_value=mock_client):
            result = analyze_transcription("Test text", "test-key", "takeaways")

        assert 'takeaways' in result
        assert 'summary' not in result

    def test_topics_only(self):
        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.choices = [MagicMock(message=MagicMock(content="Topic 1\nTopic 2"))]
        mock_client.chat.completions.create.return_value = mock_response

        with patch('whisper_scribe.services.analyzer.OpenAI', return_value=mock_client):
            result = analyze_transcription("Test text", "test-key", "topics")

        assert 'topics' in result
        assert 'summary' not in result

    def test_truncates_long_text(self):
        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.choices = [MagicMock(message=MagicMock(content="Summary"))]
        mock_client.chat.completions.create.return_value = mock_response

        long_text = "x" * 50000  # Exceeds 40000 char limit

        with patch('whisper_scribe.services.analyzer.OpenAI', return_value=mock_client):
            result = analyze_transcription(long_text, "test-key", "summary")

        # Check that the text was passed (truncated) to the API
        call_args = mock_client.chat.completions.create.call_args
        messages = call_args[1]['messages']
        assert '[... content truncated for analysis ...]' in messages[1]['content']


class TestGetSummary:
    def test_returns_summary(self):
        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.choices = [MagicMock(message=MagicMock(content="  This is a summary.  "))]
        mock_client.chat.completions.create.return_value = mock_response

        result = _get_summary(mock_client, "Test text")
        assert result == "This is a summary."


class TestGetTakeaways:
    def test_parses_numbered_list(self):
        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.choices = [MagicMock(message=MagicMock(content="1. First point\n2. Second point\n3. Third point"))]
        mock_client.chat.completions.create.return_value = mock_response

        result = _get_takeaways(mock_client, "Test text")
        assert len(result) == 3
        assert result[0] == "First point"
        assert result[1] == "Second point"

    def test_parses_bulleted_list(self):
        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.choices = [MagicMock(message=MagicMock(content="- First point\n- Second point"))]
        mock_client.chat.completions.create.return_value = mock_response

        result = _get_takeaways(mock_client, "Test text")
        assert len(result) == 2
        assert result[0] == "First point"

    def test_handles_plain_text(self):
        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.choices = [MagicMock(message=MagicMock(content="Just plain text without bullets"))]
        mock_client.chat.completions.create.return_value = mock_response

        result = _get_takeaways(mock_client, "Test text")
        assert len(result) == 1
        assert "Just plain text" in result[0]


class TestGetTopics:
    def test_parses_topics(self):
        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.choices = [MagicMock(message=MagicMock(content="Machine Learning\nData Science\nPython Programming"))]
        mock_client.chat.completions.create.return_value = mock_response

        result = _get_topics(mock_client, "Test text")
        assert len(result) == 3
        assert "Machine Learning" in result

    def test_limits_to_five_topics(self):
        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.choices = [MagicMock(message=MagicMock(content="1. Topic 1\n2. Topic 2\n3. Topic 3\n4. Topic 4\n5. Topic 5\n6. Topic 6\n7. Topic 7"))]
        mock_client.chat.completions.create.return_value = mock_response

        result = _get_topics(mock_client, "Test text")
        assert len(result) <= 5

    def test_cleans_numbering(self):
        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.choices = [MagicMock(message=MagicMock(content="1. First Topic\n2) Second Topic\n- Third Topic"))]
        mock_client.chat.completions.create.return_value = mock_response

        result = _get_topics(mock_client, "Test text")
        assert "First Topic" in result
        assert "Second Topic" in result


class TestTranslateText:
    def test_translate_success(self):
        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.choices = [MagicMock(message=MagicMock(content="Translated text here"))]
        mock_client.chat.completions.create.return_value = mock_response

        with patch('whisper_scribe.services.analyzer.OpenAI', return_value=mock_client):
            result = translate_text("Original text", "test-key", "Spanish")

        assert result == "Translated text here"

    def test_translate_truncates_long_text(self):
        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.choices = [MagicMock(message=MagicMock(content="Translation"))]
        mock_client.chat.completions.create.return_value = mock_response

        long_text = "x" * 50000  # Exceeds 40000 char limit

        with patch('whisper_scribe.services.analyzer.OpenAI', return_value=mock_client):
            result = translate_text(long_text, "test-key", "French")

        call_args = mock_client.chat.completions.create.call_args
        messages = call_args[1]['messages']
        assert '[... content truncated for translation ...]' in messages[1]['content']

    def test_translate_to_different_languages(self):
        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.choices = [MagicMock(message=MagicMock(content="Translated"))]
        mock_client.chat.completions.create.return_value = mock_response

        with patch('whisper_scribe.services.analyzer.OpenAI', return_value=mock_client):
            translate_text("Hello", "test-key", "Japanese")

        call_args = mock_client.chat.completions.create.call_args
        messages = call_args[1]['messages']
        assert 'Japanese' in messages[0]['content']


class TestFormatTranscription:
    def test_format_success(self):
        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.choices = [MagicMock(message=MagicMock(content="## Introduction\n\nFormatted text here"))]
        mock_client.chat.completions.create.return_value = mock_response

        with patch('whisper_scribe.services.analyzer.OpenAI', return_value=mock_client):
            result = format_transcription("Original text", "test-key")

        assert result == "## Introduction\n\nFormatted text here"

    def test_format_truncates_long_text(self):
        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.choices = [MagicMock(message=MagicMock(content="## Formatted"))]
        mock_client.chat.completions.create.return_value = mock_response

        long_text = "x" * 50000  # Exceeds 40000 char limit

        with patch('whisper_scribe.services.analyzer.OpenAI', return_value=mock_client):
            result = format_transcription(long_text, "test-key")

        call_args = mock_client.chat.completions.create.call_args
        messages = call_args[1]['messages']
        assert '[... content truncated for formatting ...]' in messages[1]['content']

    def test_format_uses_correct_model(self):
        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.choices = [MagicMock(message=MagicMock(content="Formatted"))]
        mock_client.chat.completions.create.return_value = mock_response

        with patch('whisper_scribe.services.analyzer.OpenAI', return_value=mock_client):
            format_transcription("Test text", "test-key")

        call_args = mock_client.chat.completions.create.call_args
        assert call_args[1]['model'] == "gpt-4o-mini"

    def test_format_strips_whitespace(self):
        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.choices = [MagicMock(message=MagicMock(content="  ## Title  \n\n  Content  "))]
        mock_client.chat.completions.create.return_value = mock_response

        with patch('whisper_scribe.services.analyzer.OpenAI', return_value=mock_client):
            result = format_transcription("Original", "test-key")

        assert result == "## Title  \n\n  Content"
