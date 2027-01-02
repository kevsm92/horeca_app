from backend.http_security_headers import add_security_headers


def test_adds_defense_in_depth_api_headers():
    headers = add_security_headers([("Content-Type", "application/json")])
    names = {name.lower(): value for name, value in headers}
    assert names["content-type"] == "application/json"
    assert names["x-content-type-options"] == "nosniff"
    assert names["referrer-policy"] == "no-referrer"
    assert names["permissions-policy"] == "camera=(), microphone=(), geolocation=()"
    assert names["content-security-policy"] == "default-src 'none'; frame-ancestors 'none'"


def test_does_not_duplicate_existing_security_headers():
    headers = add_security_headers([
        ("X-Content-Type-Options", "custom"),
        ("Referrer-Policy", "custom"),
    ])
    assert [h for h in headers if h[0].lower() == "x-content-type-options"] == [("X-Content-Type-Options", "custom")]
    assert [h for h in headers if h[0].lower() == "referrer-policy"] == [("Referrer-Policy", "custom")]


def test_rejects_non_list_header_container():
    try:
        add_security_headers(())
    except TypeError as exc:
        assert str(exc) == "headers must be a list"
    else:
        raise AssertionError("expected TypeError")
