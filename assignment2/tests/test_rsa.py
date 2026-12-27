import unittest

from app.mathutils import is_probable_prime, mod_exp, mod_inverse
from app.rsa import apply_key, decrypt, encrypt, generate_keys


class RSATests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.public, cls.private = generate_keys()

    def test_small_example(self):
        self.assertEqual(apply_key(65, (3233, 17)), 2790)
        self.assertEqual(apply_key(2790, (3233, 2753)), 65)

    def test_maths(self):
        self.assertEqual(mod_exp(4, 13, 497), 445)
        self.assertEqual(mod_inverse(17, 3120), 2753)
        self.assertTrue(is_probable_prime(7919))
        self.assertFalse(is_probable_prime(561))

    def test_key_size_and_new_pair(self):
        self.assertGreaterEqual(self.public[0].bit_length(), 512)
        self.assertNotEqual(generate_keys()[0], self.public)

    def test_long_text_round_trip(self):
        text = "\0 Hello, блокчейн! " * 20
        parts = encrypt(text, self.public)
        self.assertGreater(len(parts), 1)
        self.assertEqual(decrypt(parts, self.private), text)

    def test_wrong_key(self):
        _, other = generate_keys()
        parts = encrypt("secret", self.public)
        try:
            self.assertNotEqual(decrypt(parts, other), "secret")
        except ValueError:
            pass


if __name__ == "__main__":
    unittest.main()
