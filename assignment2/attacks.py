"""Run four attacks on copies of the blockchain file and verify each copy."""

import argparse
import shutil
from pathlib import Path

from app.block import create_block
from app.chain import Blockchain
from src.blockchain.storage import load_state, save_state
from app.transaction import REWARD_AMOUNT, make_transaction, output
from app.signature import sign


def append_block(chain, state, extra, validator=None):
    """Add a correctly hashed and signed block, as a dishonest node would."""
    index = len(state["blocks"])
    validator = validator or chain.next_validator()
    reward = make_transaction("reward", [], [output(validator, REWARD_AMOUNT)], f"block {index}")
    block = create_block(index, state["blocks"][-1]["hash"], validator, extra + [reward])
    key = chain.wallet.private_key(validator)
    if key is None:
        raise ValueError("this demonstration needs the validator's key in the wallet")
    block["header"]["signature"] = sign(block["hash"], key)
    state["blocks"].append(block)


def find_transfer(state):
    for block in state["blocks"]:
        for tx in block["transactions"]:
            if tx["type"] == "transfer":
                return tx
    raise ValueError("make at least one confirmed transfer first")


def changed_amount(chain, state):
    find_transfer(state)["outputs"][0]["amount"] += 1000


def double_spend(chain, state):
    old = find_transfer(state)
    key = chain.wallet.private_key(old["sender"])
    inputs = [(i["tx_id"], i["index"]) for i in old["inputs"]]
    again = make_transaction("transfer", inputs, old["outputs"], "again", old["sender"], key)
    append_block(chain, state, [again])


def forged_signature(chain, state):
    ledger = chain.ledger(state)
    reference, coin = next((k, o) for k, o in ledger.utxo.items() if not o["locked"])
    thief = next(a for a in state["names"]
                 if a != coin["address"] and chain.wallet.private_key(a))
    forged = make_transaction("transfer", [reference], [output(thief, coin["amount"])], "theft",
                              coin["address"], chain.wallet.private_key(thief))
    append_block(chain, state, [forged])


def wrong_validator(chain, state):
    chosen = chain.next_validator()
    other = next(a for a in state["names"] if a != chosen and chain.wallet.private_key(a))
    append_block(chain, state, [], other)


def main(file_path, wallet_path):
    if load_state(file_path) is None:
        raise SystemExit(f"{file_path} does not exist")
    original = Blockchain(file_path, wallet_path)
    print("Original:", original.verify()[1])
    Path("attacks").mkdir(exist_ok=True)
    for attack in (changed_amount, double_spend, forged_signature, wrong_validator):
        copy = f"attacks/{attack.__name__}.json"
        shutil.copyfile(file_path, copy)
        chain = Blockchain(copy, wallet_path)
        state = chain.read_state()
        attack(chain, state)
        save_state(copy, state)
        print(f"{attack.__name__}: {chain.verify()[1]}")
    print("View: own work")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--file", default="chain_pos.json")
    parser.add_argument("--wallet", default="wallet.json")
    arguments = parser.parse_args()
    main(arguments.file, arguments.wallet)
