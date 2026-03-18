"""Unit tests for the IP geolocation helper."""

import json
import pytest
from unittest.mock import patch, MagicMock

from src.core.geolocation import lookup, _is_private


class TestIsPrivate:
    def test_loopback(self):
        assert _is_private("127.0.0.1") is True

    def test_rfc1918_10(self):
        assert _is_private("10.0.0.1") is True

    def test_rfc1918_192168(self):
        assert _is_private("192.168.1.1") is True

    def test_rfc1918_172(self):
        assert _is_private("172.16.0.1") is True

    def test_public_ip(self):
        assert _is_private("8.8.8.8") is False

    def test_ipv6_loopback(self):
        assert _is_private("::1") is True


class TestLookup:
    def test_private_ip_returns_local(self):
        country, city = lookup("192.168.0.1")
        assert country == "Local"
        assert city == "Local"

    def test_empty_ip_returns_local(self):
        country, city = lookup("")
        assert country == "Local"
        assert city == "Local"

    def test_successful_lookup(self):
        mock_response = json.dumps({
            "status": "success",
            "country": "France",
            "city": "Paris",
        }).encode()

        mock_ctx = MagicMock()
        mock_ctx.__enter__ = MagicMock(return_value=MagicMock(read=MagicMock(return_value=mock_response)))
        mock_ctx.__exit__ = MagicMock(return_value=False)

        with patch("urllib.request.urlopen", return_value=mock_ctx):
            country, city = lookup("8.8.8.8")

        assert country == "France"
        assert city == "Paris"

    def test_api_failure_returns_unknown(self):
        mock_response = json.dumps({"status": "fail"}).encode()

        mock_ctx = MagicMock()
        mock_ctx.__enter__ = MagicMock(return_value=MagicMock(read=MagicMock(return_value=mock_response)))
        mock_ctx.__exit__ = MagicMock(return_value=False)

        with patch("urllib.request.urlopen", return_value=mock_ctx):
            country, city = lookup("8.8.8.8")

        assert country == "Unknown"
        assert city == "Unknown"

    def test_network_exception_returns_unknown(self):
        with patch("urllib.request.urlopen", side_effect=Exception("timeout")):
            country, city = lookup("8.8.8.8")

        assert country == "Unknown"
        assert city == "Unknown"
