"""
Kompleksowy skrypt testowy dla Grupy 5 (wersja samowystarczalna dla paczki ZIP):
1. Testy rdzenia DES (losowe bloki/klucze, 1-16 rund, wektor NIST 16-rundowy + pycryptodome).
2. Testy paddingu PKCS#7 i trybów ECB/CBC/CFB na plikach 0 B, 1 B, 7 B, 8 B, 9 B i dużych.
3. Testy na próbkach text_samples/sample_1..4.txt oraz bmp_samples/bmp_sample_0..1.bmp.
4. Analiza propagacji błędu 1 bitu oraz wpływu liczby rund (2, 4, 8, 16).
5. Zapis podsumowania wyników do pliku wyniki_testow_gemini.txt.
"""

import os
import secrets
import tempfile
from typing import List

from des_core import D_k, E_k
from modes import (
    decrypt_cbc,
    decrypt_cfb,
    decrypt_ecb,
    decrypt_file,
    encrypt_cbc,
    encrypt_cfb,
    encrypt_ecb,
    encrypt_file,
    read_file,
)
from image_analysis import (
    analyze_error_propagation,
    compare_modes_on_image,
    compare_rounds_on_image,
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_LINES: List[str] = []


def log(msg: str = "") -> None:
    print(msg)
    LOG_LINES.append(msg)


def _find_samples_dir(folder_name: str) -> str:
    """Szuka katalogu z próbkami najpierw w bieżącym folderze, a następnie poziom wyżej."""
    local_candidate = os.path.join(BASE_DIR, folder_name)
    if os.path.isdir(local_candidate):
        return local_candidate
    parent_candidate = os.path.abspath(os.path.join(BASE_DIR, "..", folder_name))
    if os.path.isdir(parent_candidate):
        return parent_candidate
    return ""


def test_des_core() -> None:
    log("[1/4] Testowanie rdzenia DES (D_k(E_k(x)) == x oraz wektor NIST 16 rund)...")
    for rounds in (1, 2, 4, 8, 16):
        for _ in range(50):
            block = secrets.token_bytes(8)
            key = secrets.token_bytes(8)
            cipher = E_k(block, key, rounds=rounds)
            plain = D_k(cipher, key, rounds=rounds)
            assert plain == block, f"Błąd odwracalności dla rounds={rounds}"

    # Oficjalny wektor testowy NIST (FIPS 46-3) dla 16 rund
    nist_key = bytes.fromhex("133457799BBCDFF1")
    nist_pt = bytes.fromhex("0123456789ABCDEF")
    nist_ct = bytes.fromhex("85E813540F0AB405")
    assert E_k(nist_pt, nist_key, rounds=16) == nist_ct, "Niezgodność 16-rundowego DES z wektorem NIST!"
    assert D_k(nist_ct, nist_key, rounds=16) == nist_pt, "Niezgodność deszyfrowania NIST!"

    try:
        from Crypto.Cipher import DES as PyCryptoDES

        ref = PyCryptoDES.new(nist_key, PyCryptoDES.MODE_ECB)
        assert E_k(nist_pt, nist_key, rounds=16) == ref.encrypt(nist_pt)
        log("      -> Zweryfikowano bit-po-bicie z biblioteką pycryptodome.")
    except ImportError:
        log("      -> Zweryfikowano na wektorze NIST (brak pycryptodome - pominięto porównanie biblioteczne).")


def test_modes_and_edge_cases() -> None:
    log("[2/4] Testowanie trybów ECB, CBC, CFB, skrajnych długości (0 B, 1 B, 7 B, 8 B, 9 B) i obsługi błędów...")
    key = b"Klucz123"
    iv = b"WektorIV"

    for size in (0, 1, 7, 8, 9, 64, 1025):
        msg = secrets.token_bytes(size)
        for rounds in (2, 16):
            assert decrypt_ecb(encrypt_ecb(msg, key, rounds), key, rounds) == msg
            assert decrypt_cbc(encrypt_cbc(msg, key, iv, rounds), key, iv, rounds) == msg
            assert decrypt_cfb(encrypt_cfb(msg, key, iv, rounds), key, iv, rounds) == msg

    # Test wykrywania błędnego klucza / uszkodzonego paddingu
    ct = encrypt_cbc(b"Tajna wiadomosc testowa", key, iv, rounds=2)
    try:
        decrypt_cbc(ct, b"ZlyKlucz", iv, rounds=2)
        raise AssertionError("Oczekiwano wyjątku przy błędnym kluczu!")
    except ValueError:
        pass

    text_dir = _find_samples_dir("text_samples")
    if not text_dir:
        log("      [UWAGA] Nie znaleziono katalogu text_samples/ - pominięto testy na plikach tekstowych.")
        return

    with tempfile.TemporaryDirectory() as tmpdir:
        for fname in sorted(os.listdir(text_dir)):
            src = os.path.join(text_dir, fname)
            if not os.path.isfile(src):
                continue
            for mode in ("ECB", "CBC", "CFB"):
                enc_p = os.path.join(tmpdir, f"{fname}.{mode}.enc")
                dec_p = os.path.join(tmpdir, f"{fname}.{mode}.dec")
                encrypt_file(src, enc_p, key, iv, mode, rounds=2)
                decrypt_file(enc_p, dec_p, key, iv, mode, rounds=2)
                assert read_file(src) == read_file(dec_p), f"Niezgodność pliku {fname} w trybie {mode}"
    log("      -> Wszystkie pliki z text_samples/ zaszyfrowane i odszyfrowane bezbłędnie (ECB, CBC, CFB).")


def test_images_and_analysis() -> None:
    log("[3/4] Testowanie obrazów BMP, histogramów, pomiarów czasu i wpływu liczby rund...")
    bmp_dir = _find_samples_dir("bmp_samples")
    if not bmp_dir:
        log("      [UWAGA] Nie znaleziono katalogu bmp_samples/ - pominięto testy obrazów BMP.")
        return

    out_dir = os.path.join(BASE_DIR, "wyniki_analizy")
    key = b"KluczBMP"
    iv = b"InitVec8"

    for fname in sorted(os.listdir(bmp_dir)):
        if not fname.lower().endswith(".bmp"):
            continue
        src = os.path.join(bmp_dir, fname)
        rows = compare_modes_on_image(src, out_dir, key, iv, rounds=2)
        log(f"\n      Wyniki dla {fname} (2 rundy):")
        log("      Tryb | Szyfrowanie [s] | Deszyfrowanie [s] | Zgodność 1:1")
        for r in rows:
            assert r["match"] is True
            log(f"      {r['mode']:4s} | {r['enc_time_s']:15.6f} | {r['dec_time_s']:17.6f} | {r['match']}")

        if fname == "bmp_sample_0.bmp":
            compare_rounds_on_image(src, os.path.join(out_dir, "rundy"), key, iv, (2, 4, 8, 16))
            log("      -> Wygenerowano obrazy i histogramy dla 2, 4, 8 oraz 16 rund (bmp_sample_0.bmp).")


def test_error_propagation() -> None:
    log("\n[4/4] Analiza propagacji błędu 1 bitu w szyfrogramie (ECB vs CBC vs CFB)...")
    key = b"KluczErr"
    iv = b"Wektor01"
    sample = b"Blok_01_Blok_02_Blok_03_Blok_04_"
    res = analyze_error_propagation(sample, key, iv, rounds=2)
    for mode, damaged_cnt in res.items():
        log(f"      Tryb {mode}: uszkodzone bloki 8-bajtowe = {damaged_cnt}")


if __name__ == "__main__":
    test_des_core()
    test_modes_and_edge_cases()
    test_images_and_analysis()
    test_error_propagation()
    log("\nWSZYSTKIE TESTY ZAKOŃCZONE SUKCESEM.")

    report_path = os.path.join(BASE_DIR, "wyniki_testow_gemini.txt")
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("\n".join(LOG_LINES) + "\n")