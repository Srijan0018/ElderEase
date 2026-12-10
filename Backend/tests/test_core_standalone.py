from app.core.security import hash_password, verify_password


def test_password_hash_verifies_only_the_original_password():
    stored = hash_password("a-strong-password")

    assert verify_password("a-strong-password", stored)
    assert not verify_password("a-different-password", stored)
