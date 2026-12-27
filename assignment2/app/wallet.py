import json
from datetime import datetime, timezone

from app.wallet import public_key_of
from src.crypto.sha256 import sha256
from app.signature import sign, verify

FAUCET_AMOUNT = 100
REWARD_AMOUNT = 10
GENESIS_STAKE = 50
NO_INPUT_TYPES = ("genesis", "faucet", "reward")
SIGNED_TYPES = ("transfer", "stake", "unstake")


class TransactionError(ValueError):
    pass


def now():
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def canonical(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def signing_text(tx):
    """Every field except the id and the signatures."""
    body = {key: tx[key] for key in ("type", "sender", "outputs", "note", "timestamp")}
    body["inputs"] = [{"tx_id": i["tx_id"], "index": i["index"]} for i in tx["inputs"]]
    return canonical(body)


def output(address, amount, locked=False):
    return {"address": address, "amount": amount, "locked": locked}


def make_transaction(kind, inputs, outputs, note="", sender=None, private_key=None):
    tx = {
        "type": kind,
        "sender": sender,
        "inputs": [{"tx_id": tx_id, "index": index} for tx_id, index in inputs],
        "outputs": outputs,
        "note": note,
        "timestamp": now(),
    }
    text = signing_text(tx)
    tx["id"] = sha256(text)
    if private_key is not None:
        signature = sign(text, private_key)
        for item in tx["inputs"]:
            item["signature"] = signature
    return tx


class Ledger:

    def __init__(self):
        self.utxo = {}
        self.seen = set()
        self.faucets = set()

    def locked_total(self):
        return sum(o["amount"] for o in self.utxo.values() if o["locked"])

    def total(self):
        return sum(o["amount"] for o in self.utxo.values())

    def stakes(self):
        result = {}
        for item in self.utxo.values():
            if item["locked"]:
                result[item["address"]] = result.get(item["address"], 0) + item["amount"]
        return result

    def balance(self, address):
        """Return (available, locked)."""
        available = locked = 0
        for item in self.utxo.values():
            if item["address"] == address:
                if item["locked"]:
                    locked += item["amount"]
                else:
                    available += item["amount"]
        return available, locked

    def check(self, tx):
        kind = tx["type"]
        if kind not in NO_INPUT_TYPES + SIGNED_TYPES:
            raise TransactionError("unknown transaction type")
        if tx["id"] != sha256(signing_text(tx)):
            raise TransactionError("transaction id does not match its contents")
        if tx["id"] in self.seen:
            raise TransactionError("duplicate transaction")
        if not tx["outputs"]:
            raise TransactionError("transaction has no outputs")
        for item in tx["outputs"]:
            if type(item["amount"]) is not int or item["amount"] <= 0:
                raise TransactionError("amount must be a positive whole number")
            if type(item["locked"]) is not bool:
                raise TransactionError("locked mark must be true or false")
        if kind in NO_INPUT_TYPES:
            self._check_no_input(tx)
        else:
            self._check_spending(tx)

    def _check_no_input(self, tx):
        kind = tx["type"]
        amount, locked = {
            "genesis": (GENESIS_STAKE, True),
            "faucet": (FAUCET_AMOUNT, False),
            "reward": (REWARD_AMOUNT, False),
        }[kind]
        if tx["inputs"] or len(tx["outputs"]) != 1:
            raise TransactionError(f"{kind} must have no inputs and one output")
        item = tx["outputs"][0]
        if item["amount"] != amount or item["locked"] != locked:
            raise TransactionError(f"wrong {kind} amount or lock")
        if kind == "faucet" and item["address"] in self.faucets:
            raise TransactionError("account already received the faucet")

    def _check_spending(self, tx):
        kind, sender = tx["type"], tx["sender"]
        if not tx["inputs"]:
            raise TransactionError("transaction has no inputs")
        used = set()
        spent = []
        for item in tx["inputs"]:
            key = (item["tx_id"], item["index"])
            if key in used:
                raise TransactionError("the same output is used twice")
            used.add(key)
            if key not in self.utxo:
                raise TransactionError("input does not exist or is already spent")
            source = self.utxo[key]
            if source["address"] != sender:
                raise TransactionError("input does not belong to the sender")
            spent.append(source)

        text = signing_text(tx)
        public_key = public_key_of(sender)
        for item in tx["inputs"]:
            if not verify(text, item.get("signature"), public_key):
                raise TransactionError("wrong signature")

        if sum(o["amount"] for o in spent) != sum(o["amount"] for o in tx["outputs"]):
            raise TransactionError("sum of inputs is not equal to sum of outputs")

        locked_outputs = [o for o in tx["outputs"] if o["locked"]]
        if kind == "unstake":
            if not all(o["locked"] for o in spent):
                raise TransactionError("unstake can spend only locked outputs")
            if locked_outputs or any(o["address"] != sender for o in tx["outputs"]):
                raise TransactionError("unstake must return ordinary coins to the sender")
            if self.locked_total() - sum(o["amount"] for o in spent) <= 0:
                raise TransactionError("no locked coins would remain in the system")
            return
        if any(o["locked"] for o in spent):
            raise TransactionError("tries to spend a locked output")
        if kind == "transfer" and locked_outputs:
            raise TransactionError("transfer cannot create locked outputs")
        if kind == "stake" and (not locked_outputs
                                or any(o["address"] != sender for o in tx["outputs"])):
            raise TransactionError("stake must lock the sender's own coins")

    def apply(self, tx):
        self.check(tx)
        for item in tx["inputs"]:
            del self.utxo[(item["tx_id"], item["index"])]
        for number, item in enumerate(tx["outputs"]):
            self.utxo[(tx["id"], number)] = item
        if tx["type"] == "faucet":
            self.faucets.add(tx["outputs"][0]["address"])
        self.seen.add(tx["id"])
