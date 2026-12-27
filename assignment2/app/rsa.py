from app.mathutils import extended_euclid, mod_exp, mod_inverse, random_prime

PUBLIC_EXPONENT = 65537


def generate_keys(bits=512):
    if bits < 64:
        raise ValueError("key is too small")
    while True:
        p = random_prime(bits // 2)
        q = random_prime(bits - bits // 2)
        phi = (p - 1) * (q - 1)
        if p != q and extended_euclid(PUBLIC_EXPONENT, phi)[0] == 1:
            break
    n = p * q
    return (n, PUBLIC_EXPONENT), (n, mod_inverse(PUBLIC_EXPONENT, phi))


def apply_key(number, key):
    n, exponent = key
    if not 0 <= number < n:
        raise ValueError("number must be between 0 and n - 1")
    return mod_exp(number, exponent, n)


def _block_size(n):
    return (n.bit_length() - 1) // 8


def encrypt(message, public_key):
    data = message.encode("utf-8")
    size = _block_size(public_key[0]) - 1
    if size < 1:
        raise ValueError("key is too small for text messages")
    parts = [data[i:i + size] for i in range(0, len(data), size)] or [b""]
    return [apply_key(int.from_bytes(b"\x01" + part, "big"), public_key) for part in parts]


def decrypt(ciphertext, private_key):
    size = _block_size(private_key[0])
    data = bytearray()
    for number in ciphertext:
        value = apply_key(number, private_key)
        length = (value.bit_length() + 7) // 8
        if length < 1 or length > size or value >> (8 * (length - 1)) != 1:
            raise ValueError("decryption failed: wrong key or damaged ciphertext")
        data.extend(value.to_bytes(length, "big")[1:])
    return data.decode("utf-8")
