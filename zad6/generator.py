#!/usr/bin/env python3
"""
Generuje dwa pliki JSON z losowymi danymi 64-bitowymi w postaci list[int] (same 0 i 1):
  - vectors.json – bloki danych (tekst jawny),
  - keys.json    – klucze DES.

Klucze mają domyślnie poprawne bity parzystości: bit 8, 16, ..., 64 jest ustawiony tak,
żeby każdy bajt miał nieparzystą liczbę jedynek (wymóg standardu DES). DES i tak ignoruje
te bity (PC-1 je pomija), więc --no-parity daje po prostu 64 losowe bity.

Przykłady:
    python generate_vectors.py                          # 100 wektorów + 1 klucz
    python generate_vectors.py -n 1000 -k 10
    python generate_vectors.py --seed 42                # oba pliki powtarzalne
    python generate_vectors.py -o data.json --keys-output k.json

Wczytanie w testach:
    with open("vectors.json") as f:
        vectors: list[list[int]] = json.load(f)
    with open("keys.json") as f:
        keys: list[list[int]] = json.load(f)
"""
import argparse
import json
import random
import secrets

BITS = 64


def random_bits(bit, n=BITS):
    return [bit() for _ in range(n)]


def random_key(bit, parity=True):
    key = random_bits(bit)
    if parity:
        for i in range(0, BITS, 8):
            # 7 bitów klucza + bit parzystości: łącznie nieparzysta liczba jedynek
            key[i + 7] = 1 - sum(key[i:i + 7]) % 2
    return key


def write_json(path, rows):
    # jeden wektor na linię, żeby plik dało się czytać wzrokiem
    with open(path, "w") as f:
        f.write("[\n")
        f.write(",\n".join("  " + json.dumps(r, separators=(",", ":")) for r in rows))
        f.write("\n]\n")


def main():
    ap = argparse.ArgumentParser(description="Generator losowych wektorów i kluczy 64-bitowych (list[int])")
    ap.add_argument("-n", "--count", type=int, default=100, help="liczba wektorów danych (domyślnie 100)")
    ap.add_argument("-k", "--keys", type=int, default=1, help="liczba kluczy (domyślnie 1)")
    ap.add_argument("-o", "--output", default="vectors.json", help="plik z wektorami (domyślnie vectors.json)")
    ap.add_argument("--keys-output", default="keys.json", help="plik z kluczami (domyślnie keys.json)")
    ap.add_argument("--no-parity", action="store_true", help="nie ustawiaj bitów parzystości w kluczach")
    ap.add_argument("--seed", type=int, help="ziarno – ten sam seed daje te same pliki")
    args = ap.parse_args()

    if args.seed is not None:
        rng = random.Random(args.seed)
        bit = lambda: rng.getrandbits(1)
    else:
        bit = lambda: secrets.randbits(1)

    vectors = [random_bits(bit) for _ in range(args.count)]
    keys = [random_key(bit, parity=not args.no_parity) for _ in range(args.keys)]

    write_json(args.output, vectors)
    write_json(args.keys_output, keys)

    print(f"Zapisano {args.count} wektorów do {args.output}")
    print(f"Zapisano {args.keys} kluczy do {args.keys_output}"
          f"{'' if args.no_parity else ' (z bitami parzystości)'}")


if __name__ == "__main__":
    main()