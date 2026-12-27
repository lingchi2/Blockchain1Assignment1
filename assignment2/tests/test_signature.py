import unittest

from app.rsa import generate_keys
from app.signature import sign, verify


class SignatureTests(unittest.TestCase):
    def test_three_cases(self):
        public, private = generate_keys()
        other_public, _ = generate_keys()
        signature = sign("Alice -> Bob: 30", private)
        self.assertTrue(verify("Alice -> Bob: 30", signature, public))
        self.assertFalse(verify("Alice -> Bob: 31", signature, public))
        self.assertFalse(verify("Alice -> Bob: 30", signature, other_public))


if __name__ == "__main__":
    unittest.main()
