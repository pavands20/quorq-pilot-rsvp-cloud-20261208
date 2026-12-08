"""Unit tests for US-024.1: salted password hashing (AC-064)."""

from app.auth import hash_password, verify_password


def test_ac064_password_is_stored_only_as_a_hash_never_in_plain_text() -> None:
    pw = "Str0ngPass!1"

    hashed = hash_password(pw)

    assert hashed != pw
    assert pw not in hashed


def test_ac064_same_password_produces_different_hashes_for_different_accounts() -> None:
    pw = "Str0ngPass!1"

    first = hash_password(pw)
    second = hash_password(pw)

    assert first != second  # each call salts the hash independently
    assert verify_password(pw, first)
    assert verify_password(pw, second)


def test_ac064_verify_password_accepts_the_correct_password() -> None:
    pw = "Str0ngPass!1"

    hashed = hash_password(pw)

    assert verify_password(pw, hashed) is True


def test_ac064_verify_password_rejects_a_wrong_password() -> None:
    hashed = hash_password("Str0ngPass!1")

    assert verify_password("SomethingElse!2", hashed) is False


def test_ac064_verify_password_rejects_an_unhashed_value_safely() -> None:
    # A value that is not a bcrypt hash at all (for example a blank password_hash
    # column) must be refused, never raise.
    assert verify_password("Str0ngPass!1", "") is False
    assert verify_password("Str0ngPass!1", "not-a-bcrypt-hash") is False
