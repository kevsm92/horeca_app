import re

import pytest

from browser_session_primitives import (
    csrf_token_matches,
    new_session_token,
    origin_is_allowed,
    token_digest,
)


def test_session_token_has_at_least_256_bits_and_is_opaque():
    first = new_session_token()
    second = new_session_token()
    assert first != second
    assert len(first) >= 43
    assert re.fullmatch(r"[A-Za-z0-9_-]+", first)


def test_only_digest_is_storage_representation():
    token = new_session_token()
    digest = token_digest(token)
    assert digest == token_digest(token)
    assert len(digest) == 64
    assert re.fullmatch(r"[0-9a-f]{64}", digest)
    assert digest != token


@pytest.mark.parametrize("value", ["", None, 7])
def test_digest_rejects_invalid_tokens(value):
    with pytest.raises(ValueError):
        token_digest(value)


def test_csrf_comparison_requires_exact_nonempty_values():
    assert csrf_token_matches("abc", "abc")
    assert not csrf_token_matches("abc", "abd")
    assert not csrf_token_matches("", "")
    assert not csrf_token_matches("abc", None)


def test_origin_requires_exact_https_origin():
    allowed = {"https://app.example.test", "https://admin.example.test:8443"}
    assert origin_is_allowed("https://app.example.test", allowed)
    assert origin_is_allowed("https://app.example.test:443", allowed)
    assert origin_is_allowed("https://admin.example.test:8443", allowed)
    assert not origin_is_allowed("http://app.example.test", allowed)
    assert not origin_is_allowed("https://app.example.test.evil.test", allowed)
    assert not origin_is_allowed("https://app.example.test/path", allowed)
    assert not origin_is_allowed("https://user@app.example.test", allowed)
    assert not origin_is_allowed("null", allowed)
    assert not origin_is_allowed(None, allowed)


def test_origin_rejects_invalid_port_and_query():
    allowed = {"https://app.example.test"}
    assert not origin_is_allowed("https://app.example.test:bad", allowed)
    assert not origin_is_allowed("https://app.example.test?x=1", allowed)
