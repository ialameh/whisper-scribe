"""Tests for topics service."""

import pytest
import json
from pathlib import Path
from unittest.mock import patch, MagicMock

from whisper_scribe.services.topics import (
    get_topics_file,
    load_topics_db,
    save_topics_db,
    normalize_topic,
    add_topics_to_video,
    remove_topic_from_video,
    get_video_topics,
    get_all_topics,
    search_topics,
    get_videos_by_topic,
    get_related_videos,
    delete_video_topics,
)


@pytest.fixture
def mock_topics_file(tmp_path):
    """Create a temporary topics file."""
    topics_file = tmp_path / "topics.json"
    with patch('whisper_scribe.services.topics.get_topics_file', return_value=topics_file):
        yield topics_file


@pytest.fixture
def sample_db():
    """Sample topics database."""
    return {
        "topics": {
            "python": {
                "name": "Python",
                "video_ids": ["video1", "video2"],
                "created_at": "2024-01-01T00:00:00"
            },
            "machine learning": {
                "name": "Machine Learning",
                "video_ids": ["video1"],
                "created_at": "2024-01-01T00:00:00"
            },
            "web development": {
                "name": "Web Development",
                "video_ids": ["video2", "video3"],
                "created_at": "2024-01-01T00:00:00"
            }
        },
        "video_topics": {
            "video1": {"topics": ["python", "machine learning"], "title": "Video 1"},
            "video2": {"topics": ["python", "web development"], "title": "Video 2"},
            "video3": {"topics": ["web development"], "title": "Video 3"}
        }
    }


class TestGetTopicsFile:
    def test_returns_path(self):
        with patch('whisper_scribe.services.topics.get_config_dir') as mock_dir:
            mock_dir.return_value = Path("/test/config")
            result = get_topics_file()
            assert result == Path("/test/config/topics.json")


class TestLoadTopicsDb:
    def test_returns_empty_when_file_not_exists(self, mock_topics_file):
        result = load_topics_db()
        assert result == {"topics": {}, "video_topics": {}}

    def test_loads_existing_file(self, mock_topics_file, sample_db):
        mock_topics_file.write_text(json.dumps(sample_db))
        result = load_topics_db()
        assert result == sample_db

    def test_returns_empty_on_json_error(self, mock_topics_file):
        mock_topics_file.write_text("invalid json")
        result = load_topics_db()
        assert result == {"topics": {}, "video_topics": {}}


class TestSaveTopicsDb:
    def test_saves_db_to_file(self, mock_topics_file, sample_db):
        save_topics_db(sample_db)
        saved = json.loads(mock_topics_file.read_text())
        assert saved == sample_db


class TestNormalizeTopic:
    def test_normalizes_topic(self):
        assert normalize_topic("  Python  ") == "python"
        assert normalize_topic("Machine Learning") == "machine learning"
        assert normalize_topic("WEB") == "web"


class TestAddTopicsToVideo:
    def test_adds_new_topics(self, mock_topics_file):
        add_topics_to_video("video1", ["Python", "AI"], "Test Video")

        db = load_topics_db()
        assert "python" in db["topics"]
        assert "ai" in db["topics"]
        assert "video1" in db["topics"]["python"]["video_ids"]
        assert "video1" in db["video_topics"]
        assert db["video_topics"]["video1"]["title"] == "Test Video"

    def test_adds_to_existing_topic(self, mock_topics_file, sample_db):
        mock_topics_file.write_text(json.dumps(sample_db))

        add_topics_to_video("video4", ["Python"], "Video 4")

        db = load_topics_db()
        assert "video4" in db["topics"]["python"]["video_ids"]

    def test_skips_empty_topics(self, mock_topics_file):
        add_topics_to_video("video1", ["Python", "", "  "], "Test")

        db = load_topics_db()
        assert len(db["topics"]) == 1
        assert "python" in db["topics"]

    def test_does_not_duplicate_video_in_topic(self, mock_topics_file, sample_db):
        mock_topics_file.write_text(json.dumps(sample_db))

        add_topics_to_video("video1", ["Python"], "Video 1")

        db = load_topics_db()
        assert db["topics"]["python"]["video_ids"].count("video1") == 1


class TestRemoveTopicFromVideo:
    def test_removes_topic(self, mock_topics_file, sample_db):
        mock_topics_file.write_text(json.dumps(sample_db))

        result = remove_topic_from_video("video1", "Python")

        assert result is True
        db = load_topics_db()
        assert "python" not in db["video_topics"]["video1"]["topics"]

    def test_removes_topic_entirely_when_no_videos(self, mock_topics_file, sample_db):
        mock_topics_file.write_text(json.dumps(sample_db))

        remove_topic_from_video("video1", "Machine Learning")

        db = load_topics_db()
        assert "machine learning" not in db["topics"]

    def test_returns_false_when_topic_not_found(self, mock_topics_file, sample_db):
        mock_topics_file.write_text(json.dumps(sample_db))

        result = remove_topic_from_video("video1", "NonExistent")

        assert result is False

    def test_returns_false_when_video_not_found(self, mock_topics_file, sample_db):
        mock_topics_file.write_text(json.dumps(sample_db))

        result = remove_topic_from_video("nonexistent", "Python")

        assert result is False


class TestGetVideoTopics:
    def test_gets_topics_for_video(self, mock_topics_file, sample_db):
        mock_topics_file.write_text(json.dumps(sample_db))

        topics = get_video_topics("video1")

        assert "Python" in topics
        assert "Machine Learning" in topics

    def test_returns_empty_for_unknown_video(self, mock_topics_file, sample_db):
        mock_topics_file.write_text(json.dumps(sample_db))

        topics = get_video_topics("unknown")

        assert topics == []

    def test_returns_key_as_fallback(self, mock_topics_file):
        db = {
            "topics": {},
            "video_topics": {
                "video1": {"topics": ["orphan_topic"], "title": "Test"}
            }
        }
        mock_topics_file.write_text(json.dumps(db))

        topics = get_video_topics("video1")

        assert topics == ["orphan_topic"]


class TestGetAllTopics:
    def test_gets_all_topics_sorted_by_count(self, mock_topics_file, sample_db):
        mock_topics_file.write_text(json.dumps(sample_db))

        topics = get_all_topics()

        assert len(topics) == 3
        # Python and Web Development both have 2 videos
        assert topics[0]["video_count"] >= topics[1]["video_count"]
        assert topics[1]["video_count"] >= topics[2]["video_count"]

    def test_returns_empty_when_no_topics(self, mock_topics_file):
        topics = get_all_topics()
        assert topics == []


class TestSearchTopics:
    def test_searches_by_key(self, mock_topics_file, sample_db):
        mock_topics_file.write_text(json.dumps(sample_db))

        results = search_topics("python")

        assert len(results) == 1
        assert results[0]["name"] == "Python"

    def test_searches_by_name(self, mock_topics_file, sample_db):
        mock_topics_file.write_text(json.dumps(sample_db))

        results = search_topics("Machine")

        assert len(results) == 1
        assert results[0]["name"] == "Machine Learning"

    def test_partial_match(self, mock_topics_file, sample_db):
        mock_topics_file.write_text(json.dumps(sample_db))

        results = search_topics("web")

        assert len(results) == 1
        assert results[0]["name"] == "Web Development"

    def test_returns_empty_for_no_match(self, mock_topics_file, sample_db):
        mock_topics_file.write_text(json.dumps(sample_db))

        results = search_topics("nonexistent")

        assert results == []


class TestGetVideosByTopic:
    def test_gets_videos_by_topic(self, mock_topics_file, sample_db):
        mock_topics_file.write_text(json.dumps(sample_db))

        videos = get_videos_by_topic("Python")

        assert "video1" in videos
        assert "video2" in videos

    def test_returns_empty_for_unknown_topic(self, mock_topics_file, sample_db):
        mock_topics_file.write_text(json.dumps(sample_db))

        videos = get_videos_by_topic("Unknown")

        assert videos == []


class TestGetRelatedVideos:
    def test_gets_related_videos(self, mock_topics_file, sample_db):
        mock_topics_file.write_text(json.dumps(sample_db))

        related = get_related_videos("video1", limit=5)

        assert len(related) > 0
        # video2 shares "python" with video1
        video_ids = [r["video_id"] for r in related]
        assert "video2" in video_ids

    def test_returns_empty_for_unknown_video(self, mock_topics_file, sample_db):
        mock_topics_file.write_text(json.dumps(sample_db))

        related = get_related_videos("unknown")

        assert related == []

    def test_respects_limit(self, mock_topics_file, sample_db):
        mock_topics_file.write_text(json.dumps(sample_db))

        related = get_related_videos("video1", limit=1)

        assert len(related) <= 1

    def test_includes_shared_topics(self, mock_topics_file, sample_db):
        mock_topics_file.write_text(json.dumps(sample_db))

        related = get_related_videos("video1")

        for r in related:
            assert "shared_topics" in r
            assert len(r["shared_topics"]) > 0


class TestDeleteVideoTopics:
    def test_deletes_all_video_topics(self, mock_topics_file, sample_db):
        mock_topics_file.write_text(json.dumps(sample_db))

        delete_video_topics("video1")

        db = load_topics_db()
        assert "video1" not in db["video_topics"]
        # video1 was removed from python topic
        assert "video1" not in db["topics"]["python"]["video_ids"]
        # machine learning should be deleted (video1 was only video)
        assert "machine learning" not in db["topics"]

    def test_does_nothing_for_unknown_video(self, mock_topics_file, sample_db):
        mock_topics_file.write_text(json.dumps(sample_db))
        original_db = json.loads(mock_topics_file.read_text())

        delete_video_topics("unknown")

        db = load_topics_db()
        assert db["video_topics"] == original_db["video_topics"]
