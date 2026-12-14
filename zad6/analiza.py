import time
import os
import matplotlib.pyplot as plt
import numpy as np

from zadanie_6 import split_bmp_header, encrypt_image, decrypt_image
from key_and_iv import generate_random_key, generate_random_iv
from Lab6_gr_2 import read_file

def plot_histogram(pixel_bytes: bytes, title: str, out_path: str) -> None:
    """
    Generuje i zapisuje histogram wartości bajtów pikseli (0-255).
    """
    pixel_values = np.frombuffer(pixel_bytes, dtype=np.uint8)

    plt.figure(figsize=(10, 5))
    plt.hist(pixel_values, bins=256, range=(0, 256), color="steelblue", alpha=0.85, edgecolor="none")
    plt.title(title, fontsize=13)
    plt.xlabel("Wartość bajtu piksela (0 - 255)", fontsize=11)
    plt.ylabel("Liczba wystąpień (częstotliwość)", fontsize=11)
    plt.xlim([0, 255])
    plt.grid(axis="y", linestyle="--", alpha=0.6)
    plt.tight_layout()

    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    plt.savefig(out_path, dpi=150)
    plt.close()

def measure_time(func, *args, **kwargs) -> float:
    """Mierzy czas wykonania funkcji w sekundach."""
    start = time.perf_counter()
    func(*args, **kwargs)
    return time.perf_counter() - start

def compare_modes_on_image(
    image_path: str,
    output_dir: str = "wyniki_analizy",
    key: bytes | None = None,
    iv: bytes | None = None,
    rounds: int = 2,
) -> list[dict]:
    """
    Przeprowadza szyfrowanie i deszyfrowanie obrazu w trybach ECB, CBC oraz CFB,
    generuje obrazy wynikowe, histogramy przed i po szyfrowaniu oraz mierzy czasy.
    """
    image_name = os.path.splitext(os.path.basename(image_path))[0]
    folder_name = f"{image_name}_rundy_{rounds}"
    run_output_dir = os.path.join(output_dir, folder_name)
    os.makedirs(run_output_dir, exist_ok=True)

    if key is None:
        key = generate_random_key()
    if iv is None:
        iv = generate_random_iv()

    raw_bytes = read_file(image_path)
    original_pixels = split_bmp_header(raw_bytes)[1]

    plot_histogram(
        original_pixels,
        title="Histogram pikseli - Obraz oryginalny",
        out_path=os.path.join(run_output_dir, "hist_original.png"),
    )

    results_table = []

    for mode in ("ECB", "CBC", "CFB"):
        enc_path = os.path.join(run_output_dir, f"encrypted_{mode}.bmp")
        dec_path = os.path.join(run_output_dir, f"decrypted_{mode}.bmp")

        enc_time = measure_time(encrypt_image, image_path, enc_path, mode, key, iv, rounds)
        dec_time = measure_time(decrypt_image, enc_path, dec_path, mode, key, iv, rounds)

        enc_bytes = read_file(enc_path)
        enc_pixels = split_bmp_header(enc_bytes)[1]
        plot_histogram(
            enc_pixels,
            title=f"Histogram pikseli po szyfrowaniu - Tryb {mode} (rundy: {rounds})",
            out_path=os.path.join(run_output_dir, f"hist_{mode}.png"),
        )
        dec_bytes = read_file(dec_path)
        dec_pixels = split_bmp_header(dec_bytes)[1]

        is_identical = original_pixels == dec_pixels

        results_table.append(
            {
                "Tryb": mode,
                "Rundy": rounds,
                "Rozmiar danych [B]": len(original_pixels),
                "Czas szyfrowania [s]": enc_time,
                "Czas deszyfrowania [s]": dec_time,
                "Zgodność po deszyfrowaniu": "TAK" if is_identical else "NIE",
            }
        )

    print_summary_table(results_table)
    return results_table


def print_summary_table(results: list[dict]) -> None:
    """
    Formatuje i drukuje wyniki pomiarów w czytelnej tabeli.
    """
    header = (
        f"{'Tryb':<6} | {'Rundy':<5} | {'Rozmiar [B]':<12} | "
        f"{'Szyfrowanie [s]':<16} | {'Deszyfrowanie [s]':<18} | {'Zgodność':<8}"
    )
    print("\n" + "=" * len(header))
    print(header)
    print("-" * len(header))
    for row in results:
        print(
            f"{row['Tryb']:<6} | {row['Rundy']:<5} | {row['Rozmiar danych [B]']:<12} | "
            f"{row['Czas szyfrowania [s]']:<16.6f} | {row['Czas deszyfrowania [s]']:<18.6f} | "
            f"{row['Zgodność po deszyfrowaniu']:<8}"
        )
    print("=" * len(header) + "\n")


if __name__ == "__main__":
    for i in [2, 4, 8, 16]:
        compare_modes_on_image("bmp_sample_1.bmp", rounds=i)