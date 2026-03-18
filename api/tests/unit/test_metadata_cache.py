"""Unit tests for the TTL metadata cache."""

import time
import pytest

from src.core.metadata_cache import MetadataCache


class TestMetadataCache:
    def test_miss_on_empty_cache(self):
        cache = MetadataCache()
        assert cache.get("https://youtube.com/watch?v=abc") is None

    def test_set_and_get(self):
        cache = MetadataCache()
        obj = {"title": "Test Video"}
        cache.set("https://youtube.com/watch?v=abc", obj)
        assert cache.get("https://youtube.com/watch?v=abc") is obj

    def test_expired_entry_returns_none(self):
        cache = MetadataCache(ttl_seconds=0.05)
        cache.set("https://youtube.com/watch?v=abc", "data")
        time.sleep(0.1)
        assert cache.get("https://youtube.com/watch?v=abc") is None

    def test_invalidate_removes_entry(self):
        cache = MetadataCache()
        cache.set("https://youtube.com/watch?v=abc", "data")
        cache.invalidate("https://youtube.com/watch?v=abc")
        assert cache.get("https://youtube.com/watch?v=abc") is None

    def test_invalidate_nonexistent_key_is_safe(self):
        cache = MetadataCache()
        cache.invalidate("https://youtube.com/watch?v=nope")  # no exception

    def test_size_reflects_entries(self):
        cache = MetadataCache()
        assert cache.size() == 0
        cache.set("url1", "a")
        cache.set("url2", "b")
        assert cache.size() == 2

    def test_overwrite_resets_ttl(self):
        cache = MetadataCache(ttl_seconds=0.1)
        cache.set("url", "v1")
        time.sleep(0.08)
        cache.set("url", "v2")  # refresh
        time.sleep(0.06)
        # total 0.14s since first set but only 0.06s since refresh → still valid
        assert cache.get("url") == "v2"

    def test_expired_entry_shrinks_size_after_get(self):
        cache = MetadataCache(ttl_seconds=0.05)
        cache.set("url", "v")
        time.sleep(0.1)
        cache.get("url")  # triggers eviction
        assert cache.size() == 0
