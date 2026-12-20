from src.crypto.sha256 import sha256


def changed_bits(first_hex, second_hex):
    first = int(first_hex, 16)
    second = int(second_hex, 16)
    difference = first ^ second
    count = 0
    while difference:
        count += difference & 1
        difference >>= 1
    return count


if __name__ == "__main__":
    first_input = "abc"
    second_input = "abd"
    first_hash = sha256(first_input)
    second_hash = sha256(second_input)
    print(f"First input:  {first_input!r}")
    print(f"Second input: {second_input!r}")
    print(f"First hash:   {first_hash}")
    print(f"Second hash:  {second_hash}")
    print(f"Changed output bits: {changed_bits(first_hash, second_hash)} / 256")
