# Assignment2

The Proof of Work version is in the repository root, unchanged. This folder
adds accounts, signatures, UTXO and Proof of Stake.

## Run

```bash
python main.py                      # first client; creates Victor and the genesis block
python main.py                      # second client, another terminal, same folder
python -m unittest discover -s tests -v
python experiment.py --blocks 100   # stake share compared with block share
python attacks.py                   # needs at least one confirmed transfer
```

Options: `--file chain_pos.json --wallet wallet.json`. To start a new chain,
delete or rename the chain file. Never commit the wallet file.

## Demonstration

1. Start two clients. 2. Create Alice and Bob, create a block.
3. Alice sends 30 to Bob, create a block. 4. Alice sends 500 (rejected).
5. Bob stakes 50, create a block, Bob sends 130 (rejected).
6. Create several blocks. 7. Verify in the second client, run `attacks.py`.

The validator choice depends on block hashes, so Bob may need several blocks
before being chosen.

## Cryptography

RSA with a 512-bit modulus, e = 65537, own square-and-multiply, extended Euclid
and Miller-Rabin (`src/crypto/`). A signature is the private-key operation on
SHA-256(message). The hash (256 bits) is smaller than n, so it is not reduced
in practice.

## Design notes

- The transaction has a `sender` field, covered by the signature.
- Only confirmed outputs can be spent; change is usable after the next block.
- Unstake spends one locked output completely.
- The block hash excludes the signature; Merkle leaves are full transactions.

## Known limits

- Learning project only: textbook RSA without padding, short keys, wallet not
  encrypted.
- Anyone who can edit the chain file can rewrite history if they also hold the
  validators' keys. The genesis block is not signed.
- Anyone can create accounts and receive the faucet.
- The validator can influence the next block hash (for example through the
  timestamp) and so affect the next selection (stake grinding).
- No file locking: do not write from two clients at exactly the same moment.
