"""Tests for history service."""

import json
import pytest
from unittest.mock import patch, MagicMock
from pathlib import Path

from whisper_scribe.services.history import (
    get_history_file,
    load_history,
    save_history,
    add_to_history,
    get_history,
    get_history_item,
    delete_history_item,
    clear_history,
    get_transcription_text,
    update_history_item,
)


class TestGetHistoryFile:
    def test_returns_path(self):
        with patch('whisper_scribe.services.history.get_config_dir') as mock_config:
            mock_config.return_value = Path('/fake/config')
            result = get_history_file()
            assert result == Path('/fake/config/history.json')


class TestLoadHistory:
    def test_empty_when_file_not_exists(self, tmp_path):
        with patch('whisper_scribe.services.history.get_history_file') as mock_file:
            mock_file.return_value = tmp_path / 'nonexistent.json'
            result = load_history()
            assert result == []

    def test_loads_existing_history(self, tmp_path):
        history_file = tmp_path / 'history.json'
        history_file.write_text('[{"id": "123", "title": "Test"}]')

        with patch('whisper_scribe.services.history.get_history_file') as mock_file:
            mock_file.return_value = history_file
            result = load_history()
            assert len(result) == 1
            assert result[0]['id'] == '123'

    def test_returns_empty_on_json_error(self, tmp_path):
        history_file = tmp_path / 'history.json'
        history_file.write_text('invalid json')

        with patch('whisper_scribe.services.history.get_history_file') as mock_file:
            mock_file.return_value = history_file
            result = load_history()
            assert result == []


class TestSaveHistory:
    def test_saves_history(self, tmp_path):
        history_file = tmp_path / 'history.json'

        with patch('whisper_scribe.services.history.get_history_file') as mock_file:
            mock_file.return_value = history_file
            save_history([{'id': '123', 'title': 'Test'}])

        saved = json.loads(history_file.read_text())
        assert len(saved) == 1
        assert saved[0]['id'] == '123'


class TestAddToHistory:
    def test_adds_item_to_beginning(self, tmp_path):
        history_file = tmp_path / 'history.json'
        history_file.write_text('[{"id": "old", "title": "Old"}]')

        with patch('whisper_scribe.services.history.get_history_file') as mock_file:
            mock_file.return_value = history_file
            result = add_to_history(
                id='new',
                title='New Title',
                url='https://youtube.com/test',
                file_path='/path/to/file.txt',
                duration='5:00',
                thumbnail='https://example.com/thumb.jpg'
            )

        assert result['id'] == 'new'
        assert result['title'] == 'New Title'

        saved = json.loads(history_file.read_text())
        assert len(saved) == 2
        assert saved[0]['id'] == 'new'  # New item at beginning


class TestGetHistory:
    def test_returns_all_items(self, tmp_path):
        history_file = tmp_path / 'history.json'
        history_file.write_text('[{"id": "1", "title": "First"}, {"id": "2", "title": "Second"}]')

        with patch('whisper_scribe.services.history.get_history_file') as mock_file:
            mock_file.return_value = history_file
            items, total = get_history()

        assert total == 2
        assert len(items) == 2

    def test_search_in_title(self, tmp_path):
        history_file = tmp_path / 'history.json'
        history_file.write_text('[{"id": "1", "title": "Python Tutorial"}, {"id": "2", "title": "JavaScript Guide"}]')

        with patch('whisper_scribe.services.history.get_history_file') as mock_file:
            mock_file.return_value = history_file
            items, total = get_history(search='python')

        assert total == 1
        assert items[0]['title'] == 'Python Tutorial'

    def test_search_in_transcription_text(self, tmp_path):
        history_file = tmp_path / 'history.json'
        trans_file = tmp_path / 'trans.txt'
        trans_file.write_text('This is about machine learning algorithms')

        history_file.write_text(f'[{{"id": "1", "title": "Video", "file_path": "{trans_file}"}}]')

        with patch('whisper_scribe.services.history.get_history_file') as mock_file:
            mock_file.return_value = history_file
            items, total = get_history(search='machine learning')

        assert total == 1

    def test_pagination(self, tmp_path):
        history_file = tmp_path / 'history.json'
        items_data = [{"id": str(i), "title": f"Item {i}"} for i in range(10)]
        history_file.write_text(json.dumps(items_data))

        with patch('whisper_scribe.services.history.get_history_file') as mock_file:
            mock_file.return_value = history_file
            items, total = get_history(limit=3, offset=2)

        assert total == 10
        assert len(items) == 3
        assert items[0]['id'] == '2'


class TestGetHistoryItem:
    def test_finds_item(self, tmp_path):
        history_file = tmp_path / 'history.json'
        history_file.write_text('[{"id": "123", "title": "Test"}]')

        with patch('whisper_scribe.services.history.get_history_file') as mock_file:
            mock_file.return_value = history_file
            result = get_history_item('123')

        assert result is not None
        assert result['title'] == 'Test'

    def test_returns_none_when_not_found(self, tmp_path):
        history_file = tmp_path / 'history.json'
        history_file.write_text('[{"id": "123", "title": "Test"}]')

        with patch('whisper_scribe.services.history.get_history_file') as mock_file:
            mock_file.return_value = history_file
            result = get_history_item('nonexistent')

        assert result is None


class TestDeleteHistoryItem:
    def test_deletes_item(self, tmp_path):
        history_file = tmp_path / 'history.json'
        history_file.write_text('[{"id": "123", "title": "Test"}, {"id": "456", "title": "Other"}]')

        with patch('whisper_scribe.services.history.get_history_file') as mock_file:
            mock_file.return_value = history_file
            result = delete_history_item('123')

        assert result is True
        saved = json.loads(history_file.read_text())
        assert len(saved) == 1
        assert saved[0]['id'] == '456'

    def test_returns_false_when_not_found(self, tmp_path):
        history_file = tmp_path / 'history.json'
        history_file.write_text('[{"id": "123", "title": "Test"}]')

        with patch('whisper_scribe.services.history.get_history_file') as mock_file:
            mock_file.return_value = history_file
            result = delete_history_item('nonexistent')

        assert result is False


class TestClearHistory:
    def test_clears_all(self, tmp_path):
        history_file = tmp_path / 'history.json'
        history_file.write_text('[{"id": "123", "title": "Test"}]')

        with patch('whisper_scribe.services.history.get_history_file') as mock_file:
            mock_file.return_value = history_file
            clear_history()

        saved = json.loads(history_file.read_text())
        assert saved == []


class TestGetTranscriptionText:
    def test_reads_plain_text(self, tmp_path):
        trans_file = tmp_path / 'trans.txt'
        trans_file.write_text('This is the transcription content.')

        result = get_transcription_text(str(trans_file))
        assert result == 'This is the transcription content.'

    def test_skips_header(self, tmp_path):
        trans_file = tmp_path / 'trans.txt'
        trans_file.write_text('Title: My Video\n==================================================\n\nActual content here.')

        result = get_transcription_text(str(trans_file))
        assert result == 'Actual content here.'

    def test_returns_none_for_missing_file(self):
        result = get_transcription_text('/nonexistent/path.txt')
        assert result is None

    def test_returns_none_on_error(self, tmp_path):
        # Create a directory instead of file to cause an error
        dir_path = tmp_path / 'not_a_file'
        dir_path.mkdir()

        result = get_transcription_text(str(dir_path))
        assert result is None


class TestUpdateHistoryItem:
    def test_updates_existing_item(self, tmp_path):
        history_file = tmp_path / 'history.json'
        history_file.write_text('[{"id": "123", "title": "Test", "analysis": null}]')

        with patch('whisper_scribe.services.history.get_history_file') as mock_file:
            mock_file.return_value = history_file
            result = update_history_item('123', analysis={'summary': 'Test summary'})

        assert result is not None
        assert result['analysis']['summary'] == 'Test summary'

        saved = json.loads(history_file.read_text())
        assert saved[0]['analysis']['summary'] == 'Test summary'

    def test_updates_multiple_fields(self, tmp_path):
        history_file = tmp_path / 'history.json'
        history_file.write_text('[{"id": "123", "title": "Test"}]')

        with patch('whisper_scribe.services.history.get_history_file') as mock_file:
            mock_file.return_value = history_file
            result = update_history_item('123',
                analysis={'summary': 'Summary'},
                translations={'Spanish': 'Hola'},
                formatted_text='## Formatted'
            )

        assert result is not None
        assert result['analysis']['summary'] == 'Summary'
        assert result['translations']['Spanish'] == 'Hola'
        assert result['formatted_text'] == '## Formatted'

    def test_returns_none_when_not_found(self, tmp_path):
        history_file = tmp_path / 'history.json'
        history_file.write_text('[{"id": "123", "title": "Test"}]')

        with patch('whisper_scribe.services.history.get_history_file') as mock_file:
            mock_file.return_value = history_file
            result = update_history_item('nonexistent', analysis={'summary': 'Test'})

        assert result is None

    def test_preserves_other_items(self, tmp_path):
        history_file = tmp_path / 'history.json'
        history_file.write_text('[{"id": "123", "title": "Test"}, {"id": "456", "title": "Other"}]')

        with patch('whisper_scribe.services.history.get_history_file') as mock_file:
            mock_file.return_value = history_file
            update_history_item('123', analysis={'summary': 'Updated'})

        saved = json.loads(history_file.read_text())
        assert len(saved) == 2
        assert saved[0]['analysis']['summary'] == 'Updated'
        assert saved[1]['id'] == '456'
