# -*- coding: utf-8 -*-
"""
GRUPA 1 - Rdzen szyfru: siec Feistela i DES.

Interfejs dla pozostalych grup (uzgodniony w "Planie prac"):
    E_k(block, key, rounds=2) -> bytes   (blok 8 bajtow, klucz 8 bajtow)
    D_k(block, key, rounds=2) -> bytes

rounds = liczba rund DES (1..16). rounds=16 to pelny, standardowy DES
(zgodny bit w bit z wektorami testowymi FIPS 46 / NBS).

Konwencja numeracji bitow jak w standardzie DES: bit 1 = najstarszy (MSB).
"""

# ---------------------------------------------------------------------------
# Tablice standardu DES (FIPS 46-3)
# ---------------------------------------------------------------------------

# Permutacja poczatkowa IP (64 -> 64)
IP = [58, 50, 42, 34, 26, 18, 10, 2,
      60, 52, 44, 36, 28, 20, 12, 4,
      62, 54, 46, 38, 30, 22, 14, 6,
      64, 56, 48, 40, 32, 24, 16, 8,
      57, 49, 41, 33, 25, 17, 9, 1,
      59, 51, 43, 35, 27, 19, 11, 3,
      61, 53, 45, 37, 29, 21, 13, 5,
      63, 55, 47, 39, 31, 23, 15, 7]

# Permutacja koncowa FP = IP^-1 (64 -> 64)
FP = [40, 8, 48, 16, 56, 24, 64, 32,
      39, 7, 47, 15, 55, 23, 63, 31,
      38, 6, 46, 14, 54, 22, 62, 30,
      37, 5, 45, 13, 53, 21, 61, 29,
      36, 4, 44, 12, 52, 20, 60, 28,
      35, 3, 43, 11, 51, 19, 59, 27,
      34, 2, 42, 10, 50, 18, 58, 26,
      33, 1, 41, 9, 49, 17, 57, 25]

# Rozszerzenie E (32 -> 48)
E = [32, 1, 2, 3, 4, 5,
     4, 5, 6, 7, 8, 9,
     8, 9, 10, 11, 12, 13,
     12, 13, 14, 15, 16, 17,
     16, 17, 18, 19, 20, 21,
     20, 21, 22, 23, 24, 25,
     24, 25, 26, 27, 28, 29,
     28, 29, 30, 31, 32, 1]

# Permutacja P (32 -> 32)
P = [16, 7, 20, 21, 29, 12, 28, 17,
     1, 15, 23, 26, 5, 18, 31, 10,
     2, 8, 24, 14, 32, 27, 3, 9,
     19, 13, 30, 6, 22, 11, 4, 25]

# Harmonogram podkluczy: PC-1 (64 -> 56), PC-2 (56 -> 48), przesuniecia
PC1 = [57, 49, 41, 33, 25, 17, 9,
       1, 58, 50, 42, 34, 26, 18,
       10, 2, 59, 51, 43, 35, 27,
       19, 11, 3, 60, 52, 44, 36,
       63, 55, 47, 39, 31, 23, 15,
       7, 62, 54, 46, 38, 30, 22,
       14, 6, 61, 53, 45, 37, 29,
       21, 13, 5, 28, 20, 12, 4]

PC2 = [14, 17, 11, 24, 1, 5,
       3, 28, 15, 6, 21, 10,
       23, 19, 12, 4, 26, 8,
       16, 7, 27, 20, 13, 2,
       41, 52, 31, 37, 47, 55,
       30, 40, 51, 45, 33, 48,
       44, 49, 39, 56, 34, 53,
       46, 42, 50, 36, 29, 32]

SHIFTS = [1, 1, 2, 2, 2, 2, 2, 2, 1, 2, 2, 2, 2, 2, 2, 1]

# S-boxy S1..S8: 4 wiersze x 16 kolumn
SBOX = [
    # S1
    [[14, 4, 13, 1, 2, 15, 11, 8, 3, 10, 6, 12, 5, 9, 0, 7],
     [0, 15, 7, 4, 14, 2, 13, 1, 10, 6, 12, 11, 9, 5, 3, 8],
     [4, 1, 14, 8, 13, 6, 2, 11, 15, 12, 9, 7, 3, 10, 5, 0],
     [15, 12, 8, 2, 4, 9, 1, 7, 5, 11, 3, 14, 10, 0, 6, 13]],
    # S2
    [[15, 1, 8, 14, 6, 11, 3, 4, 9, 7, 2, 13, 12, 0, 5, 10],
     [3, 13, 4, 7, 15, 2, 8, 14, 12, 0, 1, 10, 6, 9, 11, 5],
     [0, 14, 7, 11, 10, 4, 13, 1, 5, 8, 12, 6, 9, 3, 2, 15],
     [13, 8, 10, 1, 3, 15, 4, 2, 11, 6, 7, 12, 0, 5, 14, 9]],
    # S3
    [[10, 0, 9, 14, 6, 3, 15, 5, 1, 13, 12, 7, 11, 4, 2, 8],
     [13, 7, 0, 9, 3, 4, 6, 10, 2, 8, 5, 14, 12, 11, 15, 1],
     [13, 6, 4, 9, 8, 15, 3, 0, 11, 1, 2, 12, 5, 10, 14, 7],
     [1, 10, 13, 0, 6, 9, 8, 7, 4, 15, 14, 3, 11, 5, 2, 12]],
    # S4
    [[7, 13, 14, 3, 0, 6, 9, 10, 1, 2, 8, 5, 11, 12, 4, 15],
     [13, 8, 11, 5, 6, 15, 0, 3, 4, 7, 2, 12, 1, 10, 14, 9],
     [10, 6, 9, 0, 12, 11, 7, 13, 15, 1, 3, 14, 5, 2, 8, 4],
     [3, 15, 0, 6, 10, 1, 13, 8, 9, 4, 5, 11, 12, 7, 2, 14]],
    # S5  (UWAGA: na slajdzie 18 w wierszu 0 jest "2 14 4 ..." - literowka,
    #      poprawnie "2 12 4 ...")
    [[2, 12, 4, 1, 7, 10, 11, 6, 8, 5, 3, 15, 13, 0, 14, 9],
     [14, 11, 2, 12, 4, 7, 13, 1, 5, 0, 15, 10, 3, 9, 8, 6],
     [4, 2, 1, 11, 10, 13, 7, 8, 15, 9, 12, 5, 6, 3, 0, 14],
     [11, 8, 12, 7, 1, 14, 2, 13, 6, 15, 0, 9, 10, 4, 5, 3]],
    # S6
    [[12, 1, 10, 15, 9, 2, 6, 8, 0, 13, 3, 4, 14, 7, 5, 11],
     [10, 15, 4, 2, 7, 12, 9, 5, 6, 1, 13, 14, 0, 11, 3, 8],
     [9, 14, 15, 5, 2, 8, 12, 3, 7, 0, 4, 10, 1, 13, 11, 6],
     [4, 3, 2, 12, 9, 5, 15, 10, 11, 14, 1, 7, 6, 0, 8, 13]],
    # S7  (UWAGA: na slajdzie 19 w wierszu 3 jest "... 1 4 0 7 ..." - literowka,
    #      poprawnie "... 1 4 10 7 ...")
    [[4, 11, 2, 14, 15, 0, 8, 13, 3, 12, 9, 7, 5, 10, 6, 1],
     [13, 0, 11, 7, 4, 9, 1, 10, 14, 3, 5, 12, 2, 15, 8, 6],
     [1, 4, 11, 13, 12, 3, 7, 14, 10, 15, 6, 8, 0, 5, 9, 2],
     [6, 11, 13, 8, 1, 4, 10, 7, 9, 5, 0, 15, 14, 2, 3, 12]],
    # S8
    [[13, 2, 8, 4, 6, 15, 11, 1, 10, 9, 3, 14, 5, 0, 12, 7],
     [1, 15, 13, 8, 10, 3, 7, 4, 12, 5, 6, 11, 0, 14, 9, 2],
     [7, 11, 4, 1, 9, 12, 14, 2, 0, 6, 10, 13, 15, 3, 5, 8],
     [2, 1, 14, 7, 4, 10, 8, 13, 15, 12, 9, 0, 3, 5, 6, 11]],
]

MASK32 = 0xFFFFFFFF
MASK28 = 0x0FFFFFFF


# ---------------------------------------------------------------------------
# Elementarne operacje (wersja "czytelna", bit po bicie)
# ---------------------------------------------------------------------------

def permute(x, table, in_bits):
    """Ogolna permutacja/selekcja bitow. table zawiera numery bitow 1..in_bits
    (1 = MSB). Wynik ma len(table) bitow."""
    out = 0
    for pos in table:
        out = (out << 1) | ((x >> (in_bits - pos)) & 1)
    return out


def initial_permutation(x64):
    return permute(x64, IP, 64)


def final_permutation(x64):
    return permute(x64, FP, 64)


def expand(r32):
    """Rozszerzenie E: 32 -> 48 bitow."""
    return permute(r32, E, 32)


def sbox_lookup(i, six_bits):
    """S-box nr i (0..7) dla 6-bitowego wejscia: wiersz = bit1 i bit6,
    kolumna = bity 2..5 (dokladnie jak na slajdzie 6)."""
    row = ((six_bits >> 4) & 0b10) | (six_bits & 1)
    col = (six_bits >> 1) & 0xF
    return SBOX[i][row][col]


def sboxes(x48):
    """8 S-boxow: 48 -> 32 bity."""
    out = 0
    for i in range(8):
        six = (x48 >> (42 - 6 * i)) & 0x3F
        out = (out << 4) | sbox_lookup(i, six)
    return out


def p_permutation(x32):
    return permute(x32, P, 32)


def feistel_f_slow(r32, k48):
    """Funkcja rundy F(R, K) = P(S(E(R) xor K)) - wersja krok po kroku."""
    return p_permutation(sboxes(expand(r32) ^ k48))


# ---------------------------------------------------------------------------
# Harmonogram podkluczy
# ---------------------------------------------------------------------------

def _rotl28(x, n):
    return ((x << n) | (x >> (28 - n))) & MASK28


def key_schedule(key64):
    """Zwraca liste 16 podkluczy 48-bitowych K1..K16."""
    cd = permute(key64, PC1, 64)            # 56 bitow
    c, d = cd >> 28, cd & MASK28
    subkeys = []
    for s in SHIFTS:
        c, d = _rotl28(c, s), _rotl28(d, s)
        subkeys.append(permute((c << 28) | d, PC2, 56))
    return subkeys


# ---------------------------------------------------------------------------
# Wersja szybka: tablice lookup generowane Z TYCH SAMYCH tablic standardu
# (permutacje bajt po bajcie, S-box polaczony z P w tzw. tablice SP)
# ---------------------------------------------------------------------------

def _byte_tables(table, in_bits):
    n_bytes = in_bits // 8
    tabs = []
    for b in range(n_bytes):
        shift = in_bits - 8 * (b + 1)
        tabs.append([permute(v << shift, table, in_bits) for v in range(256)])
    return tabs


_IP_T = _byte_tables(IP, 64)
_FP_T = _byte_tables(FP, 64)
_E_T = _byte_tables(E, 32)
_SP_T = [[permute(sbox_lookup(i, v) << (28 - 4 * i), P, 32) for v in range(64)]
         for i in range(8)]


def _perm64(x, t):
    return (t[0][(x >> 56) & 0xFF] | t[1][(x >> 48) & 0xFF] |
            t[2][(x >> 40) & 0xFF] | t[3][(x >> 32) & 0xFF] |
            t[4][(x >> 24) & 0xFF] | t[5][(x >> 16) & 0xFF] |
            t[6][(x >> 8) & 0xFF] | t[7][x & 0xFF])


def feistel_f(r, k):
    """Funkcja rundy F(R, K) - wersja szybka (wynik identyczny z feistel_f_slow)."""
    e = (_E_T[0][(r >> 24) & 0xFF] | _E_T[1][(r >> 16) & 0xFF] |
         _E_T[2][(r >> 8) & 0xFF] | _E_T[3][r & 0xFF]) ^ k
    sp = _SP_T
    return (sp[0][(e >> 42) & 0x3F] | sp[1][(e >> 36) & 0x3F] |
            sp[2][(e >> 30) & 0x3F] | sp[3][(e >> 24) & 0x3F] |
            sp[4][(e >> 18) & 0x3F] | sp[5][(e >> 12) & 0x3F] |
            sp[6][(e >> 6) & 0x3F] | sp[7][e & 0x3F])


# ---------------------------------------------------------------------------
# Siec Feistela
# ---------------------------------------------------------------------------

def feistel_rounds(x64, subkeys):
    """IP -> n rund Feistela (L_i = R_{i-1}, R_i = L_{i-1} xor F(R_{i-1}, K_i))
    -> zamiana polowek -> FP."""
    x = _perm64(x64, _IP_T)
    l, r = x >> 32, x & MASK32
    for k in subkeys:
        l, r = r, l ^ feistel_f(r, k)
    return _perm64((r << 32) | l, _FP_T)   # po ostatniej rundzie R||L


def _check_rounds(rounds):
    if not isinstance(rounds, int) or not 1 <= rounds <= 16:
        raise ValueError("rounds musi byc liczba calkowita z zakresu 1..16")


def _to_int(v, name):
    if isinstance(v, int):
        if not 0 <= v < 2 ** 64:
            raise ValueError("%s: liczba spoza zakresu 64 bitow" % name)
        return v
    if isinstance(v, (bytes, bytearray)):
        if len(v) != 8:
            raise ValueError("%s musi miec dokladnie 8 bajtow (ma %d)" % (name, len(v)))
        return int.from_bytes(v, "big")
    raise TypeError("%s: oczekiwano bytes(8) albo int" % name)


# Cache harmonogramu podkluczy (przyspiesza szyfrowanie wielu blokow tym samym kluczem)
_KS_CACHE = {}


def _subkeys(key_int):
    ks = _KS_CACHE.get(key_int)
    if ks is None:
        if len(_KS_CACHE) > 256:
            _KS_CACHE.clear()
        ks = _KS_CACHE[key_int] = key_schedule(key_int)
    return ks


def encrypt_int(x64, key64, rounds=2):
    _check_rounds(rounds)
    return feistel_rounds(x64, _subkeys(key64)[:rounds])


def decrypt_int(y64, key64, rounds=2):
    _check_rounds(rounds)
    return feistel_rounds(y64, _subkeys(key64)[:rounds][::-1])


# ---------------------------------------------------------------------------
# PUBLICZNY INTERFEJS dla Grup 2 i 3
# ---------------------------------------------------------------------------

def E_k(block, key, rounds=2):
    """Szyfrowanie jednego bloku 64-bit. block, key: bytes(8) lub int.
    Zwraca bytes(8). Domyslnie 2 rundy DES (wymaganie Grupy 1),
    rounds=16 -> pelny DES."""
    y = encrypt_int(_to_int(block, "block"), _to_int(key, "key"), rounds)
    return y.to_bytes(8, "big")


def D_k(block, key, rounds=2):
    """Deszyfrowanie jednego bloku 64-bit (podklucze w odwrotnej kolejnosci)."""
    x = decrypt_int(_to_int(block, "block"), _to_int(key, "key"), rounds)
    return x.to_bytes(8, "big")


# Atrapa z planu prac (krok 2): E/D jako XOR z kluczem - do testow integracji
def E_xor_dummy(block, key, rounds=2):
    return bytes(a ^ b for a, b in zip(block, key))


D_xor_dummy = E_xor_dummy


if __name__ == "__main__":
    # Szybka demonstracja: klasyczny wektor testowy DES
    k = bytes.fromhex("133457799BBCDFF1")
    p = bytes.fromhex("0123456789ABCDEF")
    c = E_k(p, k, 16)
    print("DES-16  E_k(0123456789ABCDEF, 133457799BBCDFF1) =", c.hex().upper(),
          "(oczekiwane 85E813540F0AB405)")
    print("D_k(E_k(x)) == x :", D_k(c, k, 16) == p)
    c2 = E_k(p, k)
    print("DES-2   E_k(...) =", c2.hex().upper(), " D_k ok:", D_k(c2, k) == p)
