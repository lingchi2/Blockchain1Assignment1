from app.rsa import apply_key
from src.crypto.sha256 import sha256


def _hash_number(message, n):
    return int(sha256(message), 16) % n


def sign(message, private_key):
    return apply_key(_hash_number(message, private_key[0]), private_key)


def verify(message, signature, public_key):
    n = public_key[0]
    if type(signature) is not int or not 0 <= signature < n:
        return False
    return apply_key(signature, public_key) == _hash_number(message, n)
