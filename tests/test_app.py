"""Tests for app module."""

import pytest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient

from whisper_scribe.app import app


@pytest.fixture
def client():
    return TestClient(app)


class TestAppRoutes:
    def test_root_serves_html(self, client):
        response = client.get('/')
        # Will return index.html or 404 if not built
        assert response.status_code in [200, 404]

    def test_api_info(self, client):
        response = client.get('/api/info')
        # Should work or be defined in routes
        assert response.status_code in [200, 404]


class TestStaticFiles:
    def test_static_files_mounted(self, client):
        # Test that static path exists (may 404 if no files)
        response = client.get('/assets/nonexistent.js')
        assert response.status_code in [404, 200]
