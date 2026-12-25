"""
Tests for app/auth/jwt.py — password hashing and JWT utilities.
No database or async needed.
"""
import base64
import hashlib
import hmac
import json
import time
import pytest
from app.auth.jwt import (
    settings,
    verify_password,
    get_password_hash,
    create_access_token,
    decode_token,
    JWTError,
)


class TestPasswordHashing:
    def test_hash_is_not_plaintext(self):
        hashed = get_password_hash("mysecret")
        assert hashed != "mysecret"

    def test_verify_correct_password(self):
        hashed = get_password_hash("correct_password")
        assert verify_password("correct_password", hashed) is True

    def test_verify_wrong_password(self):
        hashed = get_password_hash("correct_password")
        assert verify_password("wrong_password", hashed) is False

    def test_same_password_different_hashes(self):
        h1 = get_password_hash("same")
        h2 = get_password_hash("same")
        assert h1 != h2  # bcrypt salts differ

    def test_empty_password_hashes(self):
        hashed = get_password_hash("")
        assert verify_password("", hashed) is True

    def test_unicode_password(self):
        hashed = get_password_hash("پسورد۱۲۳")
        assert verify_password("پسورد۱۲۳", hashed) is True
        assert verify_password("wrong", hashed) is False


def _by_hand(claims, algorithm="HS256", digest="sha256"):
    """A token put together from the standard (RFC 7519), without a library."""
    def part(raw):
        return base64.urlsafe_b64encode(raw).rstrip(b"=")
    text = b".".join(part(json.dumps(x, separators=(",", ":")).encode())
                     for x in ({"alg": algorithm, "typ": "JWT"}, claims))
    seal = hmac.new(settings.secret_key.encode(), text, getattr(hashlib, digest)).digest()
    return (text + b"." + part(seal)).decode()


class TestJWT:
    def test_who_is_signed_in_stays_signed_in(self):
        """The tokens in people's browsers were written by another library, and
        by another version of it. They have to go on counting."""
        now = int(time.time())
        claims = {"sub": "مشاور", "role": "admin", "tv": 3, "iat": now, "exp": now + 60, "typ": "access"}
        assert decode_token(_by_hand(claims)) == claims

    def test_a_clock_that_is_set_right_locks_nobody_out(self):
        """The server's clock ran two minutes ahead, somebody signed in, and
        then it was set back. Their token is from the future now."""
        now = int(time.time())
        token = _by_hand({"sub": "u", "iat": now + 120, "exp": now + 600})
        assert decode_token(token)["sub"] == "u"

    @pytest.mark.parametrize("algorithm,digest", [("none", "sha256"), ("HS512", "sha512"), ("RS256", "sha256")])
    def test_the_token_does_not_choose_how_it_is_checked(self, algorithm, digest):
        with pytest.raises(JWTError):
            decode_token(_by_hand({"sub": "u", "exp": int(time.time()) + 60}, algorithm, digest))

    @pytest.mark.parametrize("token", ["", "x", "a.b", "a.b.c", "....", "é.é.é", "\u200c", "A" * 5000, "e30.e30.e30",
                                       "bnVsbA.bnVsbA.bnVsbA"])
    def test_what_is_no_token_is_refused_like_a_wrong_one(self, token):
        with pytest.raises(JWTError):
            decode_token(token)

    def test_create_and_decode(self):
        token = create_access_token({"sub": "testuser", "role": "admin"})
        payload = decode_token(token)
        assert payload["sub"] == "testuser"
        assert payload["role"] == "admin"

    def test_token_has_expiry(self):
        token = create_access_token({"sub": "u"})
        payload = decode_token(token)
        assert "exp" in payload

    def test_expired_token_raises(self):
        token = create_access_token({"sub": "u"}, expires_minutes=-1)
        with pytest.raises(JWTError):
            decode_token(token)

    def test_tampered_token_raises(self):
        token = create_access_token({"sub": "u"})
        tampered = token[:-4] + "XXXX"
        with pytest.raises(JWTError):
            decode_token(tampered)

    def test_short_lived_totp_session(self):
        token = create_access_token({"sub": "u", "totp_pending": True}, expires_minutes=5)
        payload = decode_token(token)
        assert payload.get("totp_pending") is True

    def test_custom_expiry(self):
        before = time.time()
        token = create_access_token({"sub": "u"}, expires_minutes=30)
        payload = decode_token(token)
        # exp should be ~30 min from now
        assert payload["exp"] > before + 29 * 60
        assert payload["exp"] < before + 31 * 60
