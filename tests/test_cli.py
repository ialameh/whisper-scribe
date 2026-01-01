"""Tests for CLI module."""

import pytest
from unittest.mock import patch, MagicMock
import sys


class TestCLI:
    def test_main_starts_server(self):
        with patch.object(sys, 'argv', ['whisper-scribe', '--no-browser']):
            with patch('whisper_scribe.__main__.uvicorn') as mock_uvicorn:
                from whisper_scribe.__main__ import main
                main()
                mock_uvicorn.run.assert_called_once_with(
                    "whisper_scribe.app:app",
                    host="127.0.0.1",
                    port=8000,
                    reload=False,
                    log_level="info"
                )

    def test_main_custom_port(self):
        with patch.object(sys, 'argv', ['whisper-scribe', '--port', '9000', '--no-browser']):
            with patch('whisper_scribe.__main__.uvicorn') as mock_uvicorn:
                from whisper_scribe.__main__ import main
                main()
                call_kwargs = mock_uvicorn.run.call_args[1]
                assert call_kwargs['port'] == 9000

    def test_main_custom_host(self):
        with patch.object(sys, 'argv', ['whisper-scribe', '--host', '0.0.0.0', '--no-browser']):
            with patch('whisper_scribe.__main__.uvicorn') as mock_uvicorn:
                from whisper_scribe.__main__ import main
                main()
                call_kwargs = mock_uvicorn.run.call_args[1]
                assert call_kwargs['host'] == '0.0.0.0'

    def test_main_reload_mode(self):
        with patch.object(sys, 'argv', ['whisper-scribe', '--reload', '--no-browser']):
            with patch('whisper_scribe.__main__.uvicorn') as mock_uvicorn:
                from whisper_scribe.__main__ import main
                main()
                call_kwargs = mock_uvicorn.run.call_args[1]
                assert call_kwargs['reload'] is True

    def test_main_opens_browser(self):
        with patch.object(sys, 'argv', ['whisper-scribe']):
            with patch('whisper_scribe.__main__.uvicorn'):
                with patch('whisper_scribe.__main__.Timer') as mock_timer:
                    from whisper_scribe.__main__ import main
                    main()
                    mock_timer.assert_called_once()
                    # Verify timer was started
                    mock_timer.return_value.start.assert_called_once()

    def test_open_browser_function(self):
        with patch('whisper_scribe.__main__.webbrowser.open') as mock_open:
            from whisper_scribe.__main__ import open_browser
            open_browser(8000)
            mock_open.assert_called_once_with("http://localhost:8000")

    def test_no_browser_for_non_localhost(self):
        with patch.object(sys, 'argv', ['whisper-scribe', '--host', '0.0.0.0']):
            with patch('whisper_scribe.__main__.uvicorn'):
                with patch('whisper_scribe.__main__.Timer') as mock_timer:
                    from whisper_scribe.__main__ import main
                    main()
                    # Timer should not be called for non-localhost hosts
                    mock_timer.assert_not_called()
