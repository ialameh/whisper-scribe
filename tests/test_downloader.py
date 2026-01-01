"""Tests for downloader service."""

import pytest
from unittest.mock import patch, MagicMock


class TestGetVideoInfo:
    def test_get_video_info_success(self):
        mock_info = {
            'id': 'abc123',
            'title': 'Test Video',
            'thumbnail': 'https://example.com/thumb.jpg',
            'duration': 330,  # 5:30
            'channel': 'Test Channel',
        }

        with patch('whisper_scribe.services.downloader.yt_dlp.YoutubeDL') as mock_ydl_class:
            mock_ydl = MagicMock()
            mock_ydl.__enter__ = MagicMock(return_value=mock_ydl)
            mock_ydl.__exit__ = MagicMock(return_value=False)
            mock_ydl.extract_info.return_value = mock_info
            mock_ydl_class.return_value = mock_ydl

            from whisper_scribe.services.downloader import get_video_info
            result = get_video_info('https://youtube.com/watch?v=abc123')

        assert result['video_id'] == 'abc123'
        assert result['title'] == 'Test Video'
        assert result['duration'] == '5:30'
        assert result['channel'] == 'Test Channel'

    def test_get_video_info_with_hours(self):
        mock_info = {
            'id': 'abc123',
            'title': 'Long Video',
            'thumbnail': 'https://example.com/thumb.jpg',
            'duration': 3723,  # 1:02:03
            'channel': 'Test Channel',
        }

        with patch('whisper_scribe.services.downloader.yt_dlp.YoutubeDL') as mock_ydl_class:
            mock_ydl = MagicMock()
            mock_ydl.__enter__ = MagicMock(return_value=mock_ydl)
            mock_ydl.__exit__ = MagicMock(return_value=False)
            mock_ydl.extract_info.return_value = mock_info
            mock_ydl_class.return_value = mock_ydl

            from whisper_scribe.services.downloader import get_video_info
            result = get_video_info('https://youtube.com/watch?v=abc123')

        assert result['duration'] == '1:02:03'

    def test_get_video_info_uses_uploader_fallback(self):
        mock_info = {
            'id': 'abc123',
            'title': 'Test Video',
            'thumbnail': '',
            'duration': 60,
            'uploader': 'Uploader Name',
        }

        with patch('whisper_scribe.services.downloader.yt_dlp.YoutubeDL') as mock_ydl_class:
            mock_ydl = MagicMock()
            mock_ydl.__enter__ = MagicMock(return_value=mock_ydl)
            mock_ydl.__exit__ = MagicMock(return_value=False)
            mock_ydl.extract_info.return_value = mock_info
            mock_ydl_class.return_value = mock_ydl

            from whisper_scribe.services.downloader import get_video_info
            result = get_video_info('https://youtube.com/watch?v=abc123')

        assert result['channel'] == 'Uploader Name'


class TestDownloadAudio:
    def test_download_audio_success(self, tmp_path):
        mock_info = {
            'id': 'abc123',
            'title': 'Test Video',
            'thumbnail': 'https://example.com/thumb.jpg',
            'duration': 180,
            'channel': 'Test Channel',
        }

        with patch('whisper_scribe.services.downloader.yt_dlp.YoutubeDL') as mock_ydl_class:
            mock_ydl = MagicMock()
            mock_ydl.__enter__ = MagicMock(return_value=mock_ydl)
            mock_ydl.__exit__ = MagicMock(return_value=False)
            mock_ydl.extract_info.return_value = mock_info
            mock_ydl_class.return_value = mock_ydl

            from whisper_scribe.services.downloader import download_audio
            file_path, title, video_info = download_audio('https://youtube.com/watch?v=abc123', str(tmp_path))

        assert 'abc123.mp3' in file_path
        assert title == 'Test Video'
        assert video_info['video_id'] == 'abc123'
        assert video_info['duration'] == '3:00'

    def test_download_audio_with_hours(self, tmp_path):
        mock_info = {
            'id': 'xyz789',
            'title': 'Long Video',
            'thumbnail': '',
            'duration': 7325,  # 2:02:05
            'channel': 'Channel',
        }

        with patch('whisper_scribe.services.downloader.yt_dlp.YoutubeDL') as mock_ydl_class:
            mock_ydl = MagicMock()
            mock_ydl.__enter__ = MagicMock(return_value=mock_ydl)
            mock_ydl.__exit__ = MagicMock(return_value=False)
            mock_ydl.extract_info.return_value = mock_info
            mock_ydl_class.return_value = mock_ydl

            from whisper_scribe.services.downloader import download_audio
            _, _, video_info = download_audio('https://youtube.com/watch?v=xyz789', str(tmp_path))

        assert video_info['duration'] == '2:02:05'

    def test_download_audio_with_progress_callback(self, tmp_path):
        mock_info = {
            'id': 'abc123',
            'title': 'Test Video',
            'duration': 60,
            'channel': 'Channel',
        }
        progress_values = []

        def callback(percent, msg):
            progress_values.append((percent, msg))

        with patch('whisper_scribe.services.downloader.yt_dlp.YoutubeDL') as mock_ydl_class:
            mock_ydl = MagicMock()
            mock_ydl.__enter__ = MagicMock(return_value=mock_ydl)
            mock_ydl.__exit__ = MagicMock(return_value=False)
            mock_ydl.extract_info.return_value = mock_info
            mock_ydl_class.return_value = mock_ydl

            # Capture the progress hook
            def capture_opts(opts):
                progress_hook = opts['progress_hooks'][0]
                # Simulate downloading progress
                progress_hook({'status': 'downloading', 'total_bytes': 1000, 'downloaded_bytes': 500})
                progress_hook({'status': 'finished'})
                mock_ydl.extract_info.return_value = mock_info
                return mock_ydl

            mock_ydl_class.side_effect = lambda opts: capture_opts(opts) or mock_ydl

            from whisper_scribe.services.downloader import download_audio
            download_audio('https://youtube.com/watch?v=abc123', str(tmp_path), progress_callback=callback)

        assert len(progress_values) >= 2  # At least downloading and finished callbacks
