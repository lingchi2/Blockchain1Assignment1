import json
import tempfile
import unittest
from pathlib import Path

from src.blockchain.chain import Blockchain


class BlockchainTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.path = Path(self.directory.name) / "chain.json"
        self.chain = Blockchain(str(self.path))

    def tearDown(self):
        self.directory.cleanup()

    def test_genesis_and_mining(self):
        self.assertEqual(len(self.chain.read_state()["blocks"]), 1)
        self.chain.add_record("Alice -> Bob: 10")
        self.chain.add_record("Bob -> Carol: 5")
        mined = self.chain.mine("TestMiner")
        self.assertEqual(mined["header"]["index"], 1)
        self.assertTrue(mined["hash"].startswith("00"))
        self.assertEqual(len(mined["records"]), 3)
        self.assertEqual(self.chain.pending_records(), [])
        self.assertEqual(self.chain.verify(), (True, "Blockchain is valid"))

    def test_merkle_proof_from_block(self):
        self.chain.add_record("Alice -> Bob: 10")
        self.chain.mine("TestMiner")
        record, proof, root = self.chain.get_proof(1, 1)
        self.assertEqual(record, "Alice -> Bob: 10")
        self.assertTrue(self.chain.verify_record_proof(record, proof, root))

    def test_tampering_is_detected(self):
        self.chain.add_record("Alice -> Bob: 10")
        self.chain.mine("TestMiner")
        state = json.loads(self.path.read_text(encoding="utf-8"))
        state["blocks"][1]["records"][1] = "Alice -> Bob: 999"
        self.path.write_text(json.dumps(state), encoding="utf-8")
        valid, message = self.chain.verify()
        self.assertFalse(valid)
        self.assertEqual(message, "Block 1: wrong Merkle root")

    def test_shared_file_is_reloaded(self):
        other_client = Blockchain(str(self.path))
        self.chain.add_record("A -> B: 1")
        self.assertEqual(other_client.pending_records(), ["A -> B: 1"])


if __name__ == "__main__":
    unittest.main()
