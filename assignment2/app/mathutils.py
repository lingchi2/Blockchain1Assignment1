from app.block import calculate_block_hash, create_block, leaves
from src.blockchain.merkle import build_merkle_root, create_merkle_proof, verify_merkle_proof
from app.pos import select_validator
from src.blockchain.storage import load_state, save_state
from app.transaction import (
    FAUCET_AMOUNT, GENESIS_STAKE, REWARD_AMOUNT, Ledger, TransactionError,
    make_transaction, output,
)
from app.wallet import Wallet, public_key_of, short_address
from app.signature import sign, verify

GENESIS_NAME = "Victor"


class Blockchain:
    def __init__(self, file_path="chain_pos.json", wallet_path="wallet.json"):
        self.file_path = file_path
        self.wallet = Wallet(wallet_path)
        if load_state(file_path) is None:
            self._create_genesis()

    def _create_genesis(self):
        address = self.wallet.get_or_create(GENESIS_NAME)
        tx = make_transaction("genesis", [], [output(address, GENESIS_STAKE, True)])
        block = create_block(0, None, None, [tx])
        self._save({"blocks": [block], "pending": [], "names": {address: GENESIS_NAME}})

    def read_state(self):
        state = load_state(self.file_path)
        if state is None:
            raise ValueError("blockchain file is missing")
        return state

    def _save(self, state):
        save_state(self.file_path, state)

    @staticmethod
    def ledger(state):
        ledger = Ledger()
        for block in state["blocks"]:
            for tx in block["transactions"]:
                ledger.apply(tx)
        return ledger

    def _pending_ledger(self, state):
        ledger = self.ledger(state)
        for tx in state["pending"]:
            ledger.apply(tx)
        return ledger

    @staticmethod
    def label(state, address):
        name = state["names"].get(address, "unknown")
        return f"{name} ({short_address(address)})"

    @staticmethod
    def address_of(state, name):
        for address, known in state["names"].items():
            if known.lower() == name.strip().lower():
                return address
        raise ValueError(f"no account named {name!r}")

    def create_account(self, name):
        name = name.strip()
        if not name:
            raise ValueError("name cannot be empty")
        state = self.read_state()
        if name.lower() in (known.lower() for known in state["names"].values()):
            raise ValueError("this name is already used")
        address = self.wallet.get_or_create(name)
        tx = make_transaction("faucet", [], [output(address, FAUCET_AMOUNT)])
        self._pending_ledger(state).check(tx)
        state["names"][address] = name
        state["pending"].append(tx)
        self._save(state)
        return address, tx

    def submit(self, tx):
        state = self.read_state()
        self._pending_ledger(state).check(tx)
        state["pending"].append(tx)
        self._save(state)
        return tx

    def _signing_key(self, address):
        key = self.wallet.private_key(address)
        if key is None:
            raise TransactionError("this wallet has no private key for the sender")
        return key

    def _select_coins(self, state, sender, amount):
        if type(amount) is not int or amount <= 0:
            raise TransactionError("amount must be a positive whole number")
        busy = {(i["tx_id"], i["index"]) for tx in state["pending"] for i in tx["inputs"]}
        free = [(key, item) for key, item in self.ledger(state).utxo.items()
                if item["address"] == sender and key not in busy]
        free.sort(key=lambda pair: pair[1]["locked"])
        chosen, total = [], 0
        for key, item in free:
            chosen.append(key)
            total += item["amount"]
            if total >= amount:
                return chosen, total
        raise TransactionError(f"not enough coins: {total} can be used, {amount} needed")

    def send(self, sender_name, receiver_name, amount, note=""):
        state = self.read_state()
        sender = self.address_of(state, sender_name)
        receiver = self.address_of(state, receiver_name)
        start = state["blocks"][0]["transactions"][0]["outputs"][0]["address"]
        if receiver != start and receiver not in self.ledger(state).faucets:
            raise TransactionError("receiver account is not confirmed yet: create a block")
        key = self._signing_key(sender)
        inputs, total = self._select_coins(state, sender, amount)
        outputs = [output(receiver, amount)]
        if total > amount:
            outputs.append(output(sender, total - amount))
        return self.submit(make_transaction("transfer", inputs, outputs, note, sender, key))

    def stake(self, name, amount, note=""):
        state = self.read_state()
        sender = self.address_of(state, name)
        key = self._signing_key(sender)
        inputs, total = self._select_coins(state, sender, amount)
        outputs = [output(sender, amount, True)]
        if total > amount:
            outputs.append(output(sender, total - amount))
        return self.submit(make_transaction("stake", inputs, outputs, note, sender, key))

    def locked_outputs(self, name):
        state = self.read_state()
        address = self.address_of(state, name)
        return [(key, item["amount"]) for key, item in self.ledger(state).utxo.items()
                if item["address"] == address and item["locked"]]

    def unstake(self, name, reference, note=""):
        state = self.read_state()
        sender = self.address_of(state, name)
        key = self._signing_key(sender)
        amount = dict(self.locked_outputs(name))[reference]
        tx = make_transaction("unstake", [reference], [output(sender, amount)], note, sender, key)
        return self.submit(tx)

    def next_validator(self):
        state = self.read_state()
        return select_validator(state["blocks"][-1]["hash"], len(state["blocks"]),
                                self.ledger(state).stakes())

    def create_block(self):
        state = self.read_state()
        valid, message = self.verify()
        if not valid:
            raise ValueError(f"the chain is damaged, {message}")
        validator = self.next_validator()
        key = self.wallet.private_key(validator)
        if key is None:
            raise ValueError(f"it is the turn of {self.label(state, validator)}; "
                             "this wallet has no key for that account")
        index = len(state["blocks"])
        reward = make_transaction("reward", [], [output(validator, REWARD_AMOUNT)],
                                  f"reward for block {index}")
        block = create_block(index, state["blocks"][-1]["hash"], validator,
                             state["pending"] + [reward])
        block["header"]["signature"] = sign(block["hash"], key)
        state["blocks"].append(block)
        state["pending"] = []
        self._save(state)
        return block

    def verify(self):
        number = 0
        try:
            blocks = self.read_state()["blocks"]
            if not blocks:
                return False, "Blockchain has no genesis block"
            ledger = Ledger()
            start = None
            for number, block in enumerate(blocks):
                self._verify_header(number, block, blocks, ledger)
                if number == 0:
                    start = self._verify_genesis(block, ledger)
                else:
                    self._verify_transactions(number, block, ledger, start)
        except (TransactionError, _Invalid) as error:
            return False, f"Block {number}: {error}"
        except (KeyError, TypeError, ValueError, IndexError, AttributeError, OverflowError):
            return False, f"Block {number}: damaged or missing data"
        return True, "Blockchain is valid"

    @staticmethod
    def _verify_header(number, block, blocks, ledger):
        header = block["header"]
        if header["index"] != number:
            raise _Invalid("incorrect block number")
        previous = None if number == 0 else blocks[number - 1]["hash"]
        if header["previous_hash"] != previous:
            raise _Invalid("wrong previous block hash")
        if build_merkle_root(leaves(block["transactions"])) != header["merkle_root"]:
            raise _Invalid("wrong Merkle root")
        if calculate_block_hash(header) != block["hash"]:
            raise _Invalid("wrong block hash")
        if number > 0:
            expected = select_validator(previous, number, ledger.stakes())
            if header["validator"] != expected:
                raise _Invalid("wrong validator")
            if not verify(block["hash"], header.get("signature"), public_key_of(expected)):
                raise _Invalid("wrong validator signature")

    @staticmethod
    def _verify_genesis(block, ledger):
        transactions = block["transactions"]
        if len(transactions) != 1 or transactions[0]["type"] != "genesis":
            raise _Invalid("first block must hold one genesis transaction")
        ledger.apply(transactions[0])
        return transactions[0]["outputs"][0]["address"]

    @staticmethod
    def _verify_transactions(number, block, ledger, start):
        rewards = 0
        for tx in block["transactions"]:
            if tx["type"] == "genesis":
                raise _Invalid("genesis transaction outside the first block")
            if tx["type"] == "faucet" and tx["outputs"][0]["address"] == start:
                raise _Invalid("starting validator cannot use the faucet")
            ledger.apply(tx)
            if tx["type"] == "reward":
                rewards += 1
                if tx["outputs"][0]["address"] != block["header"]["validator"]:
                    raise _Invalid("reward does not go to the validator")
        if rewards != 1:
            raise _Invalid("block must have exactly one reward")
        owners = {item["address"] for item in ledger.utxo.values()}
        if not owners <= ledger.faucets | {start}:
            raise _Invalid("coins belong to an account without a faucet")
        expected = GENESIS_STAKE + FAUCET_AMOUNT * len(ledger.faucets) + REWARD_AMOUNT * number
        if ledger.total() != expected:
            raise _Invalid("wrong total number of coins")

    def history(self, state):
        for block in state["blocks"]:
            for tx in block["transactions"]:
                yield tx, block["header"]["index"]
        for tx in state["pending"]:
            yield tx, None

    def get_proof(self, block_index, position):
        blocks = self.read_state()["blocks"]
        if not 0 <= block_index < len(blocks) or position < 0:
            raise IndexError("number is out of range")
        records = leaves(blocks[block_index]["transactions"])
        proof = create_merkle_proof(records, position)
        root = blocks[block_index]["header"]["merkle_root"]
        return proof, root, verify_merkle_proof(records[position], proof, root)


class _Invalid(Exception):
    pass
