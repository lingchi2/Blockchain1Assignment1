import unittest

from src.crypto.sha256 import sha256


class SHA256Tests(unittest.TestCase):
    def test_empty_string(self):
        self.assertEqual(
            sha256(""),
            "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
        )

    def test_abc(self):
        self.assertEqual(
            sha256("abc"),
            "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
        )

    def test_bytes_input(self):
        self.assertEqual(sha256(b"abc"), sha256("abc"))

    def test_long_message(self):
        self.assertEqual(
            sha256("abcdbcdecdefdefgefghfghighijhijkijkljklmklmnlmnomnopnopq"),
            "248d6a61d20638b8e5c026930c3e6039a33ce45964ff2167f6ecedd419db06c1",
        )


if __name__ == "__main__":
    unittest.main()
