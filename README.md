# Assignment 1

From the repository root:

```bash
python main.py Miner1 --file chain.json
```

Open a second terminal in the same directory and run:

```bash
python main.py Miner2 --file chain.json
```

Both clients reload `chain.json` from disk when handling each menu command. Use the same file path in both windows.

```bash
python -m unittest discover -s tests -v
```

## Avalanche demonstration

```bash
python avalanche.py
```
