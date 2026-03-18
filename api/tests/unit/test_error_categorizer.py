"""Unit tests for the error categorizer."""

import pytest

from src.core.error_categorizer import categorize


class TestErrorCategorizer:
    def test_age_restricted(self):
        msg, etype = categorize("ERROR: Sign in to confirm your age")
        assert "age" in msg.lower()
        assert etype == "age_restricted"

    def test_private_video(self):
        msg, etype = categorize("ERROR: This is a private video")
        assert "private" in msg.lower()
        assert etype == "private"

    def test_removed_video(self):
        msg, etype = categorize("ERROR: This video has been removed")
        assert "removed" in msg.lower()
        assert etype == "removed"

    def test_unavailable(self):
        msg, etype = categorize("This video is unavailable in your country")
        assert "unavailable" in msg.lower() or "region" in msg.lower()
        assert etype == "unavailable"

    def test_copyright(self):
        msg, etype = categorize("ERROR: Video blocked due to copyright claim")
        assert "copyright" in msg.lower()
        assert etype == "copyright"

    def test_live_stream(self):
        msg, etype = categorize("ERROR: This is a live stream, use --live-from-start")
        assert "live" in msg.lower()
        assert etype == "live_stream"

    def test_login_required(self):
        msg, etype = categorize("ERROR: You need to sign in to watch this")
        assert "sign-in" in msg.lower() or "sign in" in msg.lower()
        assert etype == "login_required"

    def test_network_error(self):
        msg, etype = categorize("ERROR: Connection timed out after 30s")
        assert "network" in msg.lower()
        assert etype == "network"

    def test_unknown_falls_back(self):
        msg, etype = categorize("Something completely unrecognised happened")
        assert "failed" in msg.lower()
        assert etype == "unknown"

    def test_case_insensitive(self):
        msg, etype = categorize("ERROR: PRIVATE VIDEO ACCESS DENIED")
        assert etype == "private"
