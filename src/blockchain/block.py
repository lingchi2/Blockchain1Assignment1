import json

from src.crypto.sha256 import sha256


def canonical_header_text(header):
    return json.dumps(header, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def calculate_block_hash(header):
    return sha256(canonical_header_text(header).encode("utf-8"))


def create_block(index, timestamp, previous_hash, merkle_root, miner, nonce, records):
    header = {
        "index": index,
        "timestamp": timestamp,
        "previous_hash": previous_hash,
        "merkle_root": merkle_root,
        "miner": miner,
        "nonce": nonce,
    }
    return {"header": header, "records": list(records), "hash": calculate_block_hash(header)}
