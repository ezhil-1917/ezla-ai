from security.request_guard import is_same_origin


def test_exact_same_origin_allows_matching_origin():
    assert is_same_origin("http://127.0.0.1:8765", "127.0.0.1:8765", "http")


def test_exact_same_origin_rejects_different_localhost_port():
    assert not is_same_origin("http://localhost:3000", "localhost:8765", "http")


def test_exact_same_origin_rejects_scheme_mismatch():
    assert not is_same_origin("https://localhost:8765", "localhost:8765", "http")


def test_exact_same_origin_rejects_missing_and_opaque_origin():
    assert not is_same_origin(None, "localhost:8765", "http")
    assert not is_same_origin("null", "localhost:8765", "http")


def test_exact_same_origin_rejects_origin_with_path_or_credentials():
    assert not is_same_origin("http://localhost:8765/path", "localhost:8765", "http")
    assert not is_same_origin("http://user@localhost:8765", "localhost:8765", "http")
