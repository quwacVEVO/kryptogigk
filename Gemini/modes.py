"""
Moduł obsługi plików binarnych, konwersji bitów, paddingu PKCS#7
oraz trybów szyfrowania blokowego ECB, CBC i CFB (zakres Grupy 2 + ECB z Grupy 3).

Ustalenia formatu:
- Padding: PKCS#7 (dopełnienie od 1 do 8 bajtów wartością równą liczbie dopisanych bajtów).
- Format pliku zaszyfrowanego (encrypt_file / decrypt_file):
  * tryb ECB: sam szyfrogram (IV nie jest zapisywany ani wymagany),
  * tryby CBC / CFB: 8 bajtów wektora IV na początku pliku + szyfrogram (iv + ciphertext).
"""

import os
from typing import List
from des_core import E_k, D_k

BLOCK_SIZE = 8


def read_file(file_path: str) -> bytes:
    """Wczytuje plik binarnie ('rb') i zwraca ciąg bajtów."""
    if not os.path.isfile(file_path):
        raise FileNotFoundError(f"Plik nie istnieje: {file_path}")
    with open(file_path, "rb") as f:
        return f.read()


def write_file(file_path: str, data: bytes) -> None:
    """Zapisuje dane binarnie ('wb') do pliku."""
    parent = os.path.dirname(file_path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(file_path, "wb") as f:
        f.write(data)


def read_key(key_path: str) -> bytes:
    """Wczytuje klucz z pliku, sprawdza długość (8 bajtów) i zwraca bytes."""
    raw = read_file(key_path)
    if len(raw) != BLOCK_SIZE:
        raise ValueError(
            f"Nieprawidłowa długość klucza w pliku '{key_path}': oczekiwano {BLOCK_SIZE} B, otrzymano {len(raw)} B."
        )
    return raw


def bytes_to_bits(data: bytes) -> List[int]:
    """Konwertuje ciąg bajtów na listę bitów (0/1) w kolejności Big-Endian."""
    return [(byte >> shift) & 1 for byte in data for shift in range(7, -1, -1)]


def bits_to_bytes(bits: List[int]) -> bytes:
    """Konwertuje listę bitów (wielokrotność 8) na ciąg bajtów."""
    if len(bits) % 8 != 0:
        raise ValueError(f"Liczba bitów musi być wielokrotnością 8, otrzymano: {len(bits)}")
    out = bytearray(len(bits) // 8)
    for i in range(0, len(bits), 8):
        val = 0
        for bit in bits[i : i + 8]:
            if bit not in (0, 1):
                raise ValueError(f"Nieprawidłowa wartość bitu: {bit}")
            val = (val << 1) | bit
        out[i // 8] = val
    return bytes(out)


def pad(data: bytes) -> bytes:
    """Dopisuje padding PKCS#7 do wielokrotności 8 bajtów (64 bitów)."""
    pad_len = BLOCK_SIZE - (len(data) % BLOCK_SIZE)
    return data + bytes([pad_len]) * pad_len


def unpad(data: bytes) -> bytes:
    """Usuwa i weryfikuje padding PKCS#7 po deszyfrowaniu."""
    if not data or len(data) % BLOCK_SIZE != 0:
        raise ValueError("Nieprawidłowa długość danych do usunięcia paddingu (musi być > 0 i wielokrotnością 8 B).")
    pad_len = data[-1]
    if pad_len < 1 or pad_len > BLOCK_SIZE:
        raise ValueError("Uszkodzony padding lub błędny klucz (nieprawidłowy bajt dopełnienia).")
    if data[-pad_len:] != bytes([pad_len]) * pad_len:
        raise ValueError("Uszkodzony padding lub błędny klucz (niezgodne bajty dopełnienia).")
    return data[:-pad_len]


def split_blocks(data: bytes) -> List[bytes]:
    """Dzieli dane (o długości będącej wielokrotnością 8 B) na bloki 8-bajtowe."""
    if len(data) % BLOCK_SIZE != 0:
        raise ValueError("Długość danych przed podziałem na bloki musi być wielokrotnością 8 bajtów.")
    return [data[i : i + BLOCK_SIZE] for i in range(0, len(data), BLOCK_SIZE)]


def join_blocks(blocks: List[bytes]) -> bytes:
    """Łączy listę bloków 8-bajtowych w jeden ciąg bajtów."""
    return b"".join(blocks)


def xor_bytes(a: bytes, b: bytes) -> bytes:
    """Wykonuje operację XOR na dwóch blokach bajtów o równej długości."""
    if len(a) != len(b):
        raise ValueError(f"Bloki do operacji XOR muszą mieć równą długość ({len(a)} != {len(b)}).")
    return bytes(x ^ y for x, y in zip(a, b))


def _validate_iv(iv: bytes) -> None:
    if not isinstance(iv, (bytes, bytearray)) or len(iv) != BLOCK_SIZE:
        raise ValueError(f"Wektor IV musi mieć dokładnie {BLOCK_SIZE} bajtów.")


# --- TRYB ECB ---

def encrypt_ecb(data: bytes, key: bytes, rounds: int = 2) -> bytes:
    """Dodaje padding PKCS#7 i szyfruje każdy blok osobno w trybie ECB."""
    padded = pad(data)
    blocks = split_blocks(padded)
    encrypted_blocks = [E_k(blk, key, rounds) for blk in blocks]
    return join_blocks(encrypted_blocks)


def decrypt_ecb(
    ciphertext: bytes, key: bytes, rounds: int = 2, unpad_output: bool = True
) -> bytes:
    """Deszyfruje każdy blok osobno w trybie ECB i usuwa padding PKCS#7."""
    if not ciphertext or len(ciphertext) % BLOCK_SIZE != 0:
        raise ValueError("Szyfrogram ECB jest pusty lub jego długość nie jest wielokrotnością 8 bajtów.")
    blocks = split_blocks(ciphertext)
    decrypted_blocks = [D_k(blk, key, rounds) for blk in blocks]
    raw = join_blocks(decrypted_blocks)
    return unpad(raw) if unpad_output else raw


# --- TRYB CBC ---

def encrypt_cbc(data: bytes, key: bytes, iv: bytes, rounds: int = 2) -> bytes:
    """Dodaje padding PKCS#7 i szyfruje dane w trybie CBC."""
    _validate_iv(iv)
    padded = pad(data)
    blocks = split_blocks(padded)
    encrypted_blocks: List[bytes] = []
    prev = bytes(iv)

    for blk in blocks:
        xored = xor_bytes(blk, prev)
        cipher_blk = E_k(xored, key, rounds)
        encrypted_blocks.append(cipher_blk)
        prev = cipher_blk

    return join_blocks(encrypted_blocks)


def decrypt_cbc(
    ciphertext: bytes, key: bytes, iv: bytes, rounds: int = 2, unpad_output: bool = True
) -> bytes:
    """Deszyfruje dane w trybie CBC i usuwa padding PKCS#7."""
    _validate_iv(iv)
    if not ciphertext or len(ciphertext) % BLOCK_SIZE != 0:
        raise ValueError("Szyfrogram CBC jest pusty lub jego długość nie jest wielokrotnością 8 bajtów.")
    blocks = split_blocks(ciphertext)
    decrypted_blocks: List[bytes] = []
    prev = bytes(iv)

    for cipher_blk in blocks:
        dec_blk = D_k(cipher_blk, key, rounds)
        plain_blk = xor_bytes(dec_blk, prev)
        decrypted_blocks.append(plain_blk)
        prev = cipher_blk

    raw = join_blocks(decrypted_blocks)
    return unpad(raw) if unpad_output else raw


# --- TRYB CFB ---

def encrypt_cfb(data: bytes, key: bytes, iv: bytes, rounds: int = 2) -> bytes:
    """Dodaje padding PKCS#7 i szyfruje dane w trybie CFB (64-bitowym)."""
    _validate_iv(iv)
    padded = pad(data)
    blocks = split_blocks(padded)
    encrypted_blocks: List[bytes] = []
    feedback = bytes(iv)

    for blk in blocks:
        keystream = E_k(feedback, key, rounds)
        cipher_blk = xor_bytes(blk, keystream)
        encrypted_blocks.append(cipher_blk)
        feedback = cipher_blk

    return join_blocks(encrypted_blocks)


def decrypt_cfb(
    ciphertext: bytes, key: bytes, iv: bytes, rounds: int = 2, unpad_output: bool = True
) -> bytes:
    """Deszyfruje dane w trybie CFB (używa E_k na poprzednim bloku szyfrogramu) i usuwa padding."""
    _validate_iv(iv)
    if not ciphertext or len(ciphertext) % BLOCK_SIZE != 0:
        raise ValueError("Szyfrogram CFB jest pusty lub jego długość nie jest wielokrotnością 8 bajtów.")
    blocks = split_blocks(ciphertext)
    decrypted_blocks: List[bytes] = []
    feedback = bytes(iv)

    for cipher_blk in blocks:
        keystream = E_k(feedback, key, rounds)
        plain_blk = xor_bytes(cipher_blk, keystream)
        decrypted_blocks.append(plain_blk)
        feedback = cipher_blk

    raw = join_blocks(decrypted_blocks)
    return unpad(raw) if unpad_output else raw


# --- OPERACJE NA PLIKACH ---

def encrypt_file(
    in_path: str, out_path: str, key: bytes, iv: bytes, mode: str, rounds: int = 2
) -> None:
    """Wczytuje plik, szyfruje wybranym trybem (ECB/CBC/CFB) i zapisuje wynik (iv + ciphertext dla CBC/CFB)."""
    data = read_file(in_path)
    mode_up = mode.strip().upper()

    if mode_up == "ECB":
        payload = encrypt_ecb(data, key, rounds)
    elif mode_up == "CBC":
        _validate_iv(iv)
        payload = bytes(iv) + encrypt_cbc(data, key, iv, rounds)
    elif mode_up == "CFB":
        _validate_iv(iv)
        payload = bytes(iv) + encrypt_cfb(data, key, iv, rounds)
    else:
        raise ValueError(f"Nieznany tryb szyfrowania: {mode}. Dozwolone: ECB, CBC, CFB.")

    write_file(out_path, payload)


def decrypt_file(
    in_path: str, out_path: str, key: bytes, iv: bytes, mode: str, rounds: int = 2
) -> None:
    """
    Wczytuje zaszyfrowany plik, deszyfruje wybranym trybem, usuwa padding i zapisuje wynik.
    Jeśli plik dla CBC/CFB zawiera dołączony na początku wektor IV (zapisany przez encrypt_file),
    jest on automatycznie odczytywany (lub używany jest przekazany parametr iv, gdy podano).
    """
    raw = read_file(in_path)
    mode_up = mode.strip().upper()

    if mode_up == "ECB":
        plaintext = decrypt_ecb(raw, key, rounds)
    elif mode_up in ("CBC", "CFB"):
        if len(raw) < 2 * BLOCK_SIZE:
            raise ValueError("Plik zaszyfrowany jest zbyt krótki, aby zawierać IV oraz blok danych.")
        file_iv = raw[:BLOCK_SIZE]
        ciphertext = raw[BLOCK_SIZE:]
        active_iv = bytes(iv) if iv else file_iv
        if mode_up == "CBC":
            plaintext = decrypt_cbc(ciphertext, key, active_iv, rounds)
        else:
            plaintext = decrypt_cfb(ciphertext, key, active_iv, rounds)
    else:
        raise ValueError(f"Nieznany tryb deszyfrowania: {mode}. Dozwolone: ECB, CBC, CFB.")

    write_file(out_path, plaintext)