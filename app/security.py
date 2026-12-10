import hashlib
import hmac
import secrets
import unicodedata


def normalize_answer(value: str) -> str:
    """Ignore case, redundant whitespace, Unicode width, and е/ё; retain punctuation."""
    return ' '.join(unicodedata.normalize('NFKC', value).casefold().replace('ё', 'е').split())


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    key = hashlib.scrypt(password.encode(), salt=salt, n=16384, r=8, p=1)
    return f'scrypt${salt.hex()}${key.hex()}'


def verify_password(password: str, stored: str) -> bool:
    try:
        _, salt, expected = stored.split('$')
        actual = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=16384, r=8, p=1)
        return hmac.compare_digest(actual.hex(), expected)
    except (ValueError, TypeError):
        return False


def token_digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()
