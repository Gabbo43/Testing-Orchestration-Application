from opdvertex.modules.auth.security import hash_password, hash_token, verify_password


def test_verify_password_true_for_correct_password():
    hashed = hash_password("correct-horse-battery-staple")
    assert verify_password("correct-horse-battery-staple", hashed) is True


def test_verify_password_false_for_wrong_password():
    hashed = hash_password("correct-horse-battery-staple")
    assert verify_password("wrong-password", hashed) is False


def test_hash_password_uses_random_salt():
    first = hash_password("same-password")
    second = hash_password("same-password")
    assert first != second


def test_hash_token_is_deterministic():
    assert hash_token("abc123") == hash_token("abc123")


def test_hash_token_differs_for_different_input():
    assert hash_token("abc123") != hash_token("xyz789")
