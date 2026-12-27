import json
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[2]))

from src.blockchain.merkle import build_merkle_root
from app.transaction import canonical, now
from src.crypto.sha256 import sha256


def canonical_header_text(header):
    return json.dumps(header, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def calculate_block_hash(header):
    unsigned = {key: value for key, value in header.items() if key != "signature"}
    return sha256(canonical_header_text(unsigned).encode("utf-8"))


def leaves(transactions):
    return [canonical(tx) for tx in transactions]


def create_block(index, previous_hash, validator, transactions):
    header = {
        "index": index,
        "timestamp": now(),
        "previous_hash": previous_hash,
        "merkle_root": build_merkle_root(leaves(transactions)),
        "validator": validator,
    }
    return {"header": header, "transactions": list(transactions),
            "hash": calculate_block_hash(header)}
