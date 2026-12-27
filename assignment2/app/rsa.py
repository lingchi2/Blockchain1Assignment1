from src.crypto.sha256 import sha256


def select_validator(previous_hash, block_number, stakes):
    total = sum(stakes.values())
    if total <= 0:
        raise ValueError("there are no locked coins")
    seed = int(sha256(previous_hash + str(block_number)), 16)
    ticket = seed % total
    running = 0
    for address in sorted(stakes):
        running += stakes[address]
        if running > ticket:
            return address
