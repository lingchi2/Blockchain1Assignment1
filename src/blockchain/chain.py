from datetime import datetime, timezone

from src.blockchain.block import calculate_block_hash, create_block
from src.blockchain.merkle import build_merkle_root, create_merkle_proof, verify_merkle_proof
from src.blockchain.storage import load_state, save_state


class Blockchain:
    def __init__(self, file_path="chain.json"):
        self.file_path = file_path
        self._ensure_chain_exists()

    def _ensure_chain_exists(self):
        state = load_state(self.file_path)
        if state is None:
            genesis_record = "Genesis block - the beginning of this learning blockchain"
            genesis = create_block(
                index=0,
                timestamp=datetime.now(timezone.utc).isoformat(timespec="seconds"),
                previous_hash=None,
                merkle_root=build_merkle_root([genesis_record]),
                miner="Genesis",
                nonce=0,
                records=[genesis_record],
            )
            save_state(self.file_path, {"blocks": [genesis], "pending": []})

    def read_state(self):
        """Reload shared state from disk; called before every client command."""
        state = load_state(self.file_path)
        if state is None:
            self._ensure_chain_exists()
            state = load_state(self.file_path)
        return state

    def add_record(self, record):
        cleaned = record.strip()
        if not cleaned:
            raise ValueError("record cannot be empty")
        state = self.read_state()
        state["pending"].append(cleaned)
        save_state(self.file_path, state)
        return len(state["pending"])

    def pending_records(self):
        return self.read_state()["pending"]

    def mine(self, miner):
        state = self.read_state()
        blocks = state["blocks"]
        records = [f"reward -> {miner}: 50"] + state["pending"]
        previous_hash = blocks[-1]["hash"]
        index = len(blocks)
        timestamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
        merkle_root = build_merkle_root(records)
        nonce = 0
        while True:
            block = create_block(index, timestamp, previous_hash, merkle_root, miner, nonce, records)
            if block["hash"].startswith("00"):
                break
            nonce += 1
        blocks.append(block)
        state["pending"] = []
        save_state(self.file_path, state)
        return block

    def verify(self):
        state = self.read_state()
        blocks = state.get("blocks", [])
        if not blocks:
            return False, "Blockchain has no genesis block"

        previous_hash = None
        for expected_index, block in enumerate(blocks):
            header = block.get("header", {})
            block_number = header.get("index", expected_index)
            if header.get("index") != expected_index:
                return False, f"Block {block_number}: incorrect block number"
            if expected_index == 0:
                if header.get("previous_hash") is not None:
                    return False, "Block 0: genesis block must not have a previous hash"
            elif header.get("previous_hash") != previous_hash:
                return False, f"Block {block_number}: wrong previous block hash"

            records = block.get("records", [])
            if not records:
                return False, f"Block {block_number}: block has no records"
            calculated_root = build_merkle_root(records)
            if calculated_root != header.get("merkle_root"):
                return False, f"Block {block_number}: wrong Merkle root"

            calculated_hash = calculate_block_hash(header)
            if calculated_hash != block.get("hash"):
                return False, f"Block {block_number}: wrong block hash"
            if expected_index > 0 and not calculated_hash.startswith("00"):
                return False, f"Block {block_number}: Proof of Work is invalid"
            previous_hash = calculated_hash

        return True, "Blockchain is valid"

    def get_block(self, block_index):
        blocks = self.read_state()["blocks"]
        if block_index < 0 or block_index >= len(blocks):
            raise IndexError("block number is out of range")
        return blocks[block_index]

    def get_proof(self, block_index, record_index):
        block = self.get_block(block_index)
        proof = create_merkle_proof(block["records"], record_index)
        return block["records"][record_index], proof, block["header"]["merkle_root"]

    @staticmethod
    def verify_record_proof(record, proof, merkle_root):
        return verify_merkle_proof(record, proof, merkle_root)
