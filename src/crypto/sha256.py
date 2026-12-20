"""A from-scratch SHA-256 implementation using only Python language primitives."""

_MASK = 0xFFFFFFFF
_INITIAL_STATE = [
    0x6A09E667, 0xBB67AE85, 0x3C6EF372, 0xA54FF53A,
    0x510E527F, 0x9B05688C, 0x1F83D9AB, 0x5BE0CD19,
]
_ROUND_CONSTANTS = [
    0x428A2F98, 0x71374491, 0xB5C0FBCF, 0xE9B5DBA5,
    0x3956C25B, 0x59F111F1, 0x923F82A4, 0xAB1C5ED5,
    0xD807AA98, 0x12835B01, 0x243185BE, 0x550C7DC3,
    0x72BE5D74, 0x80DEB1FE, 0x9BDC06A7, 0xC19BF174,
    0xE49B69C1, 0xEFBE4786, 0x0FC19DC6, 0x240CA1CC,
    0x2DE92C6F, 0x4A7484AA, 0x5CB0A9DC, 0x76F988DA,
    0x983E5152, 0xA831C66D, 0xB00327C8, 0xBF597FC7,
    0xC6E00BF3, 0xD5A79147, 0x06CA6351, 0x14292967,
    0x27B70A85, 0x2E1B2138, 0x4D2C6DFC, 0x53380D13,
    0x650A7354, 0x766A0ABB, 0x81C2C92E, 0x92722C85,
    0xA2BFE8A1, 0xA81A664B, 0xC24B8B70, 0xC76C51A3,
    0xD192E819, 0xD6990624, 0xF40E3585, 0x106AA070,
    0x19A4C116, 0x1E376C08, 0x2748774C, 0x34B0BCB5,
    0x391C0CB3, 0x4ED8AA4A, 0x5B9CCA4F, 0x682E6FF3,
    0x748F82EE, 0x78A5636F, 0x84C87814, 0x8CC70208,
    0x90BEFFFA, 0xA4506CEB, 0xBEF9A3F7, 0xC67178F2,
]


def _rotate_right(value, amount):
    return ((value >> amount) | (value << (32 - amount))) & _MASK


def _prepare_message(data):
    bit_length = len(data) * 8
    padded = bytearray(data)
    padded.append(0x80)
    while len(padded) % 64 != 56:
        padded.append(0)
    for shift in range(56, -1, -8):
        padded.append((bit_length >> shift) & 0xFF)
    return padded


def sha256(message):
    """Return the SHA-256 digest as 64 lowercase hexadecimal characters."""
    if isinstance(message, str):
        data = message.encode("utf-8")
    elif isinstance(message, (bytes, bytearray)):
        data = bytes(message)
    else:
        raise TypeError("message must be str, bytes, or bytearray")

    state = _INITIAL_STATE.copy()
    padded = _prepare_message(data)

    for offset in range(0, len(padded), 64):
        chunk = padded[offset:offset + 64]
        words = []
        for index in range(16):
            position = index * 4
            word = (
                (chunk[position] << 24)
                | (chunk[position + 1] << 16)
                | (chunk[position + 2] << 8)
                | chunk[position + 3]
            )
            words.append(word)

        for index in range(16, 64):
            x = words[index - 15]
            y = words[index - 2]
            sigma0 = _rotate_right(x, 7) ^ _rotate_right(x, 18) ^ (x >> 3)
            sigma1 = _rotate_right(y, 17) ^ _rotate_right(y, 19) ^ (y >> 10)
            words.append((words[index - 16] + sigma0 + words[index - 7] + sigma1) & _MASK)

        a, b, c, d, e, f, g, h = state
        for index in range(64):
            big_sigma1 = _rotate_right(e, 6) ^ _rotate_right(e, 11) ^ _rotate_right(e, 25)
            choose = (e & f) ^ ((~e) & g)
            temp1 = (h + big_sigma1 + choose + _ROUND_CONSTANTS[index] + words[index]) & _MASK
            big_sigma0 = _rotate_right(a, 2) ^ _rotate_right(a, 13) ^ _rotate_right(a, 22)
            majority = (a & b) ^ (a & c) ^ (b & c)
            temp2 = (big_sigma0 + majority) & _MASK
            h, g, f, e, d, c, b, a = g, f, e, (d + temp1) & _MASK, c, b, a, (temp1 + temp2) & _MASK

        state = [
            (state[0] + a) & _MASK,
            (state[1] + b) & _MASK,
            (state[2] + c) & _MASK,
            (state[3] + d) & _MASK,
            (state[4] + e) & _MASK,
            (state[5] + f) & _MASK,
            (state[6] + g) & _MASK,
            (state[7] + h) & _MASK,
        ]

    return "".join(f"{word:08x}" for word in state)
