"""Block modes (ECB, CBC, CFB-64), padding, key parsing, and file helpers."""
from __future__ import annotations
import secrets
import unicodedata
from pathlib import Path
from des_core import E_k, D_k

BLOCK_SIZE = 8


class KeyFormatError(ValueError):
    pass


class PaddingError(ValueError):
    pass


class ParityError(ValueError):
    pass


class ModeError(ValueError):
    pass


def random_key() -> bytes:
    return secrets.token_bytes(BLOCK_SIZE)


def random_iv() -> bytes:
    return secrets.token_bytes(BLOCK_SIZE)


def _parse_8byte_str(s: str) -> bytes:
    stripped = s.strip()
    if len(stripped) == 16:
        try:
            return bytes.fromhex(stripped)
        except ValueError:
            pass
    return stripped.encode("utf-8")


def parse_key(value: str | bytes, is_file: bool = False) -> bytes:
    """Parse an 8-byte key from raw bytes, 16-char hex, 8-char text, or a file."""
    try:
        if is_file:
            if not isinstance(value, (str, Path)):
                raise TypeError("Ścieżka do pliku klucza musi być tekstem.")
            raw = Path(value).read_bytes()
            if len(raw) != BLOCK_SIZE:
                raw = _parse_8byte_str(raw.decode("utf-8"))
        elif isinstance(value, str):
            raw = _parse_8byte_str(value)
        else:
            raw = bytes(value)
    except (OSError, TypeError, UnicodeDecodeError, ValueError) as exc:
        raise KeyFormatError(f"Nie można odczytać klucza: {exc}") from exc

    if len(raw) != BLOCK_SIZE:
        raise KeyFormatError("Klucz musi mieć dokładnie 8 bajtów (lub 16 znaków hex).")
    return raw


def parse_iv(value: str | bytes) -> bytes:
    try:
        if isinstance(value, str):
            raw = _parse_8byte_str(value)
        else:
            raw = bytes(value)
    except (ValueError, TypeError) as exc:
        raise ValueError("Niepoprawny format IV.") from exc
    if len(raw) != BLOCK_SIZE:
        raise ValueError("IV musi mieć dokładnie 8 bajtów (lub 16 znaków hex).")
    return raw


def pad_pkcs7(data: bytes) -> bytes:
    n = BLOCK_SIZE - (len(data) % BLOCK_SIZE)
    return data + bytes([n]) * n


def unpad_pkcs7(data: bytes) -> bytes:
    if not data or len(data) % BLOCK_SIZE:
        raise PaddingError("Dane z paddingiem muszą być niepuste i wielokrotnością 8 bajtów.")
    n = data[-1]
    if not 1 <= n <= BLOCK_SIZE or data[-n:] != bytes([n]) * n:
        raise PaddingError("Niepoprawny padding PKCS#7 (możliwy błędny klucz lub uszkodzony plik).")
    return data[:-n]


def _xor(a: bytes, b: bytes) -> bytes:
    return bytes(x ^ y for x, y in zip(a, b))


def crypt_bytes(
    data: bytes,
    key: bytes,
    mode: str = "CBC",
    iv: bytes | None = None,
    rounds: int = 16,
    decrypt: bool = False,
    padding: bool = True,
) -> bytes:
    mode = mode.upper()
    if mode not in {"ECB", "CBC", "CFB"}:
        raise ModeError(f"Nieznany tryb: {mode}")
    if not isinstance(key, bytes) or len(key) != BLOCK_SIZE:
        raise KeyFormatError("Klucz musi mieć dokładnie 8 bajtów.")
    if mode != "ECB" and (not isinstance(iv, bytes) or len(iv) != BLOCK_SIZE):
        raise ValueError("Tryby CBC i CFB wymagają IV o długości 8 bajtów.")

    if mode == "CFB":
        source = data if decrypt else (pad_pkcs7(data) if padding else data)
        if len(source) % BLOCK_SIZE:
            raise ValueError("CFB-64 wymaga pełnych bloków 8-bajtowych; włącz padding.")
        out = []
        prev = iv
        for i in range(0, len(source), BLOCK_SIZE):
            chunk = source[i:i + BLOCK_SIZE]
            stream = E_k(prev, key, rounds)
            result = _xor(chunk, stream)
            out.append(result)
            prev = chunk if decrypt else result
        joined = b"".join(out)
        return unpad_pkcs7(joined) if decrypt and padding else joined

    if decrypt:
        if len(data) % BLOCK_SIZE:
            raise ValueError("Szyfrogram musi mieć długość będącą wielokrotnością 8 bajtów.")
        out = []
        prev = iv
        for i in range(0, len(data), BLOCK_SIZE):
            chunk = data[i:i + BLOCK_SIZE]
            plain = D_k(chunk, key, rounds)
            if mode == "CBC":
                plain = _xor(plain, prev)
                prev = chunk
            out.append(plain)
        joined = b"".join(out)
        return unpad_pkcs7(joined) if padding else joined

    source = pad_pkcs7(data) if padding else data
    if len(source) % BLOCK_SIZE:
        raise ValueError("Dane muszą być wielokrotnością 8 bajtów, gdy padding jest wyłączony.")
    out = []
    prev = iv
    for i in range(0, len(source), BLOCK_SIZE):
        chunk = source[i:i + BLOCK_SIZE]
        if mode == "CBC":
            chunk = _xor(chunk, prev)
        enc = E_k(chunk, key, rounds)
        out.append(enc)
        if mode == "CBC":
            prev = enc
    return b"".join(out)


def normalize_ascii(text: str) -> str:
    """Remove diacritics (including Polish ł/Ł) and keep 7-bit ASCII characters."""
    text = text.translate(str.maketrans({"ł": "l", "Ł": "L", "đ": "d", "Đ": "D"}))
    expanded = unicodedata.normalize("NFKD", text)
    return "".join(c for c in expanded if not unicodedata.combining(c) and ord(c) < 128)


def encode_ascii_parity(text: str) -> bytes:
    """Encode normalized 7-bit ASCII with even parity in the LSB (b7..b1 || b0)."""
    out = bytearray()
    for ch in normalize_ascii(text):
        v = ord(ch)
        if v > 127:
            raise ValueError("Tekst poza zakresem 7-bit ASCII.")
        parity = v.bit_count() & 1
        out.append((v << 1) | parity)
    return bytes(out)


def decode_ascii_parity(data: bytes) -> str:
    """Decode bytes with even parity in the LSB and verify every byte."""
    chars = []
    for b in data:
        v = b >> 1
        parity = b & 1
        if parity != (v.bit_count() & 1):
            raise ParityError("Błąd bitu parzystości (możliwy błędny klucz lub uszkodzone dane).")
        chars.append(chr(v))
    return "".join(chars)


def encrypt_file(
    input_path: str,
    output_path: str,
    key: bytes,
    mode: str = "CBC",
    iv: bytes | None = None,
    rounds: int = 16,
    prepend_iv: bool = False,
    ascii_parity: bool = False,
) -> bytes | None:
    src = Path(input_path)
    if ascii_parity:
        data = encode_ascii_parity(src.read_text(encoding="utf-8"))
    else:
        data = src.read_bytes()

    if mode.upper() != "ECB" and iv is None:
        iv = random_iv()
    encrypted = crypt_bytes(data, key, mode, iv, rounds, decrypt=False, padding=True)
    payload = (iv + encrypted) if (prepend_iv and mode.upper() != "ECB") else encrypted
    Path(output_path).write_bytes(payload)
    return iv


def decrypt_file(
    input_path: str,
    output_path: str,
    key: bytes,
    mode: str = "CBC",
    iv: bytes | None = None,
    rounds: int = 16,
    has_prepended_iv: bool = False,
    ascii_parity: bool = False,
) -> None:
    data = Path(input_path).read_bytes()
    if has_prepended_iv and mode.upper() != "ECB":
        if len(data) < BLOCK_SIZE:
            raise ValueError("Plik nie zawiera kompletnego wektora IV (8 bajtów).")
        iv, data = data[:BLOCK_SIZE], data[BLOCK_SIZE:]

    result = crypt_bytes(data, key, mode, iv, rounds, decrypt=True, padding=True)
    out = Path(output_path)
    if ascii_parity:
        out.write_text(decode_ascii_parity(result), encoding="utf-8")
    else:
        out.write_bytes(result)
