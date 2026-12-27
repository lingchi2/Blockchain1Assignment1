import json
from pathlib import Path

from app.rsa import generate_keys
from src.crypto.sha256 import sha256


class Wallet:
    def __init__(self, file_path):
        self.file_path = str(file_path)
        path = Path(self.file_path)
        if path.exists():
            with path.open("r", encoding="utf-8") as file:
                self.accounts = json.load(file)
        else:
            self.accounts = {}

    def get_or_create(self, name):
        if name in self.accounts:
            return self.accounts[name]["address"]
        public_key, private_key = generate_keys()
        address = f"{public_key[0]:x}:{public_key[1]:x}"
        self.accounts[name] = {
            "address": address,
            "private_key": list(private_key),
        }
        self._save()
        return address

    def private_key(self, address):
        path = Path(self.file_path)
        if not path.exists():
            return None
        with path.open("r", encoding="utf-8") as file:
            accounts = json.load(file)
        for account in accounts.values():
            if account["address"] == address:
                return tuple(account["private_key"])
        return None

    def _save(self):
        path = Path(self.file_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary_path = path.with_suffix(path.suffix + ".tmp")
        with temporary_path.open("w", encoding="utf-8") as file:
            json.dump(self.accounts, file, ensure_ascii=False, indent=2)
            file.write("\n")
        temporary_path.replace(path)


def public_key_of(address):
    modulus, exponent = address.split(":", 1)
    return int(modulus, 16), int(exponent, 16)


def short_address(address):
    return sha256(address)[:12]
