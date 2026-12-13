"""
Moduł szyfrowania obrazów BMP, generowania histogramów, pomiarów wydajności,
analizy propagacji błędu oraz interfejsu konsolowego (zakres Grupy 3).
"""

import os
import secrets
import time
from typing import Callable, Dict, List, Tuple

import matplotlib
matplotlib.use("Agg")  # Bezokienkowy backend umożliwiający zapis wykresów bez GUI
import matplotlib.pyplot as plt

from modes import (
    BLOCK_SIZE,
    decrypt_cbc,
    decrypt_cfb,
    decrypt_ecb,
    encrypt_cbc,
    encrypt_cfb,
    encrypt_ecb,
    read_file,
    write_file,
)


def generate_random_key() -> bytes:
    """Losuje kryptograficznie bezpieczny 8-bajtowy klucz."""
    return secrets.token_bytes(BLOCK_SIZE)


def generate_random_iv() -> bytes:
    """Losuje kryptograficznie bezpieczny 8-bajtowy wektor inicjalizacyjny IV."""
    return secrets.token_bytes(BLOCK_SIZE)


def split_bmp_header(raw_bytes: bytes) -> Tuple[bytes, bytes]:
    """
    Oddziela nagłówek pliku BMP od danych pikseli na podstawie offsetu zapisanego w bajtach 10..13.
    """
    if len(raw_bytes) < 54 or raw_bytes[:2] != b"BM":
        raise ValueError("Podany plik nie jest poprawnym obrazem BMP (brak sygnatury 'BM').")
    pixel_offset = int.from_bytes(raw_bytes[10:14], byteorder="little")
    if pixel_offset < 54 or pixel_offset >= len(raw_bytes):
        raise ValueError(f"Nieprawidłowy offset danych pikseli w nagłówku BMP: {pixel_offset}")
    return raw_bytes[:pixel_offset], raw_bytes[pixel_offset:]


def encrypt_image(
    in_path: str, out_path: str, mode: str, key: bytes, iv: bytes, rounds: int = 2
) -> None:
    """Szyfruje dane pikseli obrazu BMP wybranym trybem i zapisuje obraz z jawnym nagłówkiem."""
    raw = read_file(in_path)
    header, pixels = split_bmp_header(raw)
    mode_up = mode.strip().upper()

    if mode_up == "ECB":
        enc_pixels = encrypt_ecb(pixels, key, rounds)
    elif mode_up == "CBC":
        enc_pixels = encrypt_cbc(pixels, key, iv, rounds)
    elif mode_up == "CFB":
        enc_pixels = encrypt_cfb(pixels, key, iv, rounds)
    else:
        raise ValueError(f"Nieobsługiwany tryb szyfrowania: {mode}")

    write_file(out_path, header + enc_pixels)


def decrypt_image(
    in_path: str, out_path: str, mode: str, key: bytes, iv: bytes, rounds: int = 2
) -> None:
    """Deszyfruje dane pikseli obrazu BMP wybranym trybem i zapisuje obraz z jawnym nagłówkiem."""
    raw = read_file(in_path)
    header, enc_pixels = split_bmp_header(raw)
    mode_up = mode.strip().upper()

    if mode_up == "ECB":
        dec_pixels = decrypt_ecb(enc_pixels, key, rounds)
    elif mode_up == "CBC":
        dec_pixels = decrypt_cbc(enc_pixels, key, iv, rounds)
    elif mode_up == "CFB":
        dec_pixels = decrypt_cfb(enc_pixels, key, iv, rounds)
    else:
        raise ValueError(f"Nieobsługiwany tryb deszyfrowania: {mode}")

    write_file(out_path, header + dec_pixels)


def check_image_match(orig_path: str, dec_path: str) -> bool:
    """Sprawdza binarną zgodność odszyfrowanego obrazu z oryginałem."""
    return read_file(orig_path) == read_file(dec_path)


def plot_histogram(pixel_bytes: bytes, title: str, out_path: str) -> None:
    """Generuje i zapisuje histogram wartości bajtów pikseli (0–255)."""
    parent = os.path.dirname(out_path)
    if parent:
        os.makedirs(parent, exist_ok=True)

    counts = [0] * 256
    for b in pixel_bytes:
        counts[b] += 1

    plt.figure(figsize=(9, 4))
    plt.bar(range(256), counts, width=1.0, color="#2b5c8f")
    plt.title(title)
    plt.xlabel("Wartość bajtu (0–255)")
    plt.ylabel("Liczba wystąpień")
    plt.xlim(0, 255)
    plt.grid(axis="y", alpha=0.3)
    plt.tight_layout()
    plt.savefig(out_path, dpi=150)
    plt.close()


def measure_time(func: Callable, *args, **kwargs) -> Tuple[float, object]:
    """Mierzy czas wykonania funkcji w sekundach za pomocą time.perf_counter()."""
    start = time.perf_counter()
    result = func(*args, **kwargs)
    elapsed = time.perf_counter() - start
    return elapsed, result


def flip_one_bit(data: bytes, byte_idx: int, bit_idx: int) -> bytes:
    """Odwraca pojedynczy bit (bit_idx: 0..7 od najmłodszego lub Big-Endian) w bajcie byte_idx."""
    if not (0 <= byte_idx < len(data)):
        raise IndexError(f"Indeks bajtu poza zakresem: {byte_idx} (długość: {len(data)})")
    if not (0 <= bit_idx <= 7):
        raise ValueError("Indeks bitu musi być z zakresu 0–7.")
    buf = bytearray(data)
    buf[byte_idx] ^= 1 << (7 - bit_idx)
    return bytes(buf)


def analyze_error_propagation(
    sample_bytes: bytes, key: bytes, iv: bytes, rounds: int = 2
) -> Dict[str, int]:
    """
    Bada propagację błędu 1 bitu w 2. bloku szyfrogramu dla trybów ECB, CBC i CFB.
    Zwraca liczbę uszkodzonych 8-bajtowych bloków po deszyfrowaniu.
    """
    # Zapewniamy co najmniej 4 bloki danych
    data = sample_bytes if len(sample_bytes) >= 32 else (sample_bytes * 8)[:32]
    target_byte = BLOCK_SIZE + 2  # Bajt w drugim 8-bajtowym bloku

    results: Dict[str, int] = {}
    for mode in ("ECB", "CBC", "CFB"):
        if mode == "ECB":
            ct = encrypt_ecb(data, key, rounds)
            pt_orig = decrypt_ecb(ct, key, rounds, unpad_output=False)
            pt_corrupted = decrypt_ecb(flip_one_bit(ct, target_byte, 0), key, rounds, unpad_output=False)
        elif mode == "CBC":
            ct = encrypt_cbc(data, key, iv, rounds)
            pt_orig = decrypt_cbc(ct, key, iv, rounds, unpad_output=False)
            pt_corrupted = decrypt_cbc(flip_one_bit(ct, target_byte, 0), key, iv, rounds, unpad_output=False)
        else:
            ct = encrypt_cfb(data, key, iv, rounds)
            pt_orig = decrypt_cfb(ct, key, iv, rounds, unpad_output=False)
            pt_corrupted = decrypt_cfb(flip_one_bit(ct, target_byte, 0), key, iv, rounds, unpad_output=False)

        corrupted_blocks = sum(
            1
            for i in range(0, len(pt_orig), BLOCK_SIZE)
            if pt_orig[i : i + BLOCK_SIZE] != pt_corrupted[i : i + BLOCK_SIZE]
        )
        results[mode] = corrupted_blocks

    return results


def compare_modes_on_image(
    in_path: str, out_dir: str, key: bytes, iv: bytes, rounds: int = 2
) -> List[Dict[str, object]]:
    """
    Szyfruje i deszyfruje obraz BMP w trybach ECB, CBC i CFB, generuje histogramy
    oraz zwraca zestawienie czasów i weryfikacji zgodności.
    """
    os.makedirs(out_dir, exist_ok=True)
    base_name = os.path.splitext(os.path.basename(in_path))[0]

    raw = read_file(in_path)
    _, orig_pixels = split_bmp_header(raw)
    plot_histogram(
        orig_pixels,
        f"Histogram oryginału ({base_name})",
        os.path.join(out_dir, f"{base_name}_hist_orig.png"),
    )

    summary: List[Dict[str, object]] = []
    for mode in ("ECB", "CBC", "CFB"):
        enc_path = os.path.join(out_dir, f"{base_name}_{mode.lower()}_r{rounds}_enc.bmp")
        dec_path = os.path.join(out_dir, f"{base_name}_{mode.lower()}_r{rounds}_dec.bmp")

        t_enc, _ = measure_time(encrypt_image, in_path, enc_path, mode, key, iv, rounds)
        t_dec, _ = measure_time(decrypt_image, enc_path, dec_path, mode, key, iv, rounds)
        matched = check_image_match(in_path, dec_path)

        _, enc_pixels = split_bmp_header(read_file(enc_path))
        plot_histogram(
            enc_pixels,
            f"Histogram {mode} ({base_name}, rundy={rounds})",
            os.path.join(out_dir, f"{base_name}_hist_{mode.lower()}_r{rounds}.png"),
        )

        summary.append(
            {
                "mode": mode,
                "rounds": rounds,
                "enc_time_s": t_enc,
                "dec_time_s": t_dec,
                "match": matched,
            }
        )

    return summary


def compare_rounds_on_image(
    in_path: str, out_dir: str, key: bytes, iv: bytes, rounds_list: Tuple[int, ...] = (2, 4, 8, 16)
) -> None:
    """Analizuje wpływ liczby rund (2, 4, 8, 16) na wygląd zaszyfrowanego obrazu i histogramy."""
    os.makedirs(out_dir, exist_ok=True)
    base_name = os.path.splitext(os.path.basename(in_path))[0]

    for mode in ("ECB", "CBC", "CFB"):
        for r in rounds_list:
            enc_path = os.path.join(out_dir, f"{base_name}_{mode.lower()}_rounds_{r}.bmp")
            encrypt_image(in_path, enc_path, mode, key, iv, rounds=r)
            _, enc_pixels = split_bmp_header(read_file(enc_path))
            plot_histogram(
                enc_pixels,
                f"Histogram {mode} — {r} rund ({base_name})",
                os.path.join(out_dir, f"{base_name}_hist_{mode.lower()}_rounds_{r}.png"),
            )


def _parse_8_byte_input(prompt_text: str, allow_random: bool = True) -> bytes:
    raw_in = input(prompt_text).strip()
    if allow_random and raw_in == "":
        val = generate_random_key()
        print(f"Wylosowano (hex): {val.hex()}")
        return val
    if len(raw_in) == 16:
        try:
            return bytes.fromhex(raw_in)
        except ValueError:
            pass
    encoded = raw_in.encode("utf-8")
    if len(encoded) != BLOCK_SIZE:
        raise ValueError("Klucz/IV musi mieć dokładnie 8 znaków UTF-8 (8 B) lub 16 znaków hex.")
    return encoded


def main_menu() -> None:
    """Interfejs konsolowy umożliwiający szyfrowanie/deszyfrowanie plików i obrazów BMP."""
    while True:
        print("\n=== DES BLOCK CIPHER (ECB / CBC / CFB) ===")
        print("1. Zaszyfruj obraz BMP")
        print("2. Odszyfruj obraz BMP")
        print("3. Porównaj tryby ECB / CBC / CFB na obrazie (histogramy + czasy)")
        print("4. Wyjście")
        choice = input("Wybierz opcję (1-4): ").strip()

        if choice == "4":
            break
        if choice not in ("1", "2", "3"):
            print("Nieprawidłowy wybór.")
            continue

        try:
            in_path = input("Ścieżka pliku wejściowego: ").strip()
            key = _parse_8_byte_input("Klucz (8 znaków lub 16 hex; ENTER = losowy): ", allow_random=(choice != "2"))
            iv = _parse_8_byte_input("Wektor IV (8 znaków lub 16 hex; ENTER = losowy): ", allow_random=(choice != "2"))
            rounds_str = input("Liczba rund (1-16, ENTER = 2): ").strip()
            rounds = int(rounds_str) if rounds_str else 2

            if choice == "1":
                mode = input("Tryb (ECB / CBC / CFB): ").strip().upper()
                out_path = input("Ścieżka pliku wyjściowego BMP: ").strip()
                encrypt_image(in_path, out_path, mode, key, iv, rounds)
                print(f"Zapisano zaszyfrowany obraz: {out_path}")
            elif choice == "2":
                mode = input("Tryb (ECB / CBC / CFB): ").strip().upper()
                out_path = input("Ścieżka odszyfrowanego obrazu BMP: ").strip()
                decrypt_image(in_path, out_path, mode, key, iv, rounds)
                print(f"Zapisano odszyfrowany obraz: {out_path}")
            elif choice == "3":
                out_dir = input("Katalog wyjściowy (ENTER = results): ").strip() or "results"
                rows = compare_modes_on_image(in_path, out_dir, key, iv, rounds)
                print("\nTryb | Rundy | Szyfrowanie [s] | Deszyfrowanie [s] | Zgodność")
                for row in rows:
                    print(
                        f"{row['mode']:4s} | {row['rounds']:5d} | "
                        f"{row['enc_time_s']:15.6f} | {row['dec_time_s']:17.6f} | {row['match']}"
                    )
        except Exception as exc:
            print(f"[BŁĄD] {exc}")


if __name__ == "__main__":
    main_menu()