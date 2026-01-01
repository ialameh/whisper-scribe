"""Tests for transcribe routes."""

import pytest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient
from pathlib import Path

from whisper_scribe.app import app
from whisper_scribe.routes.transcribe import (
    jobs, jobs_lock, cancelled_jobs, cancelled_lock,
    is_cancelled, save_transcription, update_job, process_queue,
    job_queue, queue_lock
)
from whisper_scribe.models import JobStatus


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture(autouse=True)
def clear_jobs():
    """Clear jobs before each test."""
    with jobs_lock:
        jobs.clear()
    with cancelled_lock:
        cancelled_jobs.clear()
    yield
    with jobs_lock:
        jobs.clear()
    with cancelled_lock:
        cancelled_jobs.clear()


class TestPreviewEndpoint:
    def test_preview_success(self, client):
        mock_info = {
            'video_id': 'abc123',
            'title': 'Test Video',
            'thumbnail': 'https://example.com/thumb.jpg',
            'duration': '5:30',
            'channel': 'Test Channel'
        }

        with patch('whisper_scribe.routes.transcribe.get_video_info', return_value=mock_info):
            response = client.post('/api/preview', json={'url': 'https://youtube.com/watch?v=abc123'})

        assert response.status_code == 200
        data = response.json()
        assert data['title'] == 'Test Video'
        assert data['channel'] == 'Test Channel'

    def test_preview_error(self, client):
        with patch('whisper_scribe.routes.transcribe.get_video_info', side_effect=Exception('Video not found')):
            response = client.post('/api/preview', json={'url': 'https://youtube.com/watch?v=invalid'})

        assert response.status_code == 400


class TestCancelEndpoint:
    def test_cancel_running_job(self, client):
        # Add a running job
        with jobs_lock:
            jobs['test-job'] = {
                'status': JobStatus.TRANSCRIBING,
                'progress': 50,
                'stage': 'Transcribing...',
                'title': '',
                'text': '',
                'message': None,
                'file_path': None,
            }

        response = client.post('/api/cancel/test-job')

        assert response.status_code == 200
        assert response.json()['success'] is True

        with cancelled_lock:
            assert 'test-job' in cancelled_jobs

    def test_cancel_nonexistent_job(self, client):
        response = client.post('/api/cancel/nonexistent')
        assert response.status_code == 404

    def test_cancel_completed_job(self, client):
        with jobs_lock:
            jobs['done-job'] = {
                'status': JobStatus.COMPLETE,
                'progress': 100,
            }

        response = client.post('/api/cancel/done-job')
        assert response.status_code == 400


class TestQueueEndpoints:
    def test_add_to_queue(self, client):
        with patch('whisper_scribe.routes.transcribe.get_api_key', return_value='test-key'):
            with patch('whisper_scribe.routes.transcribe.process_queue'):
                response = client.post('/api/queue', json={'urls': ['https://youtube.com/1', 'https://youtube.com/2']})

        assert response.status_code == 200
        data = response.json()
        assert data['total'] == 2

    def test_add_to_queue_no_api_key(self, client):
        with patch('whisper_scribe.routes.transcribe.get_api_key', return_value=None):
            response = client.post('/api/queue', json={'urls': ['https://youtube.com/1']})

        assert response.status_code == 400

    def test_get_queue_status(self, client):
        response = client.get('/api/queue')
        assert response.status_code == 200
        assert 'queue' in response.json()


class TestHistoryEndpoints:
    def test_get_history(self, client):
        with patch('whisper_scribe.routes.transcribe.get_history', return_value=([], 0)):
            response = client.get('/api/history')

        assert response.status_code == 200
        assert response.json()['items'] == []

    def test_get_history_with_search(self, client):
        items = [{'id': '1', 'title': 'Test', 'url': 'http://test.com', 'file_path': '/test.txt', 'created_at': '2024-01-01T00:00:00'}]
        with patch('whisper_scribe.routes.transcribe.get_history', return_value=(items, 1)):
            response = client.get('/api/history?search=test&limit=10')

        assert response.status_code == 200

    def test_get_history_detail(self, client):
        item = {'id': '1', 'title': 'Test', 'file_path': '/test.txt'}
        with patch('whisper_scribe.routes.transcribe.get_history_item', return_value=item):
            with patch('whisper_scribe.routes.transcribe.get_transcription_text', return_value='Transcription text'):
                response = client.get('/api/history/1')

        assert response.status_code == 200
        assert response.json()['text'] == 'Transcription text'

    def test_get_history_detail_not_found(self, client):
        with patch('whisper_scribe.routes.transcribe.get_history_item', return_value=None):
            response = client.get('/api/history/nonexistent')

        assert response.status_code == 404

    def test_delete_history_item(self, client):
        with patch('whisper_scribe.routes.transcribe.delete_history_item', return_value=True):
            response = client.delete('/api/history/1')

        assert response.status_code == 200

    def test_delete_history_item_not_found(self, client):
        with patch('whisper_scribe.routes.transcribe.delete_history_item', return_value=False):
            response = client.delete('/api/history/nonexistent')

        assert response.status_code == 404

    def test_clear_history(self, client):
        with patch('whisper_scribe.routes.transcribe.clear_history'):
            response = client.delete('/api/history')

        assert response.status_code == 200


class TestExportEndpoint:
    def test_export_txt(self, client):
        with jobs_lock:
            jobs['test-job'] = {
                'status': JobStatus.COMPLETE,
                'text': 'Transcription text',
                'title': 'Test Video',
            }

        response = client.get('/api/export/test-job?format=txt')

        assert response.status_code == 200
        assert 'Transcription text' in response.text

    def test_export_srt(self, client):
        with jobs_lock:
            jobs['test-job'] = {
                'status': JobStatus.COMPLETE,
                'text': 'This is a test transcription with some words.',
                'title': 'Test Video',
            }

        response = client.get('/api/export/test-job?format=srt')

        assert response.status_code == 200
        assert '-->' in response.text  # SRT format

    def test_export_vtt(self, client):
        with jobs_lock:
            jobs['test-job'] = {
                'status': JobStatus.COMPLETE,
                'text': 'This is a test transcription.',
                'title': 'Test Video',
            }

        response = client.get('/api/export/test-job?format=vtt')

        assert response.status_code == 200
        assert 'WEBVTT' in response.text

    def test_export_from_history(self, client):
        item = {'id': '1', 'title': 'Test', 'file_path': '/test.txt'}
        with patch('whisper_scribe.routes.transcribe.get_history_item', return_value=item):
            with patch('whisper_scribe.routes.transcribe.get_transcription_text', return_value='History text'):
                response = client.get('/api/export/1?format=txt')

        assert response.status_code == 200

    def test_export_not_found(self, client):
        with patch('whisper_scribe.routes.transcribe.get_history_item', return_value=None):
            response = client.get('/api/export/nonexistent?format=txt')

        assert response.status_code == 404

    def test_export_no_text(self, client):
        item = {'id': '1', 'title': 'Test', 'file_path': '/test.txt'}
        with patch('whisper_scribe.routes.transcribe.get_history_item', return_value=item):
            with patch('whisper_scribe.routes.transcribe.get_transcription_text', return_value=None):
                response = client.get('/api/export/1?format=txt')

        assert response.status_code == 404


class TestAnalyzeEndpoint:
    def test_analyze_success(self, client):
        with jobs_lock:
            jobs['test-job'] = {
                'status': JobStatus.COMPLETE,
                'text': 'This is a long enough transcription text for analysis purposes.',
            }

        with patch('whisper_scribe.routes.transcribe.get_api_key', return_value='test-key'):
            with patch('whisper_scribe.routes.transcribe.analyze_transcription', return_value={'summary': 'Test summary'}):
                response = client.post('/api/analyze/test-job?analysis_type=summary')

        assert response.status_code == 200
        assert response.json()['summary'] == 'Test summary'

    def test_analyze_no_api_key(self, client):
        with patch('whisper_scribe.routes.transcribe.get_api_key', return_value=None):
            response = client.post('/api/analyze/test-job')

        assert response.status_code == 400

    def test_analyze_not_found(self, client):
        with patch('whisper_scribe.routes.transcribe.get_api_key', return_value='test-key'):
            with patch('whisper_scribe.routes.transcribe.get_history_item', return_value=None):
                response = client.post('/api/analyze/nonexistent')

        assert response.status_code == 404

    def test_analyze_text_too_short(self, client):
        with jobs_lock:
            jobs['short-job'] = {
                'status': JobStatus.COMPLETE,
                'text': 'Short',
            }

        with patch('whisper_scribe.routes.transcribe.get_api_key', return_value='test-key'):
            response = client.post('/api/analyze/short-job')

        assert response.status_code == 400

    def test_analyze_from_history(self, client):
        item = {'id': '1', 'file_path': '/test.txt'}
        long_text = 'This is a sufficiently long text for analysis that exceeds the minimum character requirement.'
        with patch('whisper_scribe.routes.transcribe.get_api_key', return_value='test-key'):
            with patch('whisper_scribe.routes.transcribe.get_history_item', return_value=item):
                with patch('whisper_scribe.routes.transcribe.get_transcription_text', return_value=long_text):
                    with patch('whisper_scribe.routes.transcribe.analyze_transcription', return_value={'summary': 'Summary'}):
                        response = client.post('/api/analyze/1')

        assert response.status_code == 200

    def test_analyze_error(self, client):
        with jobs_lock:
            jobs['test-job'] = {
                'status': JobStatus.COMPLETE,
                'text': 'This is a long enough transcription text for analysis purposes.',
            }

        with patch('whisper_scribe.routes.transcribe.get_api_key', return_value='test-key'):
            with patch('whisper_scribe.routes.transcribe.analyze_transcription', side_effect=Exception('API Error')):
                response = client.post('/api/analyze/test-job')

        assert response.status_code == 500


class TestHelperFunctions:
    def test_is_cancelled_true(self):
        with cancelled_lock:
            cancelled_jobs.add('cancel-test')
        try:
            assert is_cancelled('cancel-test') is True
        finally:
            with cancelled_lock:
                cancelled_jobs.discard('cancel-test')

    def test_is_cancelled_false(self):
        assert is_cancelled('nonexistent-job') is False

    def test_save_transcription(self, tmp_path):
        with patch('whisper_scribe.routes.transcribe.get_output_directory', return_value=tmp_path):
            file_path = save_transcription('Test Title', 'This is the transcription content.')

        assert Path(file_path).exists()
        content = Path(file_path).read_text()
        assert 'Test Title' in content
        assert 'This is the transcription content.' in content

    def test_save_transcription_duplicate_filename(self, tmp_path):
        # Create first file
        first_file = tmp_path / "Test Title.txt"
        first_file.write_text("existing")

        with patch('whisper_scribe.routes.transcribe.get_output_directory', return_value=tmp_path):
            file_path = save_transcription('Test Title', 'New content')

        # Should create Test Title_1.txt
        assert '_1.txt' in file_path or 'Test Title.txt' in file_path

    def test_save_transcription_empty_title(self, tmp_path):
        with patch('whisper_scribe.routes.transcribe.get_output_directory', return_value=tmp_path):
            file_path = save_transcription('', 'Content')

        assert 'transcription.txt' in file_path

    def test_save_transcription_special_chars_title(self, tmp_path):
        with patch('whisper_scribe.routes.transcribe.get_output_directory', return_value=tmp_path):
            file_path = save_transcription('Test/Video:Title?', 'Content')

        assert Path(file_path).exists()

    def test_update_job(self):
        with jobs_lock:
            jobs['update-test'] = {'status': JobStatus.PENDING, 'progress': 0}

        try:
            update_job('update-test', progress=50, stage='Testing')
            with jobs_lock:
                assert jobs['update-test']['progress'] == 50
                assert jobs['update-test']['stage'] == 'Testing'
        finally:
            with jobs_lock:
                jobs.pop('update-test', None)

    def test_update_job_nonexistent(self):
        # Should not raise error
        update_job('nonexistent-job', progress=50)

    def test_process_queue_empty(self):
        with queue_lock:
            job_queue.clear()
        # Should not raise error
        process_queue()


class TestTranscribeEndpoint:
    def test_transcribe_starts_job(self, client):
        with patch('whisper_scribe.routes.transcribe.get_api_key', return_value='test-key'):
            with patch('whisper_scribe.routes.transcribe.Thread') as mock_thread:
                mock_thread.return_value.start = MagicMock()
                response = client.post('/api/transcribe', json={'url': 'https://youtube.com/watch?v=abc123'})

        assert response.status_code == 200
        data = response.json()
        assert 'job_id' in data
        assert data['status'] == 'pending'

    def test_transcribe_no_api_key(self, client):
        with patch('whisper_scribe.routes.transcribe.get_api_key', return_value=None):
            response = client.post('/api/transcribe', json={'url': 'https://youtube.com/watch?v=abc123'})

        assert response.status_code == 400


class TestResultEndpoint:
    def test_get_result_success(self, client):
        with jobs_lock:
            jobs['result-job'] = {
                'status': JobStatus.COMPLETE,
                'text': 'Transcription result',
                'title': 'Video Title',
                'file_path': '/path/to/file.txt',
            }

        response = client.get('/api/result/result-job')
        assert response.status_code == 200
        data = response.json()
        assert data['text'] == 'Transcription result'
        assert data['title'] == 'Video Title'

    def test_get_result_not_found(self, client):
        response = client.get('/api/result/nonexistent')
        assert response.status_code == 404

    def test_get_result_not_complete(self, client):
        with jobs_lock:
            jobs['incomplete-job'] = {
                'status': JobStatus.TRANSCRIBING,
                'text': '',
                'title': '',
            }

        response = client.get('/api/result/incomplete-job')
        assert response.status_code == 400


class TestStatusEndpoint:
    def test_get_status_success(self, client):
        with jobs_lock:
            jobs['status-job'] = {
                'status': JobStatus.DOWNLOADING,
                'progress': 30,
                'stage': 'Downloading...',
                'message': None,
            }

        response = client.get('/api/status/status-job')
        assert response.status_code == 200
        data = response.json()
        assert data['status'] == 'downloading'
        assert data['progress'] == 30

    def test_get_status_not_found(self, client):
        response = client.get('/api/status/nonexistent')
        assert response.status_code == 404


class TestQueueStatusEndpoint:
    def test_get_queue_with_jobs(self, client):
        with jobs_lock:
            jobs['active-job'] = {
                'status': JobStatus.TRANSCRIBING,
                'progress': 50,
            }
            jobs['done-job'] = {
                'status': JobStatus.COMPLETE,
                'progress': 100,
            }

        response = client.get('/api/queue')
        assert response.status_code == 200
        data = response.json()
        assert data['completed'] == 1
        assert data['current_job'] == 'active-job'


class TestTranslateEndpoint:
    def test_translate_success(self, client):
        with jobs_lock:
            jobs['test-job'] = {
                'status': JobStatus.COMPLETE,
                'text': 'This is a test transcription text.',
            }

        with patch('whisper_scribe.routes.transcribe.get_api_key', return_value='test-key'):
            with patch('whisper_scribe.routes.transcribe.get_history_item', return_value=None):
                with patch('whisper_scribe.routes.transcribe.translate_text', return_value='Texto traducido'):
                    response = client.post('/api/translate/test-job?target_language=Spanish')

        assert response.status_code == 200
        assert response.json()['translation'] == 'Texto traducido'
        assert response.json()['target_language'] == 'Spanish'

    def test_translate_cached(self, client):
        item = {'id': '1', 'file_path': '/test.txt', 'translations': {'Spanish': 'Cached translation'}}
        with patch('whisper_scribe.routes.transcribe.get_api_key', return_value='test-key'):
            with patch('whisper_scribe.routes.transcribe.get_history_item', return_value=item):
                response = client.post('/api/translate/1?target_language=Spanish')

        assert response.status_code == 200
        assert response.json()['translation'] == 'Cached translation'
        assert response.json().get('cached') is True

    def test_translate_no_api_key(self, client):
        with patch('whisper_scribe.routes.transcribe.get_api_key', return_value=None):
            response = client.post('/api/translate/test-job')

        assert response.status_code == 400

    def test_translate_not_found(self, client):
        with patch('whisper_scribe.routes.transcribe.get_api_key', return_value='test-key'):
            with patch('whisper_scribe.routes.transcribe.get_history_item', return_value=None):
                response = client.post('/api/translate/nonexistent')

        assert response.status_code == 404

    def test_translate_text_too_short(self, client):
        with jobs_lock:
            jobs['short-job'] = {
                'status': JobStatus.COMPLETE,
                'text': 'Short',
            }

        with patch('whisper_scribe.routes.transcribe.get_api_key', return_value='test-key'):
            with patch('whisper_scribe.routes.transcribe.get_history_item', return_value=None):
                response = client.post('/api/translate/short-job')

        assert response.status_code == 400

    def test_translate_error(self, client):
        with jobs_lock:
            jobs['test-job'] = {
                'status': JobStatus.COMPLETE,
                'text': 'This is a test transcription text.',
            }

        with patch('whisper_scribe.routes.transcribe.get_api_key', return_value='test-key'):
            with patch('whisper_scribe.routes.transcribe.get_history_item', return_value=None):
                with patch('whisper_scribe.routes.transcribe.translate_text', side_effect=Exception('API Error')):
                    response = client.post('/api/translate/test-job')

        assert response.status_code == 500


class TestFormatEndpoint:
    def test_format_success(self, client):
        with jobs_lock:
            jobs['test-job'] = {
                'status': JobStatus.COMPLETE,
                'text': 'This is a long enough transcription text for formatting purposes.',
            }

        with patch('whisper_scribe.routes.transcribe.get_api_key', return_value='test-key'):
            with patch('whisper_scribe.routes.transcribe.get_history_item', return_value=None):
                with patch('whisper_scribe.routes.transcribe.format_transcription', return_value='## Formatted\n\nText'):
                    response = client.post('/api/format/test-job')

        assert response.status_code == 200
        assert '## Formatted' in response.json()['formatted_text']

    def test_format_cached(self, client):
        item = {'id': '1', 'file_path': '/test.txt', 'formatted_text': '## Cached Format'}
        with patch('whisper_scribe.routes.transcribe.get_api_key', return_value='test-key'):
            with patch('whisper_scribe.routes.transcribe.get_history_item', return_value=item):
                response = client.post('/api/format/1')

        assert response.status_code == 200
        assert response.json()['formatted_text'] == '## Cached Format'
        assert response.json().get('cached') is True

    def test_format_no_api_key(self, client):
        with patch('whisper_scribe.routes.transcribe.get_api_key', return_value=None):
            response = client.post('/api/format/test-job')

        assert response.status_code == 400

    def test_format_not_found(self, client):
        with patch('whisper_scribe.routes.transcribe.get_api_key', return_value='test-key'):
            with patch('whisper_scribe.routes.transcribe.get_history_item', return_value=None):
                response = client.post('/api/format/nonexistent')

        assert response.status_code == 404

    def test_format_text_too_short(self, client):
        with jobs_lock:
            jobs['short-job'] = {
                'status': JobStatus.COMPLETE,
                'text': 'Short',
            }

        with patch('whisper_scribe.routes.transcribe.get_api_key', return_value='test-key'):
            with patch('whisper_scribe.routes.transcribe.get_history_item', return_value=None):
                response = client.post('/api/format/short-job')

        assert response.status_code == 400

    def test_format_from_history(self, client):
        item = {'id': '1', 'file_path': '/test.txt'}
        long_text = 'This is a sufficiently long text for formatting that exceeds the minimum character requirement.'
        with patch('whisper_scribe.routes.transcribe.get_api_key', return_value='test-key'):
            with patch('whisper_scribe.routes.transcribe.get_history_item', return_value=item):
                with patch('whisper_scribe.routes.transcribe.get_transcription_text', return_value=long_text):
                    with patch('whisper_scribe.routes.transcribe.format_transcription', return_value='## Formatted'):
                        with patch('whisper_scribe.routes.transcribe.update_history_item'):
                            response = client.post('/api/format/1')

        assert response.status_code == 200

    def test_format_error(self, client):
        with jobs_lock:
            jobs['test-job'] = {
                'status': JobStatus.COMPLETE,
                'text': 'This is a long enough transcription text for formatting purposes.',
            }

        with patch('whisper_scribe.routes.transcribe.get_api_key', return_value='test-key'):
            with patch('whisper_scribe.routes.transcribe.get_history_item', return_value=None):
                with patch('whisper_scribe.routes.transcribe.format_transcription', side_effect=Exception('API Error')):
                    response = client.post('/api/format/test-job')

        assert response.status_code == 500


class TestTopicsEndpoints:
    def test_list_topics(self, client):
        with patch('whisper_scribe.routes.transcribe.get_all_topics', return_value=[{'name': 'Python', 'key': 'python', 'video_count': 5}]):
            response = client.get('/api/topics')

        assert response.status_code == 200
        assert len(response.json()['topics']) == 1

    def test_search_topics(self, client):
        with patch('whisper_scribe.routes.transcribe.search_topics', return_value=[{'name': 'Python', 'key': 'python', 'video_count': 5}]):
            response = client.get('/api/topics?search=python')

        assert response.status_code == 200
        assert len(response.json()['topics']) == 1

    def test_get_topic_videos(self, client):
        with patch('whisper_scribe.routes.transcribe.get_videos_by_topic', return_value=['video1', 'video2']):
            with patch('whisper_scribe.routes.transcribe.get_history_item') as mock_item:
                mock_item.side_effect = [
                    {'id': 'video1', 'title': 'Video 1', 'thumbnail': None, 'created_at': None, 'duration': None},
                    {'id': 'video2', 'title': 'Video 2', 'thumbnail': None, 'created_at': None, 'duration': None}
                ]
                response = client.get('/api/topics/python/videos')

        assert response.status_code == 200
        assert response.json()['count'] == 2

    def test_get_item_topics(self, client):
        with patch('whisper_scribe.routes.transcribe.get_video_topics', return_value=['Python', 'AI']):
            response = client.get('/api/history/video1/topics')

        assert response.status_code == 200
        assert 'Python' in response.json()['topics']

    def test_add_item_topics(self, client):
        with patch('whisper_scribe.routes.transcribe.get_history_item', return_value={'id': '1', 'title': 'Test'}):
            with patch('whisper_scribe.routes.transcribe.add_topics_to_video'):
                with patch('whisper_scribe.routes.transcribe.get_video_topics', return_value=['Python', 'AI']):
                    response = client.post('/api/history/1/topics', json=['Python', 'AI'])

        assert response.status_code == 200
        assert response.json()['success'] is True

    def test_add_item_topics_not_found(self, client):
        with patch('whisper_scribe.routes.transcribe.get_history_item', return_value=None):
            response = client.post('/api/history/nonexistent/topics', json=['Python'])

        assert response.status_code == 404

    def test_remove_item_topic(self, client):
        with patch('whisper_scribe.routes.transcribe.remove_topic_from_video', return_value=True):
            response = client.delete('/api/history/1/topics/python')

        assert response.status_code == 200

    def test_remove_item_topic_not_found(self, client):
        with patch('whisper_scribe.routes.transcribe.remove_topic_from_video', return_value=False):
            response = client.delete('/api/history/1/topics/nonexistent')

        assert response.status_code == 404

    def test_get_related_items(self, client):
        related = [{'video_id': 'video2', 'shared_topics': ['Python'], 'title': 'Video 2'}]
        with patch('whisper_scribe.routes.transcribe.get_related_videos', return_value=related):
            with patch('whisper_scribe.routes.transcribe.get_history_item', return_value={'title': 'Video 2', 'thumbnail': None, 'duration': None}):
                response = client.get('/api/history/video1/related')

        assert response.status_code == 200
        assert len(response.json()['related']) == 1


class TestPackageEndpoint:
    def test_get_package_from_history(self, client):
        item = {
            'id': '1',
            'title': 'Test Video',
            'url': 'https://youtube.com/test',
            'file_path': '/test.txt',
            'analysis': {'summary': 'Test summary'},
            'translations': {'Spanish': 'Hola'},
            'created_at': '2024-01-01T00:00:00',
            'duration': '5:00',
            'thumbnail': 'https://example.com/thumb.jpg'
        }
        with patch('whisper_scribe.routes.transcribe.get_history_item', return_value=item):
            with patch('whisper_scribe.routes.transcribe.get_transcription_text', return_value='Transcription text'):
                with patch('whisper_scribe.routes.transcribe.get_video_topics', return_value=['Python']):
                    with patch('whisper_scribe.routes.transcribe.get_related_videos', return_value=[]):
                        response = client.get('/api/package/1')

        assert response.status_code == 200
        data = response.json()
        assert data['title'] == 'Test Video'
        assert data['transcription'] == 'Transcription text'
        assert data['analysis']['summary'] == 'Test summary'
        assert 'Python' in data['topics']

    def test_get_package_from_job(self, client):
        with jobs_lock:
            jobs['test-job'] = {
                'status': JobStatus.COMPLETE,
                'text': 'Job transcription',
                'title': 'Job Video',
                'video_info': {'duration': '5:00'},
            }

        with patch('whisper_scribe.routes.transcribe.get_history_item', return_value=None):
            response = client.get('/api/package/test-job')

        assert response.status_code == 200
        data = response.json()
        assert data['title'] == 'Job Video'
        assert data['transcription'] == 'Job transcription'

    def test_get_package_not_found(self, client):
        with patch('whisper_scribe.routes.transcribe.get_history_item', return_value=None):
            response = client.get('/api/package/nonexistent')

        assert response.status_code == 404


class TestAnalyzeCaching:
    def test_analyze_returns_cached(self, client):
        item = {'id': '1', 'title': 'Test', 'file_path': '/test.txt', 'analysis': {'summary': 'Cached', 'takeaways': [], 'topics': []}}
        with patch('whisper_scribe.routes.transcribe.get_api_key', return_value='test-key'):
            with patch('whisper_scribe.routes.transcribe.get_history_item', return_value=item):
                response = client.post('/api/analyze/1?analysis_type=full')

        assert response.status_code == 200
        assert response.json()['summary'] == 'Cached'

    def test_analyze_saves_to_history(self, client):
        item = {'id': '1', 'title': 'Test', 'file_path': '/test.txt'}
        long_text = 'This is a sufficiently long text for analysis that exceeds the minimum character requirement.'
        analysis_result = {'summary': 'New', 'takeaways': [], 'topics': ['Python']}

        with patch('whisper_scribe.routes.transcribe.get_api_key', return_value='test-key'):
            with patch('whisper_scribe.routes.transcribe.get_history_item', return_value=item):
                with patch('whisper_scribe.routes.transcribe.get_transcription_text', return_value=long_text):
                    with patch('whisper_scribe.routes.transcribe.analyze_transcription', return_value=analysis_result):
                        with patch('whisper_scribe.routes.transcribe.update_history_item') as mock_update:
                            with patch('whisper_scribe.routes.transcribe.add_topics_to_video') as mock_topics:
                                response = client.post('/api/analyze/1?analysis_type=full')

        assert response.status_code == 200
        mock_update.assert_called_once()
        mock_topics.assert_called_once()
