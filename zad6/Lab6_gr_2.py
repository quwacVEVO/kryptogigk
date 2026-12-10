"""Grupa 2: tryby pracy (CBC, CFB), pliki i padding dla szyfru blokowego DES.

Szyfr blokowy (E_k / D_k) pochodzi z modułu Grupy 1 (plik Lab6_gr_1.py).
Wszystko tutaj działa na typie `bytes`; blok, klucz i IV mają zawsze 8 bajtów.
Padding: PKCS#7 (zawsze dodajemy 1..8 bajtów, każdy o wartości = ich liczbie).
Format zaszyfrowanego pliku: IV (8 B) + szyfrogram.
"""
import argparse
import secrets
import sys

from Lab6_gr_1 import E_k, D_k

BLOCK = 8  # rozmiar bloku w bajtach (64 bity)


# ---------------------------------------------------------------- pliki ----

def read_file(file_path: str) -> bytes:
    """Wczytuje plik binarnie ("rb") i zwraca jego bajty."""
    with open(file_path, "rb") as f:
        return f.read()


def write_file(file_path: str, data: bytes):
    """Zapisuje bajty binarnie ("wb") do pliku."""
    with open(file_path, "wb") as f:
        f.write(data)


def read_key(key_path: str) -> bytes:
    """Wczytuje klucz z pliku i zwraca 8 bajtów.
    Akceptowane formaty: 8 surowych bajtów albo 16 znaków hex (np. 0123456789abcdef)."""
    raw = read_file(key_path)
    if len(raw) == BLOCK:                       # surowe 8 bajtów
        return raw
    try:                                        # tekst hex, np. "0123456789abcdef\n"
        key = bytes.fromhex(raw.decode("ascii").strip())
    except (UnicodeDecodeError, ValueError):
        key = b""
    if len(key) != BLOCK:
        raise ValueError("Zły format klucza: oczekiwano 8 bajtów lub 16 znaków hex.")
    return key


def _check(key: bytes, iv: bytes, rounds: int):
    """Pomocnicza: klucz i IV muszą mieć 8 bajtów, rounds 1..16.
    (Kod Grupy 1 sam tego nie sprawdza: np. rounds=0 po cichu nic nie szyfruje.)"""
    for name, value in (("Klucz", key), ("IV", iv)):
        if not isinstance(value, (bytes, bytearray)) or len(value) != BLOCK:
            raise ValueError(f"{name} musi mieć dokładnie {BLOCK} bajtów.")
    if not isinstance(rounds, int) or not 1 <= rounds <= 16:
        raise ValueError("Liczba rund musi być liczbą całkowitą z zakresu 1-16.")


# ----------------------------------------------- bity, padding i bloki ----

def bytes_to_bits(data: bytes) -> list:
    """Bajty -> lista bitów 0/1, Big-Endian (od najstarszego bitu bajtu)."""
    return [(byte >> i) & 1 for byte in data for i in range(7, -1, -1)]


def bits_to_bytes(bits: list) -> bytes:
    """Lista bitów 0/1 (Big-Endian) -> bajty. Długość musi być wielokrotnością 8."""
    if len(bits) % 8 != 0:
        raise ValueError("Liczba bitów musi być wielokrotnością 8.")
    out = bytearray()
    for i in range(0, len(bits), 8):
        byte = 0
        for bit in bits[i:i + 8]:
            byte = (byte << 1) | bit
        out.append(byte)
    return bytes(out)


def pad(data: bytes) -> bytes:
    """Padding PKCS#7: dopisuje n bajtów o wartości n (n = 1..8), by długość była wielokrotnością 8."""
    n = BLOCK - len(data) % BLOCK
    return data + bytes([n]) * n


def unpad(data: bytes) -> bytes:
    """Usuwa padding PKCS#7. Gdy padding jest błędny, rzuca ValueError."""
    if len(data) == 0 or len(data) % BLOCK != 0:
        raise ValueError("Uszkodzone dane: długość nie jest wielokrotnością 8.")
    n = data[-1]
    if not 1 <= n <= BLOCK or data[-n:] != bytes([n]) * n:
        raise ValueError("Błędny padding - zły klucz lub uszkodzony szyfrogram.")
    return data[:-n]


def split_blocks(data: bytes) -> list:
    """Dzieli dane (już z paddingiem) na bloki po 8 bajtów."""
    if len(data) % BLOCK != 0:
        raise ValueError("Długość danych musi być wielokrotnością 8 bajtów.")
    return [data[i:i + BLOCK] for i in range(0, len(data), BLOCK)]


def join_blocks(blocks: list) -> bytes:
    """Skleja listę bloków w jeden ciąg bajtów."""
    return b"".join(blocks)


def xor_bytes(a: bytes, b: bytes) -> bytes:
    """XOR dwóch bloków tej samej długości (8 bajtów)."""
    if len(a) != len(b):
        raise ValueError("XOR wymaga bloków o tej samej długości.")
    return bytes(x ^ y for x, y in zip(a, b))


# ----------------------------------------------------------- tryb CBC ----
# C_i = E(P_i xor C_{i-1}),  C_0 = IV

def encrypt_cbc(data: bytes, key: bytes, iv: bytes, rounds: int = 2) -> bytes:
    """Dodaje padding i szyfruje w trybie CBC. Zwraca sam szyfrogram (bez IV)."""
    _check(key, iv, rounds)
    previous = iv
    result = []
    for block in split_blocks(pad(data)):
        previous = E_k(xor_bytes(block, previous), key, rounds)
        result.append(previous)
    return join_blocks(result)


def decrypt_cbc(ciphertext: bytes, key: bytes, iv: bytes, rounds: int = 2) -> bytes:
    """Deszyfruje tryb CBC i usuwa padding. P_i = D(C_i) xor C_{i-1}."""
    _check(key, iv, rounds)
    previous = iv
    result = []
    for block in split_blocks(ciphertext):
        result.append(xor_bytes(D_k(block, key, rounds), previous))
        previous = block
    return unpad(join_blocks(result))


# ----------------------------------------------------------- tryb CFB ----
# C_i = P_i xor E(C_{i-1}),  C_0 = IV   (pełny blok 64 bity; w CFB używamy tylko E_k)

def encrypt_cfb(data: bytes, key: bytes, iv: bytes, rounds: int = 2) -> bytes:
    """Dodaje padding i szyfruje w trybie CFB. Zwraca sam szyfrogram (bez IV)."""
    _check(key, iv, rounds)
    previous = iv
    result = []
    for block in split_blocks(pad(data)):
        previous = xor_bytes(block, E_k(previous, key, rounds))
        result.append(previous)
    return join_blocks(result)


def decrypt_cfb(ciphertext: bytes, key: bytes, iv: bytes, rounds: int = 2) -> bytes:
    """Deszyfruje tryb CFB i usuwa padding. P_i = C_i xor E(C_{i-1}) (nadal E_k, nie D_k)."""
    _check(key, iv, rounds)
    previous = iv
    result = []
    for block in split_blocks(ciphertext):
        result.append(xor_bytes(block, E_k(previous, key, rounds)))
        previous = block
    return unpad(join_blocks(result))


# ------------------------------------------------------ szyfrowanie plików ----

MODES = {
    "CBC": (encrypt_cbc, decrypt_cbc),
    "CFB": (encrypt_cfb, decrypt_cfb),
}


def _get_mode(mode: str):
    """Zwraca parę (funkcja_szyfrująca, funkcja_deszyfrująca) dla nazwy trybu."""
    if mode.upper() not in MODES:
        raise ValueError(f"Nieznany tryb '{mode}' (dostępne: {', '.join(MODES)}).")
    return MODES[mode.upper()]


def encrypt_file(in_path: str, out_path: str, key: bytes, iv: bytes,
                 mode: str, rounds: int = 2):
    """Wczytuje plik, szyfruje wybranym trybem i zapisuje: IV (8 B) + szyfrogram."""
    encrypt, _ = _get_mode(mode)
    ciphertext = encrypt(read_file(in_path), key, iv, rounds)
    write_file(out_path, iv + ciphertext)


def decrypt_file(in_path: str, out_path: str, key: bytes, iv: bytes = None,
                 mode: str = "CBC", rounds: int = 2):
    """Wczytuje zaszyfrowany plik (IV + szyfrogram), deszyfruje, usuwa padding i zapisuje.
    IV jest brany z początku pliku; parametr iv (opcjonalny) służy tylko do sprawdzenia zgodności.
    Przy błędzie nic nie zapisuje (plik wynikowy nie powstaje)."""
    _, decrypt = _get_mode(mode)
    raw = read_file(in_path)
    if len(raw) < 2 * BLOCK:
        raise ValueError("Plik jest za krótki - brak IV lub szyfrogramu.")
    file_iv, ciphertext = raw[:BLOCK], raw[BLOCK:]
    if iv is not None and iv != file_iv:
        raise ValueError("Podany IV różni się od IV zapisanego w pliku.")
    write_file(out_path, decrypt(ciphertext, key, file_iv, rounds))


# ---------------------------------------------------------------- CLI ----

def main():
    """Prosty interfejs konsolowy: szyfrowanie / deszyfrowanie pliku. Błędy wypisuje, nie wywala programu."""
    p = argparse.ArgumentParser(description="DES - tryby CBC/CFB dla plików (Grupa 2)")
    p.add_argument("akcja", choices=["encrypt", "decrypt"])
    p.add_argument("tryb", choices=list(MODES))
    p.add_argument("wejscie")
    p.add_argument("wyjscie")
    p.add_argument("plik_klucza", help="8 bajtów albo 16 znaków hex")
    p.add_argument("--rounds", type=int, default=2, help="liczba rund (domyślnie 2)")
    a = p.parse_args()
    try:
        key = read_key(a.plik_klucza)
        if a.akcja == "encrypt":
            encrypt_file(a.wejscie, a.wyjscie, key, secrets.token_bytes(BLOCK), a.tryb, a.rounds)
        else:
            decrypt_file(a.wejscie, a.wyjscie, key, None, a.tryb, a.rounds)
        print("OK:", a.wyjscie)
    except FileNotFoundError as e:
        print("BŁĄD: brak pliku:", e.filename)
        sys.exit(1)
    except ValueError as e:
        print("BŁĄD:", e)
        sys.exit(1)


if __name__ == "__main__":
    main()
