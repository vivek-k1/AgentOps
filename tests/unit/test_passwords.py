from agentops.auth.passwords import hash_password, verify_password


def test_password_roundtrip():
    h = hash_password("correct-horse-battery")
    assert verify_password("correct-horse-battery", h)
    assert not verify_password("wrong", h)
