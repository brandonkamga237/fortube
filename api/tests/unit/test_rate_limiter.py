"""Unit tests for the sliding-window rate limiter."""

import time
import pytest
from unittest.mock import patch

from src.core.rate_limiter import RateLimiter


class TestRateLimiter:
    def test_allows_requests_within_limit(self):
        rl = RateLimiter(max_requests=3, window_seconds=60.0)
        assert rl.is_allowed("1.2.3.4") is True
        assert rl.is_allowed("1.2.3.4") is True
        assert rl.is_allowed("1.2.3.4") is True

    def test_blocks_when_limit_exceeded(self):
        rl = RateLimiter(max_requests=2, window_seconds=60.0)
        rl.is_allowed("1.2.3.4")
        rl.is_allowed("1.2.3.4")
        assert rl.is_allowed("1.2.3.4") is False

    def test_different_keys_are_independent(self):
        rl = RateLimiter(max_requests=1, window_seconds=60.0)
        assert rl.is_allowed("1.1.1.1") is True
        assert rl.is_allowed("2.2.2.2") is True
        assert rl.is_allowed("1.1.1.1") is False

    def test_window_expiry_allows_new_requests(self):
        rl = RateLimiter(max_requests=1, window_seconds=0.05)
        rl.is_allowed("1.2.3.4")
        assert rl.is_allowed("1.2.3.4") is False
        time.sleep(0.1)
        assert rl.is_allowed("1.2.3.4") is True

    def test_remaining_decrements(self):
        rl = RateLimiter(max_requests=5, window_seconds=60.0)
        assert rl.remaining("1.2.3.4") == 5
        rl.is_allowed("1.2.3.4")
        assert rl.remaining("1.2.3.4") == 4

    def test_remaining_is_zero_when_exhausted(self):
        rl = RateLimiter(max_requests=2, window_seconds=60.0)
        rl.is_allowed("x")
        rl.is_allowed("x")
        rl.is_allowed("x")  # blocked but doesn't consume
        assert rl.remaining("x") == 0

    def test_unknown_key_remaining_equals_max(self):
        rl = RateLimiter(max_requests=10, window_seconds=60.0)
        assert rl.remaining("never-seen") == 10
