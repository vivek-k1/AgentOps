from agentops.core.secrets import decrypt_secret, encrypt_secret, secret_hint


def test_secret_roundtrip_and_hint():
    token = encrypt_secret("sk-test-secret-value-9f3a")
    assert token != "sk-test-secret-value-9f3a"
    assert decrypt_secret(token) == "sk-test-secret-value-9f3a"
    assert secret_hint("sk-test-secret-value-9f3a") == "9f3a"
    assert "sk-test" not in token
