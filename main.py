import argparse

from src.blockchain.chain import Blockchain


def print_block(block):
    header = block["header"]
    print(f"Block: {header['index']}")
    print(f"Timestamp: {header['timestamp']}")
    print(f"Miner: {header['miner']}")
    print(f"Nonce: {header['nonce']}")
    print(f"Previous hash: {header['previous_hash']}")
    print(f"Merkle root: {header['merkle_root']}")
    print(f"Block hash: {block['hash']}")
    print("Records:")
    for record in block["records"]:
        print(f"  - {record}")


def run_client(miner, file_path):
    chain = Blockchain(file_path)
    print("=== My Blockchain ===")
    print("author: Tselichshev Maxim")
    print("interface: handmade")
    print(f"Miner: {miner}")
    print(f"file: {file_path}")
    print(f"blocks: {len(chain.read_state()['blocks'])}")

    while True:
        chain.read_state()
        print("\n1. Add a record")
        print("2. Show waiting records")
        print("3. Mine")
        print("4. Verify")
        print("5. Show blocks and block details")
        print("6. Check a record with a Merkle proof")
        print("0. Exit")
        choice = input("Choose: ").strip()

        try:
            if choice == "0":
                print("Goodbye.")
                return
            elif choice == "1":
                record = input("Record (for example, Alice -> Bob: 30): ")
                count = chain.add_record(record)
                print(f"Record added. Waiting records: {count}")
            elif choice == "2":
                pending = chain.pending_records()
                if not pending:
                    print("No waiting records.")
                else:
                    for number, record in enumerate(pending, start=1):
                        print(f"{number}. {record}")
            elif choice == "3":
                block = chain.mine(miner)
                header = block["header"]
                print(f"Mined block {header['index']} with {len(block['records'])} records")
                print(f"Merkle root: {header['merkle_root']}")
                print(f"Nonce found: {header['nonce']}")
                print(f"Block hash: {block['hash']}")
            elif choice == "4":
                valid, message = chain.verify()
                print(message)
            elif choice == "5":
                blocks = chain.read_state()["blocks"]
                for block in blocks:
                    print("\n" + "=" * 72)
                    print_block(block)
            elif choice == "6":
                block_index = int(input("Block number: "))
                record_index = int(input("Record position (starting at 1): ")) - 1
                record, proof, root = chain.get_proof(block_index, record_index)
                valid = chain.verify_record_proof(record, proof, root)
                print(f"Record: {record}")
                print(f"Merkle proof: {proof}")
                print(f"Expected root: {root}")
                print(f"Proof valid: {valid}")
            else:
                print("Unknown menu option.")
        except (ValueError, IndexError) as error:
            print(f"Error: {error}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="A small Bitcoin-style learning blockchain")
    parser.add_argument("miner", help="name of this client's miner")
    parser.add_argument("--file", default="chain.json", help="shared JSON blockchain file")
    arguments = parser.parse_args()
    run_client(arguments.miner, arguments.file)
