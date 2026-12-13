# -*- coding: utf-8 -*-
"""
GRUPA 2 - Tryby pracy, pliki i padding  (+ ECB uzywany przez Grupe 3).

Korzysta wylacznie z interfejsu Grupy 1: E_k(block, key, rounds), D_k(...).

Uzycie z linii polecen:
    python modes.py genkey klucz.txt
    python modes.py encrypt jawny.txt szyfr.bin --key klucz.txt --mode cbc --rounds 16
    python modes.py decrypt szyfr.bin odszyfrowany.txt --key klucz.txt
"""
import argparse
import os
import sys
import unicodedata

from des_core import E_k, D_k

BLOCK = 8  # 64 bity


# ---------------------------------------------------------------------------
# Wyjatki - zeby program nigdy sie "nie wysypal" tracebackiem
# ---------------------------------------------------------------------------

class DesLabError(Exception):
    """Bazowy blad programu."""


class KeyFormatError(DesLabError):
    pass


class PaddingError(DesLabError):
    pass


class WrongKeyError(DesLabError):
    pass


class FileFormatError(DesLabError):
    pass


# ---------------------------------------------------------------------------
# Bity <-> bajty, tekst <-> bity (metoda ze slajdow 11-12: 7 bitow + parzystosc)
# ---------------------------------------------------------------------------

def bytes_to_bits(data):
    """bytes -> lista bitow [b7..b0, b7..b0, ...] (MSB najpierw)."""
    return [(byte >> (7 - i)) & 1 for byte in data for i in range(8)]


def bits_to_bytes(bits):
    if len(bits) % 8:
        raise ValueError("liczba bitow musi byc wielokrotnoscia 8")
    out = bytearray()
    for i in range(0, len(bits), 8):
        v = 0
        for b in bits[i:i + 8]:
            v = (v << 1) | b
        out.append(v)
    return bytes(out)


_PL_EXTRA = {"ł": "l", "Ł": "L"}  # nie rozkladaja sie przez NFKD


def strip_diacritics(text):
    """Usuwanie znakow diakrytycznych (A-ogonek -> A, z-kropka -> z)."""
    text = "".join(_PL_EXTRA.get(ch, ch) for ch in text)
    norm = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in norm if not unicodedata.combining(ch))


def text_to_bits7p(text):
    """Tekst -> ciag bitow: kazdy znak 7 bitow ASCII + bit parzystosci
    b0 = b7^b6^...^b1 (dokladnie jak w przykladzie 'Adas1' ze slajdu 12)."""
    ascii_text = strip_diacritics(text)
    bits = []
    for ch in ascii_text:
        code = ord(ch)
        if code > 127:
            raise ValueError("znak %r nie miesci sie w 7 bitach" % ch)
        seven = [int(c) for c in bin(code)[2:].zfill(7)]
        parity = 0
        for b in seven:
            parity ^= b
        bits.extend(seven + [parity])
    return bits


def bits7p_to_text(bits, check_parity=True):
    """Odwrotnosc text_to_bits7p; sprawdza bit parzystosci kazdego znaku."""
    if len(bits) % 8:
        raise ValueError("liczba bitow musi byc wielokrotnoscia 8")
    chars = []
    for i in range(0, len(bits), 8):
        seven, parity = bits[i:i + 7], bits[i + 7]
        p = 0
        for b in seven:
            p ^= b
        if check_parity and p != parity:
            raise WrongKeyError("bledny bit parzystosci w znaku nr %d - "
                                "zly klucz lub uszkodzony szyfrogram" % (i // 8))
        v = 0
        for b in seven:
            v = (v << 1) | b
        chars.append(chr(v))
    return "".join(chars)


# ---------------------------------------------------------------------------
# Padding (slajd 2: zerowy, bitowy "1000..."; + PKCS#7 jako trzeci wariant)
# ---------------------------------------------------------------------------

PADDINGS = ("bit", "pkcs7", "zero")


def pad(data, scheme="bit"):
    n = BLOCK - (len(data) % BLOCK)            # zawsze 1..8 bajtow
    if scheme == "bit":                         # jedynka i zera (ISO/IEC 7816-4)
        return data + b"\x80" + b"\x00" * (n - 1)
    if scheme == "pkcs7":
        return data + bytes([n]) * n
    if scheme == "zero":                        # niejednoznaczny! tylko do porownan
        return data + b"\x00" * (n if len(data) % BLOCK else 0)
    raise ValueError("nieznany padding: %s" % scheme)


def unpad(data, scheme="bit"):
    if len(data) % BLOCK or not data and scheme != "zero":
        raise PaddingError("dlugosc danych nie jest wielokrotnoscia 8 bajtow")
    if scheme == "bit":
        tail = data[-BLOCK:]
        i = len(tail) - 1
        while i >= 0 and tail[i] == 0:
            i -= 1
        if i < 0 or tail[i] != 0x80:
            raise PaddingError("uszkodzony padding (brak bajtu 0x80)")
        return data[:len(data) - BLOCK + i]
    if scheme == "pkcs7":
        n = data[-1]
        if not 1 <= n <= BLOCK or data[-n:] != bytes([n]) * n:
            raise PaddingError("uszkodzony padding PKCS#7")
        return data[:-n]
    if scheme == "zero":
        return data.rstrip(b"\x00")
    raise ValueError("nieznany padding: %s" % scheme)


# ---------------------------------------------------------------------------
# Bloki
# ---------------------------------------------------------------------------

def split_blocks(data):
    return [data[i:i + BLOCK] for i in range(0, len(data), BLOCK)]


def xor(a, b):
    return bytes(x ^ y for x, y in zip(a, b))


def _need_full_blocks(data, mode):
    if len(data) % BLOCK:
        raise ValueError("%s: dane musza byc wielokrotnoscia 8 bajtow "
                         "(uzyj pad())" % mode)


def _check_iv(iv):
    if not isinstance(iv, (bytes, bytearray)) or len(iv) != BLOCK:
        raise KeyFormatError("IV musi miec dokladnie 8 bajtow")


# ---------------------------------------------------------------------------
# Tryby pracy (slajdy 8-10).  enc/dec = funkcje blokowe (domyslnie DES Grupy 1)
# ---------------------------------------------------------------------------

def ecb_encrypt(data, key, rounds=2, enc=E_k):
    """Y_i = E_k(X_i)"""
    _need_full_blocks(data, "ECB")
    return b"".join(enc(b, key, rounds) for b in split_blocks(data))


def ecb_decrypt(data, key, rounds=2, dec=D_k):
    """X_i = D_k(Y_i)"""
    _need_full_blocks(data, "ECB")
    return b"".join(dec(b, key, rounds) for b in split_blocks(data))


def cbc_encrypt(data, key, iv, rounds=2, enc=E_k):
    """Y_1 = E_k(X_1 xor IV),  Y_i = E_k(X_i xor Y_{i-1})"""
    _need_full_blocks(data, "CBC")
    _check_iv(iv)
    prev, out = iv, []
    for x in split_blocks(data):
        prev = enc(xor(x, prev), key, rounds)
        out.append(prev)
    return b"".join(out)


def cbc_decrypt(data, key, iv, rounds=2, dec=D_k):
    """X_1 = D_k(Y_1) xor IV,  X_i = D_k(Y_i) xor Y_{i-1}"""
    _need_full_blocks(data, "CBC")
    _check_iv(iv)
    prev, out = iv, []
    for y in split_blocks(data):
        out.append(xor(dec(y, key, rounds), prev))
        prev = y
    return b"".join(out)


def cfb_encrypt(data, key, iv, rounds=2, enc=E_k):
    """Y_1 = E_k(IV) xor X_1,  Y_i = E_k(Y_{i-1}) xor X_i.
    Dziala tez dla niepelnego ostatniego bloku (strumien obcinany)."""
    _check_iv(iv)
    prev, out = iv, []
    for x in split_blocks(data):
        y = xor(x, enc(prev, key, rounds))
        out.append(y)
        prev = y
    return b"".join(out)


def cfb_decrypt(data, key, iv, rounds=2, enc=E_k):
    """X_i = E_k(Y_{i-1}) xor Y_i   (Y_0 = IV).
    UWAGA: w CFB deszyfrowanie tez uzywa E_k (nie D_k!) - slajd 10 podaje
    D_k(IV), co jest bledem; z D_k odszyfrowanie nie zadziala."""
    _check_iv(iv)
    prev, out = iv, []
    for y in split_blocks(data):
        out.append(xor(y, enc(prev, key, rounds)))
        prev = y
    return b"".join(out)


MODES = ("ecb", "cbc", "cfb")


def encrypt(data, key, mode, iv=None, rounds=2):
    """Szyfrowanie danych juz dopelnionych (ECB/CBC) lub dowolnych (CFB)."""
    mode = mode.lower()
    if mode == "ecb":
        return ecb_encrypt(data, key, rounds)
    if mode == "cbc":
        return cbc_encrypt(data, key, iv, rounds)
    if mode == "cfb":
        return cfb_encrypt(data, key, iv, rounds)
    raise ValueError("nieznany tryb: %s" % mode)


def decrypt(data, key, mode, iv=None, rounds=2):
    mode = mode.lower()
    if mode == "ecb":
        return ecb_decrypt(data, key, rounds)
    if mode == "cbc":
        return cbc_decrypt(data, key, iv, rounds)
    if mode == "cfb":
        return cfb_decrypt(data, key, iv, rounds)
    raise ValueError("nieznany tryb: %s" % mode)


# ---------------------------------------------------------------------------
# Klucz: wczytanie / walidacja / losowanie
# ---------------------------------------------------------------------------

def parse_key(text):
    """Klucz jako 16 cyfr hex (spacje/':' dozwolone) -> bytes(8)."""
    if isinstance(text, (bytes, bytearray)):
        try:
            text = text.decode("ascii")
        except UnicodeDecodeError:
            raise KeyFormatError("plik klucza nie jest tekstem ASCII (oczekiwano 16 cyfr hex)")
    cleaned = "".join(ch for ch in text.strip() if ch not in " :-\t\r\n")
    if cleaned.lower().startswith("0x"):
        cleaned = cleaned[2:]
    if len(cleaned) != 16:
        raise KeyFormatError("klucz musi miec 16 cyfr szesnastkowych (64 bity), "
                             "podano %d znakow" % len(cleaned))
    try:
        return bytes.fromhex(cleaned)
    except ValueError:
        raise KeyFormatError("klucz zawiera znaki spoza 0-9, A-F")


def read_key_file(path):
    if not os.path.isfile(path):
        raise FileNotFoundError("brak pliku klucza: %s" % path)
    with open(path, "rb") as f:
        return parse_key(f.read())


def set_odd_parity(key):
    """DES: co 8. bit klucza to bit (nie)parzystosci - ustawiamy go poprawnie."""
    out = bytearray()
    for b in key:
        b &= 0xFE
        out.append(b | (bin(b).count("1") % 2 == 0))
    return bytes(out)


def random_key():
    return set_odd_parity(os.urandom(8))


def random_iv():
    return os.urandom(8)


# ---------------------------------------------------------------------------
# Format pliku zaszyfrowanego
#   'DESL' | wersja(1) | tryb(1) | rundy(1) | padding(1) | IV(8) | KCV(4) | szyfrogram
# KCV (key check value) = pierwsze 4 bajty E_k(0^64) -> wykrycie zlego klucza.
# ---------------------------------------------------------------------------

MAGIC = b"DESL"
HEADER_LEN = 4 + 4 + 8 + 4


def key_check_value(key, rounds):
    return E_k(b"\x00" * 8, key, rounds)[:4]


def encrypt_bytes(plain, key, mode="cbc", rounds=2, padding="bit", iv=None):
    mode = mode.lower()
    if mode not in MODES:
        raise ValueError("nieznany tryb: %s" % mode)
    if padding not in PADDINGS:
        raise ValueError("nieznany padding: %s" % padding)
    if iv is None:
        iv = random_iv() if mode != "ecb" else b"\x00" * 8
    body = encrypt(pad(plain, padding), key, mode, iv, rounds)
    header = (MAGIC + bytes([1, MODES.index(mode), rounds, PADDINGS.index(padding)])
              + iv + key_check_value(key, rounds))
    return header + body


def decrypt_bytes(blob, key):
    if len(blob) < HEADER_LEN or blob[:4] != MAGIC:
        raise FileFormatError("to nie jest plik zaszyfrowany tym programem (brak naglowka DESL)")
    version, mode_i, rounds, pad_i = blob[4], blob[5], blob[6], blob[7]
    if version != 1 or mode_i >= len(MODES) or not 1 <= rounds <= 16 or pad_i >= len(PADDINGS):
        raise FileFormatError("uszkodzony naglowek pliku")
    iv, kcv, body = blob[8:16], blob[16:20], blob[HEADER_LEN:]
    if len(body) % BLOCK:
        raise FileFormatError("dlugosc szyfrogramu nie jest wielokrotnoscia 8 bajtow "
                              "(plik obciety/uszkodzony)")
    if key_check_value(key, rounds) != kcv:
        raise WrongKeyError("bledny klucz (niezgodna wartosc kontrolna klucza)")
    plain_padded = decrypt(body, key, MODES[mode_i], iv, rounds)
    return unpad(plain_padded, PADDINGS[pad_i])


def encrypt_file(in_path, out_path, key, mode="cbc", rounds=2, padding="bit", iv=None):
    if not os.path.isfile(in_path):
        raise FileNotFoundError("brak pliku: %s" % in_path)
    with open(in_path, "rb") as f:
        data = f.read()
    blob = encrypt_bytes(data, key, mode, rounds, padding, iv)
    with open(out_path, "wb") as f:
        f.write(blob)
    return blob


def decrypt_file(in_path, out_path, key):
    if not os.path.isfile(in_path):
        raise FileNotFoundError("brak pliku: %s" % in_path)
    with open(in_path, "rb") as f:
        blob = f.read()
    data = decrypt_bytes(blob, key)
    with open(out_path, "wb") as f:
        f.write(data)
    return data


# ---------------------------------------------------------------------------
# Tekst przez bity 7+parzystosc (pelna sciezka ze slajdow, dla tekstu)
# ---------------------------------------------------------------------------

def encrypt_text_7p(text, key, mode="cbc", rounds=2, iv=None):
    data = bits_to_bytes(text_to_bits7p(text))
    return encrypt_bytes(data, key, mode, rounds, "bit", iv)


def decrypt_text_7p(blob, key):
    return bits7p_to_text(bytes_to_bits(decrypt_bytes(blob, key)))


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main(argv=None):
    ap = argparse.ArgumentParser(description="DES (Feistel) - szyfrowanie plikow ECB/CBC/CFB")
    sub = ap.add_subparsers(dest="cmd")

    g = sub.add_parser("genkey", help="wylosuj klucz i zapisz do pliku (hex)")
    g.add_argument("keyfile")

    for name in ("encrypt", "decrypt"):
        p = sub.add_parser(name)
        p.add_argument("infile")
        p.add_argument("outfile")
        p.add_argument("--key", required=True, help="plik z kluczem (16 cyfr hex)")
        if name == "encrypt":
            p.add_argument("--mode", default="cbc", choices=MODES)
            p.add_argument("--rounds", type=int, default=2)
            p.add_argument("--padding", default="bit", choices=PADDINGS)
            p.add_argument("--iv", help="IV jako 16 cyfr hex (domyslnie losowy)")
    args = ap.parse_args(argv)

    try:
        if args.cmd == "genkey":
            k = random_key()
            with open(args.keyfile, "w") as f:
                f.write(k.hex().upper() + "\n")
            print("Zapisano klucz %s do %s" % (k.hex().upper(), args.keyfile))
        elif args.cmd == "encrypt":
            key = read_key_file(args.key)
            iv = parse_key(args.iv) if args.iv else None
            blob = encrypt_file(args.infile, args.outfile, key, args.mode,
                                args.rounds, args.padding, iv)
            print("OK: zaszyfrowano %s -> %s (%s, %d rund, IV=%s, %d B)" % (
                args.infile, args.outfile, args.mode.upper(), args.rounds,
                blob[8:16].hex().upper(), len(blob)))
        elif args.cmd == "decrypt":
            key = read_key_file(args.key)
            data = decrypt_file(args.infile, args.outfile, key)
            print("OK: odszyfrowano %s -> %s (%d B)" % (args.infile, args.outfile, len(data)))
        else:
            ap.print_help()
            return 2
    except (DesLabError, FileNotFoundError, ValueError, OSError) as e:
        print("BLAD: %s" % e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
