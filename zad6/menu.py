import ecb
import key_and_iv
from zadanie_6 import encrypt_image
from Lab6_gr_2 import encrypt_cbc, encrypt_cfb, decrypt_cbc, decrypt_cfb
import json
import base64
from pathlib import Path

def save_result(data: bytes, result: bytes, key: bytes, iv: bytes | None, mode: str, rounds: int, filename: str, output_folder: str):
    filename = Path(filename)

    try:
        plaintext = data.decode("utf-8")
    except UnicodeDecodeError:
        plaintext = base64.b64encode(data).decode("ascii")

    output = {
        "original_filename": filename.name,
        "mode": mode,
        "key": key.hex(),
        "iv": iv.hex() if iv is not None else None,
        "rounds": rounds,
        "plaintext": plaintext,
        "ciphertext": base64.b64encode(result).decode("ascii")
    }

    output_path = Path(output_folder)
    output_path.mkdir(parents=True, exist_ok=True)

    output_file = output_path / f"{filename.stem}_encrypted.json"

    with open(output_file, "w", encoding="utf-8") as file:
        json.dump(output, file, indent=4, ensure_ascii=False)

    print(f"Zapisano wynik do: {output_file}")

def main_menu():
    print("""Wybierz tryb:

1. ECB
2. CBC
3. CFB
""")

    while True:
        mode = input("Wybierz opcję: ")

        if mode in ("1", "2", "3"):
            break
        else:
            print("Nieprawidłowa opcja. Spróbuj ponownie.")

    print("""Wybierz co chcesz zaszyfrować:

1. Wpisany tekst
2. Tekst z pliku
3. Obraz
""")

    while True:
        option = input("Wybierz opcję: ")

        if option == "1":
            data = input("Podaj tekst do zaszyfrowania: ").encode("utf-8")
            name = input("Podaj nazwę utworzonego pliku: ")
            while True:
                name = input("Podaj nazwę utworzonego pliku: ").strip()
                if name:
                    break
                print("Nazwa pliku nie może być pusta.")

            output_folder = "text_encrypted"
            break

        elif option == "2":
            text = input("Podaj nazwę pliku: ")
            filename = f"{text}.txt"
            output_folder = "text_encrypted"

            try:
                with open(f"text_samples/{filename}", "rb") as file:
                    data = file.read()
                break
            except FileNotFoundError:
                print("Nie znaleziono pliku. Spróbuj ponownie.")

        elif option == "3":
            image = input("Podaj nazwę pliku: ")
            filename = f"{image}.bmp"
            output_folder = "bmp_encrypted"

            try:
                with open(f"bmp_samples/{filename}", "rb") as file:
                    data = file.read()
                break
            except FileNotFoundError:
                print("Nie znaleziono pliku. Spróbuj ponownie.")

        else:
            print("Nieprawidłowa opcja. Spróbuj ponownie.")


    print("""Wybierz sposób wyboru klucza:

1. Losowy
2. Wpisany ręcznie
""")

    while True:
        key_input_method = input("Wybierz opcję: ")

        if key_input_method == "1":
            key = key_and_iv.generate_random_key()
            break

        elif key_input_method == "2":
            try:
                key = bytes.fromhex(input("Podaj klucz: "))
                if len(key) == 8:
                    break
                else:
                    print("Klucz musi mieć dokładnie 8 bajtów.")
            except ValueError:
                print("Nieprawidłowy format klucza.")

        else:
            print("Nieprawidłowa opcja. Spróbuj ponownie.")

    iv = None
    if mode in ("2", "3"):
        print("""Wybierz sposób wyboru IV:

1. Losowy
2. Wpisany ręcznie
""")

        while True:
            iv_input_method = input("Wybierz opcję: ")

            if iv_input_method == "1":
                iv = key_and_iv.generate_random_iv()
                break

            elif iv_input_method == "2":
                try:
                    iv = bytes.fromhex(input("Podaj IV: "))
                    if len(iv) == 8:
                        break
                    else:
                        print("IV musi mieć dokładnie 8 bajtów.")
                except ValueError:
                    print("Nieprawidłowy format IV.")

            else:
                print("Nieprawidłowa opcja. Spróbuj ponownie.")

    while True:
        try:
            rounds = int(input("Wybierz liczbę rund (1-16): "))
            if 1 <= rounds <= 16:
                break
            else:
                print("Liczba rund musi być z zakresu 1-16.")
        except ValueError:
            print("Podaj poprawną liczbę.")

    if option in ("1", "2"):
        mode_names = {"1": "ECB", "2": "CBC", "3": "CFB"}
        output_folder = str(Path(output_folder) / mode_names[mode])

    if mode == "1":
        if option in ("1", "2"):
            print(f'Klucz: {key}')
            result = ecb.encrypt_ecb(data, key, rounds)
            print("Szyfrogram:", result)
            save_result(data, result, key, iv, "ECB", rounds, f"{Path(filename).stem}_ECB_{rounds}", output_folder)

        elif option == "3":
            print(f'Klucz: {key}')
            result = encrypt_image(
                f"bmp_samples/{filename}",
                f"bmp_encrypted/ECB/{Path(filename).stem}_ECB_{rounds}.bmp",
                "ECB", key, None, rounds
            )

    elif mode == "2":
        if option in ("1", "2"):
            print(f"Klucz: {key}")
            print(f"IV: {iv}")
            result = encrypt_cbc(data, key, iv, rounds)
            print("Szyfrogram:", result)
            save_result(data, result, key, iv, "CBC", rounds, f"{Path(filename).stem}_CBC_{rounds}", output_folder)

        elif option == "3":
            print(f"Klucz: {key}")
            print(f"IV: {iv}")
            result = encrypt_image(
                f"bmp_samples/{filename}",
                f"bmp_encrypted/CBC/{Path(filename).stem}_CBC_{rounds}.bmp",
                "CBC", key, iv, rounds
            )

    elif mode == "3":
        if option in ("1", "2"):
            print(f"Klucz: {key}")
            print(f"IV: {iv}")
            result = encrypt_cfb(data, key, iv, rounds)
            print("Szyfrogram:", result)
            save_result(data, result, key, iv, "CFB", rounds, f"{Path(filename).stem}_CFB_{rounds}", output_folder)
            
        elif option == "3":
            print(f"Klucz: {key}")
            print(f"IV: {iv}")
            result = encrypt_image(
                f"bmp_samples/{filename}",
                f"bmp_encrypted/CFB/{Path(filename).stem}_CFB_{rounds}.bmp",
                "CFB", key, iv, rounds
            )

main_menu()