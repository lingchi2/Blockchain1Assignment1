import argparse

from app.chain import Blockchain

VIEW_LINE = "View: own work"

MENU = """
1. Create account
2. Accounts and balances
3. Send coins
4. Stake
5. Unstake
6. Waiting transactions
7. Create block
8. Verify
9. Show blocks / block details
10. Search transaction by ID
11. Transactions of one account
12. Check a transaction with a Merkle proof
0. Exit"""


def names_of(chain, state, tx):
    source = chain.label(state, tx["sender"]) if tx["sender"] else "-"
    targets = ", ".join(
        f"{chain.label(state, o['address'])}: {o['amount']}" + (" [locked]" if o["locked"] else "")
        for o in tx["outputs"])
    return f"{source} -> {targets}"


def show_transaction(chain, state, tx, block):
    print(f"ID: {tx['id']}")
    print(f"Type: {tx['type']}   Time: {tx['timestamp']}   Note: {tx['note']}")
    print(f"Status: {'waiting' if block is None else f'confirmed in block {block}'}")
    print("Inputs:" if tx["inputs"] else "Inputs: none")
    for item in tx["inputs"]:
        print(f"  {item['tx_id']}:{item['index']}")
    print(f"From / To: {names_of(chain, state, tx)}")


def show_accounts(chain):
    state = chain.read_state()
    ledger = chain.ledger(state)
    for address, name in state["names"].items():
        available, locked = ledger.balance(address)
        waiting = "" if address in ledger.faucets or locked or available else "  (waiting for a block)"
        print(f"Account: {chain.label(state, address)}  Available: {available}  Locked: {locked}{waiting}")


def show_blocks(chain):
    state = chain.read_state()
    for block in state["blocks"]:
        print(f"{block['header']['index']:4}  {block['hash'][:16]}...  "
              f"{len(block['transactions'])} transaction(s)")
    choice = input("Block number (Enter to go back): ").strip()
    if not choice:
        return
    number = int(choice)
    if not 0 <= number < len(state["blocks"]):
        raise ValueError("block number is out of range")
    block = state["blocks"][number]
    header = block["header"]
    validator = header["validator"]
    print(f"Block: {number}\nTime: {header['timestamp']}\nHash: {block['hash']}")
    print(f"Previous hash: {header['previous_hash']}\nMerkle root: {header['merkle_root']}")
    print(f"Validator: {chain.label(state, validator) if validator else 'none (genesis)'}")
    for tx in block["transactions"]:
        print()
        show_transaction(chain, state, tx, number)


def account_history(chain, name):
    state = chain.read_state()
    address = chain.address_of(state, name)
    available, locked = chain.ledger(state).balance(address)
    print(f"Account: {chain.label(state, address)} Available: {available} Locked: {locked}")
    print(f"{'Block':<8}{'Type':<10}{'From / To':<34}Amount")
    for tx, block in chain.history(state):
        received = sum(o["amount"] for o in tx["outputs"] if o["address"] == address)
        if tx["sender"] == address:
            others = [o for o in tx["outputs"] if o["address"] != address]
            if tx["type"] == "transfer" and others:
                party = "to " + chain.label(state, others[0]["address"])
                amount = f"-{sum(o['amount'] for o in others)}"
            else:
                party = "own coins"
                locked_now = sum(o["amount"] for o in tx["outputs"] if o["locked"])
                amount = str(locked_now if tx["type"] == "stake" else received)
        elif received:
            party = "from " + chain.label(state, tx["sender"]) if tx["sender"] else "-"
            amount = f"+{received}"
        else:
            continue
        where = "waiting" if block is None else str(block)
        print(f"{where:<8}{tx['type']:<10}{party:<34}{amount}")


def handle(chain, choice):
    if choice == "1":
        address, tx = chain.create_account(input("Account name: "))
        print(f"Account created. Address: {address}")
        print(f"Faucet transaction is waiting: {tx['id']}")
    elif choice == "2":
        show_accounts(chain)
    elif choice == "3":
        sender, receiver = input("From: "), input("To: ")
        amount = int(input("Amount: "))
        tx = chain.send(sender, receiver, amount, input("Note: "))
        print(f"Accepted, waiting. ID: {tx['id']}")
    elif choice == "4":
        name = input("Account: ")
        tx = chain.stake(name, int(input("Amount to lock: ")))
        print(f"Accepted, waiting. ID: {tx['id']}")
    elif choice == "5":
        name = input("Account: ")
        outputs = chain.locked_outputs(name)
        if not outputs:
            print("No locked coins.")
            return
        for number, ((tx_id, index), amount) in enumerate(outputs, start=1):
            print(f"{number}. {amount} coins  ({tx_id[:16]}...:{index})")
        number = int(input("Which one: "))
        if not 1 <= number <= len(outputs):
            raise ValueError("no such output")
        tx = chain.unstake(name, outputs[number - 1][0])
        print(f"Accepted, waiting. ID: {tx['id']}")
    elif choice == "6":
        state = chain.read_state()
        if not state["pending"]:
            print("No waiting transactions.")
        for tx in state["pending"]:
            print(f"{tx['id'][:16]}...  {tx['type']:<8} {names_of(chain, state, tx)}")
    elif choice == "7":
        block = chain.create_block()
        state = chain.read_state()
        print(f"Created block {block['header']['index']} with {len(block['transactions'])} transaction(s)")
        print(f"Validator: {chain.label(state, block['header']['validator'])}")
        print(f"Block hash: {block['hash']}")
    elif choice == "8":
        print(chain.verify()[1])
    elif choice == "9":
        show_blocks(chain)
    elif choice == "10":
        wanted = input("Transaction ID (or its beginning): ").strip().lower()
        state = chain.read_state()
        found = [(tx, b) for tx, b in chain.history(state) if wanted and tx["id"].startswith(wanted)]
        if len(found) == 1:
            show_transaction(chain, state, *found[0])
        else:
            print("Not found." if not found else "Several matches, type more characters.")
    elif choice == "11":
        account_history(chain, input("Account: "))
    elif choice == "12":
        block = int(input("Block number: "))
        position = int(input("Transaction position (starting at 1): ")) - 1
        proof, root, valid = chain.get_proof(block, position)
        print(f"Merkle proof: {proof}\nExpected root: {root}\nProof valid: {valid}")
    else:
        print("Unknown menu option.")


def run_client(file_path, wallet_path):
    chain = Blockchain(file_path, wallet_path)
    print("=== My Blockchain: Proof of Stake ===")
    print("author: Tselichshev Maxim")
    print(f"file: {file_path}   wallet: {wallet_path}")
    while True:
        print(MENU)
        print(VIEW_LINE)
        try:
            choice = input("Choose: ").strip()
            if choice == "0":
                print("Goodbye.")
                print(VIEW_LINE)
                return
            handle(chain, choice)
        except (EOFError, KeyboardInterrupt):
            print()
            return
        except (ValueError, IndexError, KeyError) as error:
            print(f"Rejected: {error}")
        print(VIEW_LINE)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="A small Proof of Stake learning blockchain")
    parser.add_argument("--file", default="chain_pos.json", help="shared blockchain file")
    parser.add_argument("--wallet", default="wallet.json", help="file with private keys")
    arguments = parser.parse_args()
    run_client(arguments.file, arguments.wallet)
