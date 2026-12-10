import io
from pathlib import Path
from ecb import *
from Lab6_gr_2 import encrypt_cbc, encrypt_cfb, decrypt_cbc, decrypt_cfb
from PIL import Image


# FUNKCJE POMOCNICZE (Integracja z Grupą 2 / Padding PKCS#7)

def pkcs7_pad(data: bytes, block_size: int = 8) -> bytes:
    """Dopełnia dane do wielokrotności 8 bajtów zgodnie z PKCS#7."""

    pad_len = block_size - (len(data) % block_size)

    return data + bytes([pad_len] * pad_len)


def pkcs7_unpad(data: bytes, block_size: int = 8) -> bytes:
    """Usuwa dopełnienie PKCS#7 po deszyfrowaniu."""

    if not data or len(data) % block_size != 0:
        raise ValueError("Nieprawidłowa długość danych po deszyfrowaniu.")
    
    pad_len = data[-1]

    if pad_len < 1 or pad_len > block_size:
        raise ValueError("Nieprawidłowy padding PKCS#7.")
    
    if data[-pad_len:] != bytes([pad_len] * pad_len):
        raise ValueError("Uszkodzony padding PKCS#7.")
    
    return data[:-pad_len]


#def _validate_key_and_iv(key: bytes, iv: bytes) -> None:
#    """Upewnia się, że klucz i IV mają dokładnie 8 bajtów (64 bity)."""

#    if len(key) != 8:
#        raise ValueError(f"Klucz musi mieć dokładnie 8 bajtów (otrzymano: {len(key)}).")
    
#    if iv is not None and len(iv) != 8:
#        raise ValueError(f"Wektor IV musi mieć dokładnie 8 bajtów (otrzymano: {len(iv)}).")




def split_bmp_header(raw_bytes: bytes) -> tuple[bytes, bytes]:
    """Oddziela nagłówek obrazu BMP od danych pikseli."""

    if len(raw_bytes) < 54 or raw_bytes[:2] != b"BM":
        raise ValueError("Przekazane bajty nie stanowią poprawnego pliku BMP.")
    
    # Odczytanie dokładnego offsetu danych pikseli z nagłówka BMP (bajty 10-14)
    pixel_offset = int.from_bytes(raw_bytes[10:14], byteorder="little")
    
    header = raw_bytes[:pixel_offset]
    pixel_data = raw_bytes[pixel_offset:]
    return header, pixel_data


def encrypt_image(in_path: str, out_path: str, mode: str, key: bytes, iv: bytes, rounds: int = 2) -> None:
    """Wczytuje obraz (BMP lub PNG), pozostawia nagłówek jawny, szyfruje dane pikseli wybranym trybem i zapisuje wynik jako obraz."""

#    _validate_key_and_iv(key, iv)
    mode = mode.upper()

    # Wczytanie obrazu i konwersja do surowych bajtów BMP (obsługuje BMP oraz PNG)
    if in_path.lower().endswith(".bmp"):
        with open(in_path, "rb") as f:
            raw_bmp_bytes = f.read()
    else:
        # Jeśli wejściem jest PNG (lub inny format), konwertujemy go w pamięci do BMP
        with Image.open(in_path) as img:
            img_rgb = img.convert("RGB")
            buf = io.BytesIO()
            img_rgb.save(buf, format="BMP")
            raw_bmp_bytes = buf.getvalue()

    # Oddzielenie jawnego nagłówka od danych pikseli
    header, pixel_data = split_bmp_header(raw_bmp_bytes)

    # Przygotowanie danych (padding) i szyfrowanie wybranym trybem
    padded_pixels = pkcs7_pad(pixel_data, block_size=8)

    if mode == "ECB":
        encrypted_pixels = encrypt_ecb(padded_pixels, key, rounds=rounds)
    elif mode == "CBC":
        encrypted_pixels = encrypt_cbc(padded_pixels, key, iv, rounds=rounds)
    elif mode == "CFB":
        encrypted_pixels = encrypt_cfb(padded_pixels, key, iv, rounds=rounds)
    else:
        raise ValueError(f"Nieobsługiwany tryb szyfrowania: {mode}")

    # Zapis obrazu z jawnym nagłówkiem binarnie ("wb")
    output_path = Path(out_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "wb") as f:
        f.write(header + encrypted_pixels)


def decrypt_image(in_path: str, out_path: str, mode: str, key: bytes, iv: bytes, rounds: int = 2) -> None:
    """Wczytuje zaszyfrowany obraz, deszyfruje dane pikseli, usuwa padding i zapisuje obraz z jawnym nagłówkiem."""

 #   _validate_key_and_iv(key, iv)
    mode = mode.upper()

    # Wczytanie zaszyfrowanego pliku binarnie ("rb")
    with open(in_path, "rb") as f:
        encrypted_bmp_bytes = f.read()

    # Oddzielenie jawnego nagłówka od zaszyfrowanych danych pikseli
    header, encrypted_pixels = split_bmp_header(encrypted_bmp_bytes)

    # Deszyfrowanie
    if mode == "ECB":
        decrypted_padded = decrypt_ecb(encrypted_pixels, key, rounds=rounds)
    elif mode == "CBC":
        decrypted_padded = decrypt_cbc(encrypted_pixels, key, iv, rounds=rounds)
    elif mode == "CFB":
        decrypted_padded = decrypt_cfb(encrypted_pixels, key, iv, rounds=rounds)
    else:
        raise ValueError(f"Nieobsługiwany tryb deszyfrowania: {mode}")

    # Zdjęcie paddingu PKCS#7 (przywrócenie oryginalnej długości bajtów pikseli)
    decrypted_pixels = pkcs7_unpad(decrypted_padded, block_size=8)

    # Zapis odszyfrowanego obrazu binarnie ("wb")
    output_path = Path(out_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "wb") as f:
        f.write(header + decrypted_pixels)


def check_image_match(orig_path: str, dec_path: str) -> bool:
    """Sprawdza zgodność odszyfrowanego obrazu z oryginałem."""

    # Jeśli oba pliki to BMP, możemy bezpośrednio porównać ich bajty
    if orig_path.lower().endswith(".bmp") and dec_path.lower().endswith(".bmp"):
        with open(orig_path, "rb") as f1, open(dec_path, "rb") as f2:
            if f1.read() == f2.read():

                return True

    # Porównanie zawartości obrazu piksel po pikselu (działa też gdy oryginał był PNG, a wynik BMP)
    with Image.open(orig_path) as img_orig, Image.open(dec_path) as img_dec:
        orig_rgb = img_orig.convert("RGB")
        dec_rgb = img_dec.convert("RGB")

        return orig_rgb.size == dec_rgb.size and orig_rgb.tobytes() == dec_rgb.tobytes()


