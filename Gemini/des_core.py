"""
Moduł rdzenia algorytmu DES oraz sieci Feistela (zakres Grupy 1).
Operuje na bitach w kolejności Big-Endian (lista wartości 0 i 1)
oraz udostępnia interfejs E_k i D_k na 8-bajtowych obiektach bytes.
"""

from typing import List, Tuple

# Standardowe tablice permutacji DES (indeksowanie od 1 do N)
IP_TABLE: List[int] = [
    58, 50, 42, 34, 26, 18, 10, 2,
    60, 52, 44, 36, 28, 20, 12, 4,
    62, 54, 46, 38, 30, 22, 14, 6,
    64, 56, 48, 40, 32, 24, 16, 8,
    57, 49, 41, 33, 25, 17, 9,  1,
    59, 51, 43, 35, 27, 19, 11, 3,
    61, 53, 45, 37, 29, 21, 13, 5,
    63, 55, 47, 39, 31, 23, 15, 7,
]

FP_TABLE: List[int] = [
    40, 8, 48, 16, 56, 24, 64, 32,
    39, 7, 47, 15, 55, 23, 63, 31,
    38, 6, 46, 14, 54, 22, 62, 30,
    37, 5, 45, 13, 53, 21, 61, 29,
    36, 4, 44, 12, 52, 20, 60, 28,
    35, 3, 43, 11, 51, 19, 59, 27,
    34, 2, 42, 10, 50, 18, 58, 26,
    33, 1, 41, 9,  49, 17, 57, 25,
]

E_TABLE: List[int] = [
    32, 1,  2,  3,  4,  5,
    4,  5,  6,  7,  8,  9,
    8,  9,  10, 11, 12, 13,
    12, 13, 14, 15, 16, 17,
    16, 17, 18, 19, 20, 21,
    20, 21, 22, 23, 24, 25,
    24, 25, 26, 27, 28, 29,
    28, 29, 30, 31, 32, 1,
]

P_TABLE: List[int] = [
    16, 7,  20, 21,
    29, 12, 28, 17,
    1,  15, 23, 26,
    5,  18, 31, 10,
    2,  8,  24, 14,
    32, 27, 3,  9,
    19, 13, 30, 6,
    22, 11, 4,  25,
]

PC1: List[int] = [
    57, 49, 41, 33, 25, 17, 9,
    1,  58, 50, 42, 34, 26, 18,
    10, 2,  59, 51, 43, 35, 27,
    19, 11, 3,  60, 52, 44, 36,
    63, 55, 47, 39, 31, 23, 15,
    7,  62, 54, 46, 38, 30, 22,
    14, 6,  61, 53, 45, 37, 29,
    21, 13, 5,  28, 20, 12, 4,
]

PC2: List[int] = [
    14, 17, 11, 24, 1,  5,
    3,  28, 15, 6,  21, 10,
    23, 19, 12, 4,  26, 8,
    16, 7,  27, 20, 13, 2,
    41, 52, 31, 37, 47, 55,
    30, 40, 51, 45, 33, 48,
    44, 49, 39, 56, 34, 53,
    46, 42, 50, 36, 29, 32,
]

SHIFT_SCHEDULE: List[int] = [1, 1, 2, 2, 2, 2, 2, 2, 1, 2, 2, 2, 2, 2, 2, 1]

S1: List[List[int]] = [
    [14, 4,  13, 1,  2, 15, 11, 8,  3, 10, 6, 12, 5,  9, 0,  7],
    [0,  15, 7,  4, 14, 2,  13, 1, 10, 6, 12, 11, 9,  5, 3,  8],
    [4,  1,  14, 8, 13, 6,  2, 11, 15, 12, 9, 7,  3, 10, 5,  0],
    [15, 12, 8,  2,  4, 9,  1,  7,  5, 11, 3, 14, 10, 0, 6, 13],
]

S2: List[List[int]] = [
    [15, 1,  8, 14, 6, 11, 3,  4,  9, 7,  2, 13, 12, 0, 5, 10],
    [3,  13, 4,  7, 15, 2, 8, 14, 12, 0,  1, 10, 6,  9, 11, 5],
    [0,  14, 7, 11, 10, 4, 13, 1,  5, 8, 12,  6, 9,  3, 2, 15],
    [13, 8, 10,  1,  3, 15, 4, 2, 11, 6,  7, 12, 0,  5, 14, 9],
]

S3: List[List[int]] = [
    [10, 0,  9, 14, 6, 3, 15, 5,  1, 13, 12, 7, 11, 4,  2,  8],
    [13, 7,  0,  9, 3, 4,  6, 10, 2,  8,  5, 14, 12, 11, 15, 1],
    [13, 6,  4,  9, 8, 15, 3, 0, 11,  1,  2, 12, 5, 10, 14, 7],
    [1,  10, 13, 0, 6, 9,  8, 7,  4, 15, 14, 3, 11, 5,  2, 12],
]

S4: List[List[int]] = [
    [7,  13, 14, 3, 0,  6, 9, 10, 1, 2, 8,  5, 11, 12, 4, 15],
    [13, 8,  11, 5, 6, 15, 0,  3, 4, 7, 2, 12, 1,  10, 14, 9],
    [10, 6,  9,  0, 12, 11, 7, 13, 15, 1, 3, 14, 5,  2, 8, 4],
    [3,  15, 0,  6, 10, 1, 13, 8, 9, 4, 5, 11, 12, 7,  2, 14],
]

S5: List[List[int]] = [
    [2,  12, 4,  1, 7, 10, 11, 6,  8,  5, 3, 15, 13, 0, 14, 9],
    [14, 11, 2, 12, 4,  7, 13, 1,  5,  0, 15, 10, 3, 9,  8, 6],
    [4,  2,  1, 11, 10, 13, 7, 8, 15,  9, 12, 5,  6, 3,  0, 14],
    [11, 8, 12,  7, 1, 14, 2, 13,  6, 15, 0,  9, 10, 4,  5, 3],
]

S6: List[List[int]] = [
    [12, 1, 10, 15, 9, 2, 6,  8,  0, 13, 3,  4, 14, 7,  5, 11],
    [10, 15, 4,  2, 7, 12, 9, 5,  6,  1, 13, 14, 0, 11, 3,  8],
    [9,  14, 15, 5, 2, 8, 12, 3,  7,  0, 4,  10, 1, 13, 11, 6],
    [4,  3,  2, 12, 9, 5, 15, 10, 11, 14, 1,  7, 6,  0,  8, 13],
]

S7: List[List[int]] = [
    [4,  11, 2, 14, 15, 0, 8, 13, 3, 12, 9, 7,  5, 10, 6, 1],
    [13, 0, 11,  7, 4,  9, 1, 10, 14, 3, 5, 12, 2, 15, 8, 6],
    [1,  4, 11, 13, 12, 3, 7, 14, 10, 15, 6, 8, 0,  5, 9, 2],
    [6, 11, 13,  8, 1,  4, 10, 7, 9,  5, 0, 15, 14, 2, 3, 12],
]

S8: List[List[int]] = [
    [13, 2, 8,  4, 6, 15, 11, 1, 10, 9,  3, 14, 5,  0, 12, 7],
    [1, 15, 13, 8, 10, 3, 7,  4, 12, 5,  6, 11, 0, 14, 9,  2],
    [7, 11, 4,  1, 9, 12, 14, 2, 0,  6, 10, 13, 15, 3, 5,  8],
    [2,  1, 14, 7, 4, 10, 8, 13, 15, 12, 9,  0, 3,  5, 6, 11],
]

S_BOXES: List[List[List[int]]] = [S1, S2, S3, S4, S5, S6, S7, S8]


def _validate_rounds(rounds: int) -> None:
    if not isinstance(rounds, int) or isinstance(rounds, bool) or not (1 <= rounds <= 16):
        raise ValueError(f"Liczba rund musi być liczbą całkowitą z zakresu 1–16, otrzymano: {rounds}")


def _validate_8_bytes(data: bytes, name: str) -> None:
    if not isinstance(data, (bytes, bytearray)) or len(data) != 8:
        actual_len = len(data) if isinstance(data, (bytes, bytearray)) else type(data).__name__
        raise ValueError(f"{name} musi mieć dokładnie 8 bajtów (64 bity), otrzymano: {actual_len}")


def _bytes_to_64_bits(data: bytes) -> List[int]:
    return [(byte >> shift) & 1 for byte in data for shift in range(7, -1, -1)]


def _64_bits_to_bytes(bits: List[int]) -> bytes:
    if len(bits) != 64:
        raise ValueError(f"Oczekiwano 64 bitów, otrzymano {len(bits)}")
    out = bytearray(8)
    for i in range(8):
        val = 0
        for bit in bits[i * 8 : (i + 1) * 8]:
            val = (val << 1) | (bit & 1)
        out[i] = val
    return bytes(out)


def _xor_bits(a: List[int], b: List[int]) -> List[int]:
    return [x ^ y for x, y in zip(a, b)]


def permute(bits: List[int], table: List[int]) -> List[int]:
    """Przestawia bity według tablicy (indeksy w tablicach DES od 1 do N)."""
    return [bits[idx - 1] for idx in table]


def IP(bits: List[int]) -> List[int]:
    """Permutacja początkowa (Initial Permutation) bloku 64-bitowego."""
    if len(bits) != 64:
        raise ValueError("IP wymaga dokładnie 64 bitów.")
    return permute(bits, IP_TABLE)


def FP(bits: List[int]) -> List[int]:
    """Permutacja końcowa (Final Permutation) bloku 64-bitowego."""
    if len(bits) != 64:
        raise ValueError("FP wymaga dokładnie 64 bitów.")
    return permute(bits, FP_TABLE)


def E_extension(bits_32: List[int]) -> List[int]:
    """Rozszerza prawą połowę bloku (32 bity) do 48 bitów według tablicy E."""
    if len(bits_32) != 32:
        raise ValueError("E_extension wymaga dokładnie 32 bitów.")
    return permute(bits_32, E_TABLE)


def sbox_substitution(bits_48: List[int]) -> List[int]:
    """Dzieli 48 bitów na osiem 6-bitowych bloków i podstawia wartości z S1–S8 (zwraca 32 bity)."""
    if len(bits_48) != 48:
        raise ValueError("sbox_substitution wymaga dokładnie 48 bitów.")
    output_bits: List[int] = []
    for box_idx in range(8):
        chunk = bits_48[box_idx * 6 : (box_idx + 1) * 6]
        row = (chunk[0] << 1) | chunk[5]
        col = (chunk[1] << 3) | (chunk[2] << 2) | (chunk[3] << 1) | chunk[4]
        val = S_BOXES[box_idx][row][col]
        output_bits.extend([(val >> shift) & 1 for shift in range(3, -1, -1)])
    return output_bits


def P_permutation(bits_32: List[int]) -> List[int]:
    """Permutuje 32 bity po S-boxach według tablicy P."""
    if len(bits_32) != 32:
        raise ValueError("P_permutation wymaga dokładnie 32 bitów.")
    return permute(bits_32, P_TABLE)


def generate_subkeys(key_bits: List[int], rounds: int = 2) -> List[List[int]]:
    """Generuje listę `rounds` podkluczy 48-bitowych z 64-bitowego klucza."""
    if len(key_bits) != 64:
        raise ValueError("generate_subkeys wymaga 64-bitowego klucza.")
    _validate_rounds(rounds)

    key_56 = permute(key_bits, PC1)
    c = key_56[:28]
    d = key_56[28:]

    subkeys: List[List[int]] = []
    for r in range(rounds):
        shift = SHIFT_SCHEDULE[r]
        c = c[shift:] + c[:shift]
        d = d[shift:] + d[:shift]
        subkeys.append(permute(c + d, PC2))
    return subkeys


def _feistel_f(right_32: List[int], subkey_48: List[int]) -> List[int]:
    expanded = E_extension(right_32)
    xored = _xor_bits(expanded, subkey_48)
    substituted = sbox_substitution(xored)
    return P_permutation(substituted)


def feistel_round(
    left: List[int], right: List[int], subkey: List[int]
) -> Tuple[List[int], List[int]]:
    """Wykonuje jedną rundę sieci Feistela: L_{i} = R_{i-1}, R_{i} = L_{i-1} XOR f(R_{i-1}, K_i)."""
    if len(left) != 32 or len(right) != 32 or len(subkey) != 48:
        raise ValueError("Nieprawidłowa długość argumentów feistel_round (oczekiwano 32, 32, 48 bitów).")
    new_left = list(right)
    new_right = _xor_bits(left, _feistel_f(right, subkey))
    return new_left, new_right


def E_k(block: bytes, key: bytes, rounds: int = 2) -> bytes:
    """Szyfruje 1 blok 8-bajtowy (64-bitowy) algorytmem DES z zadaną liczbą rund (domyślnie 2)."""
    _validate_8_bytes(block, "Blok")
    _validate_8_bytes(key, "Klucz")
    _validate_rounds(rounds)

    bits = IP(_bytes_to_64_bits(bytes(block)))
    left, right = bits[:32], bits[32:]
    subkeys = generate_subkeys(_bytes_to_64_bits(bytes(key)), rounds)

    for subkey in subkeys:
        left, right = feistel_round(left, right, subkey)

    # Końcowa zamiana połówek (R_n || L_n) przed FP zapewniająca symetrię deszyfrowania
    return _64_bits_to_bytes(FP(right + left))


def D_k(block: bytes, key: bytes, rounds: int = 2) -> bytes:
    """Deszyfruje 1 blok 8-bajtowy (64-bitowy) algorytmem DES z odwróconą kolejnością podkluczy."""
    _validate_8_bytes(block, "Blok")
    _validate_8_bytes(key, "Klucz")
    _validate_rounds(rounds)

    bits = IP(_bytes_to_64_bits(bytes(block)))
    left, right = bits[:32], bits[32:]
    subkeys = list(reversed(generate_subkeys(_bytes_to_64_bits(bytes(key)), rounds)))

    for subkey in subkeys:
        left, right = feistel_round(left, right, subkey)

    return _64_bits_to_bytes(FP(right + left))