import tempfile
import unittest
from pathlib import Path

from app.chain import Blockchain
from app.pos import select_validator
from app.transaction import TransactionError, make_transaction, output


class Base(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        root = Path(self.directory.name)
        self.chain = Blockchain(str(root / "chain.json"), str(root / "wallet.json"))
        self.chain.create_account("Alice")
        self.chain.create_account("Bob")
        self.chain.create_block()

    def tearDown(self):
        self.directory.cleanup()

    def balance(self, name):
        state = self.chain.read_state()
        return self.chain.ledger(state).balance(self.chain.address_of(state, name))

    def address(self, name):
        return self.chain.address_of(self.chain.read_state(), name)

    def coin(self, name):
        address = self.address(name)
        utxo = self.chain.ledger(self.chain.read_state()).utxo
        return next((k, o["amount"]) for k, o in utxo.items() if o["address"] == address)

    def signed(self, owner, signer, outputs, inputs=None):
        key = self.chain.wallet.private_key(self.address(signer))
        inputs = inputs or [self.coin(owner)[0]]
        return make_transaction("transfer", inputs, outputs, "", self.address(owner), key)


class TransactionRuleTests(Base):
    def rejected(self, reason, tx):
        with self.assertRaisesRegex(TransactionError, reason):
            self.chain.submit(tx)

    def test_demo_balances(self):
        self.assertEqual(self.balance("Victor"), (10, 50))
        self.chain.send("Alice", "Bob", 30)
        self.chain.create_block()
        self.assertEqual(self.balance("Alice"), (70, 0))
        self.assertEqual(self.balance("Bob"), (130, 0))
        self.assertEqual(self.balance("Victor"), (20, 50))

    def test_not_enough_coins(self):
        with self.assertRaisesRegex(TransactionError, "not enough"):
            self.chain.send("Alice", "Bob", 500)

    def test_bad_amounts(self):
        for amount in (0, -5, 1.5):
            with self.assertRaisesRegex(TransactionError, "whole number"):
                self.chain.send("Alice", "Bob", amount)

    def test_missing_input(self):
        tx = self.signed("Alice", "Alice", [output(self.address("Bob"), 1)], [("0" * 64, 0)])
        self.rejected("does not exist", tx)

    def test_same_output_twice(self):
        coin = self.coin("Alice")[0]
        outputs = [output(self.address("Bob"), 200)]
        self.rejected("used twice", self.signed("Alice", "Alice", outputs, [coin, coin]))

    def test_double_spend_in_waiting_list(self):
        first = self.signed("Alice", "Alice", [output(self.address("Bob"), 100)])
        second = self.signed("Alice", "Alice", [output(self.address("Victor"), 100)])
        self.chain.submit(first)
        self.rejected("already spent", second)

    def test_foreign_input(self):
        tx = self.signed("Bob", "Bob", [output(self.address("Bob"), 100)], [self.coin("Alice")[0]])
        self.rejected("does not belong", tx)

    def test_wrong_signature(self):
        self.rejected("wrong signature",
                      self.signed("Alice", "Bob", [output(self.address("Bob"), 100)]))

    def test_sums_differ(self):
        self.rejected("not equal", self.signed("Alice", "Alice", [output(self.address("Bob"), 101)]))

    def test_locked_coins(self):
        self.chain.stake("Bob", 50)
        self.chain.create_block()
        with self.assertRaisesRegex(TransactionError, "locked output"):
            self.chain.send("Bob", "Alice", self.balance("Bob")[0] + 50)

    def test_last_stake_cannot_be_removed(self):
        reference = self.chain.locked_outputs("Victor")[0][0]
        with self.assertRaisesRegex(TransactionError, "no locked coins"):
            self.chain.unstake("Victor", reference)

    def test_unstake(self):
        self.chain.stake("Alice", 40)
        self.chain.create_block()
        self.chain.unstake("Alice", self.chain.locked_outputs("Alice")[0][0])
        self.chain.create_block()
        self.assertEqual(self.balance("Alice")[1], 0)
        self.assertEqual(self.chain.verify(), (True, "Blockchain is valid"))


class ProofOfStakeTests(Base):
    def test_selection_is_repeatable_and_weighted(self):
        stakes = {"a": 50, "b": 30, "c": 20}
        chosen = [select_validator("abc", i, stakes) for i in range(1000)]
        self.assertEqual(chosen, [select_validator("abc", i, stakes) for i in range(1000)])
        for name, share in stakes.items():
            self.assertAlmostEqual(chosen.count(name) / 10, share, delta=6)

    def test_missing_key_shows_whose_turn(self):
        self.chain.wallet.file_path += ".empty"
        with self.assertRaisesRegex(ValueError, "turn of Victor"):
            self.chain.create_block()


if __name__ == "__main__":
    unittest.main()
