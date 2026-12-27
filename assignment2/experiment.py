"""Share of blocks compared with share of stake (Victor 50, Alice 30, Bob 20)."""

import argparse
import tempfile
from pathlib import Path

from app.chain import Blockchain


def run(blocks):
    with tempfile.TemporaryDirectory() as directory:
        chain = Blockchain(str(Path(directory) / "chain.json"), str(Path(directory) / "wallet.json"))
        chain.create_account("Alice")
        chain.create_account("Bob")
        chain.create_block()
        chain.stake("Alice", 30)
        chain.stake("Bob", 20)
        chain.create_block()

        state = chain.read_state()
        stakes = chain.ledger(state).stakes()
        counts = {address: 0 for address in stakes}
        for _ in range(blocks):
            counts[chain.create_block()["header"]["validator"]] += 1

        total = sum(stakes.values())
        print(f"{blocks} blocks after the stakes were confirmed")
        print(f"{'Validator':<10}{'Stake':>6}{'Stake %':>9}{'Blocks':>8}{'Blocks %':>10}")
        for address, stake in sorted(stakes.items(), key=lambda item: -item[1]):
            print(f"{state['names'][address]:<10}{stake:>6}{100 * stake / total:>9.1f}"
                  f"{counts[address]:>8}{100 * counts[address] / blocks:>10.1f}")
        print(chain.verify()[1])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--blocks", type=int, default=100)
    run(parser.parse_args().blocks)
