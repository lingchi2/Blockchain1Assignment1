import unittest

from src.blockchain.merkle import build_merkle_root, create_merkle_proof, verify_merkle_proof


class MerkleTests(unittest.TestCase):
    def test_two_records_reference_root(self):
        self.assertEqual(
            build_merkle_root(["a", "b"]),
            "62af5c3cb8da3e4f25061e829ebeea5c7513c54949115b1acc225930a90154da",
        )

    def test_three_records_reference_root(self):
        self.assertEqual(
            build_merkle_root(["a", "b", "c"]),
            "0bdf27bf7ec894ca7cadfe491ec1a3ece840f117989e8c5e9bd7086467bf6c38",
        )

    def test_single_record_root_is_leaf_hash(self):
        from src.crypto.sha256 import sha256
        self.assertEqual(build_merkle_root(["one"]), sha256("one"))

    def test_proofs_for_all_records_in_odd_tree(self):
        records = ["a", "b", "c", "d", "e"]
        root = build_merkle_root(records)
        for index, record in enumerate(records):
            proof = create_merkle_proof(records, index)
            self.assertTrue(verify_merkle_proof(record, proof, root))
            self.assertFalse(verify_merkle_proof(record + "!", proof, root))


if __name__ == "__main__":
    unittest.main()
