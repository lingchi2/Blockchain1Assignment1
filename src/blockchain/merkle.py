from src.crypto.sha256 import sha256


def _record_hash(record):
    return sha256(record)


def build_merkle_root(records):
    """Build a Merkle root from text records using Bitcoin's odd-leaf rule."""
    if not records:
        raise ValueError("a Merkle tree requires at least one record")
    level = [_record_hash(record) for record in records]
    while len(level) > 1:
        if len(level) % 2 == 1:
            level.append(level[-1])
        next_level = []
        for index in range(0, len(level), 2):
            next_level.append(sha256((level[index] + level[index + 1]).encode("ascii")))
        level = next_level
    return level[0]


def create_merkle_proof(records, record_index):
    """Return sibling hashes and their sides for one record."""
    if not records:
        raise ValueError("a Merkle tree requires at least one record")
    if record_index < 0 or record_index >= len(records):
        raise IndexError("record index is out of range")

    level = [_record_hash(record) for record in records]
    index = record_index
    proof = []
    while len(level) > 1:
        if len(level) % 2 == 1:
            level.append(level[-1])
        if index % 2 == 0:
            sibling_index = index + 1
            proof.append({"side": "right", "hash": level[sibling_index]})
        else:
            sibling_index = index - 1
            proof.append({"side": "left", "hash": level[sibling_index]})
        next_level = []
        for position in range(0, len(level), 2):
            next_level.append(sha256((level[position] + level[position + 1]).encode("ascii")))
        level = next_level
        index //= 2
    return proof


def verify_merkle_proof(record, proof, expected_root):
    current = _record_hash(record)
    for item in proof:
        sibling = item["hash"]
        if item["side"] == "left":
            current = sha256((sibling + current).encode("ascii"))
        elif item["side"] == "right":
            current = sha256((current + sibling).encode("ascii"))
        else:
            return False
    return current == expected_root
