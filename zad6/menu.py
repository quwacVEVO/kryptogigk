import ecb
import key_and_iv
from zadanie_6 import encrypt_image, decrypt_image, check_image_match
from Lab6_gr_2 import encrypt_cbc, encrypt_cfb, decrypt_cbc, decrypt_cfb
import json
import base64
from pathlib import Path


def save_result(data: bytes, result: bytes, key: bytes, iv: bytes | None,
                mode: str, rounds: int, filename: str, output_folder: str):

    original_filename = Path(filename)

    try:
        plaintext = data.decode("utf-8")
    except UnicodeDecodeError:
        plaintext = base64.b64encode(data).decode("ascii")

    output = {
        "original_filename": original_filename.name,
        "mode": mode,
        "key": key.hex(),
        "iv": iv.hex() if iv is not None else None,
        "rounds": rounds,
        "plaintext": plaintext,
        "ciphertext": base64.b64encode(result).decode("ascii")
    }

    output_path = Path(output_folder)
    output_path.mkdir(parents=True, exist_ok=True)

    output_file = output_path / f"{original_filename.stem}_{mode}_{rounds}_encrypted.json"

    with open(output_file, "w", encoding="utf-8") as file:
        json.dump(output, file, indent=4, ensure_ascii=False)

    print(f"Zapisano wynik do: {output_file}")


def save_image_result(key: bytes, iv: bytes | None, mode: str,
                      rounds: int, filename: str):

    output = {
        "original_filename": filename,
        "mode": mode,
        "key": key.hex(),
        "iv": iv.hex() if iv is not None else None,
        "rounds": rounds
    }

    output_folder = Path("bmp_encrypted") / mode
    output_folder.mkdir(parents=True, exist_ok=True)

    output_file = output_folder / f"{Path(filename).stem}_{mode}_{rounds}_encrypted.json"

    with open(output_file, "w", encoding="utf-8") as file:
        json.dump(output, file, indent=4, ensure_ascii=False)

    print(f"Zapisano dane szyfrowania do: {output_file}")


def load_result(filename: str, mode: str):

    filepath = Path("text_encrypted") / mode / filename

    with open(filepath, "r", encoding="utf-8") as file:
        saved = json.load(file)

    ciphertext = base64.b64decode(saved["ciphertext"])
    key = bytes.fromhex(saved["key"])
    iv = bytes.fromhex(saved["iv"]) if saved["iv"] is not None else None
    rounds = saved["rounds"]
    original_filename = saved["original_filename"]

    return ciphertext, key, iv, rounds, original_filename


def get_key():

    while True:
        try:
            key = bytes.fromhex(input("Podaj klucz: "))

            if len(key) == 8:
                return key

            print("Klucz musi mieć dokładnie 8 bajtów.")

        except ValueError:
            print("Nieprawidłowy format klucza.")


def get_iv():

    while True:
        try:
            iv = bytes.fromhex(input("Podaj IV: "))

            if len(iv) == 8:
                return iv

            print("IV musi mieć dokładnie 8 bajtów.")

        except ValueError:
            print("Nieprawidłowy format IV.")


def get_rounds():

    while True:
        try:
            rounds = int(input("Wybierz liczbę rund (1-16): "))

            if 1 <= rounds <= 16:
                return rounds

            print("Liczba rund musi być z zakresu 1-16.")

        except ValueError:
            print("Podaj poprawną liczbę.")


def main_menu():

    modes = {"1": "ECB", "2": "CBC", "3": "CFB"}

    print("""Wybierz tryb:

1. ECB
2. CBC
3. CFB
""")

    while True:
        mode = input("Wybierz opcję: ")

        if mode in modes:
            mode_name = modes[mode]
            break

        print("Nieprawidłowa opcja. Spróbuj ponownie.")

    print("""Wybierz co chcesz zrobić:

1. Szyfrowanie
2. Odszyfrowanie
""")

    while True:
        choice = input("Wybierz opcję: ")

        if choice in ("1", "2"):
            break

        print("Nieprawidłowa opcja. Spróbuj ponownie.")

    if choice == "1":

        print("""Wybierz co chcesz zaszyfrować:

1. Wpisany tekst
2. Tekst z pliku
3. Obraz
""")

        while True:
            option = input("Wybierz opcję: ")

            if option == "1":
                data = input("Podaj tekst do zaszyfrowania: ").encode("utf-8")

                filename = input("Podaj nazwę utworzonego pliku: ").strip()

                while not filename:
                    print("Nazwa pliku nie może być pusta.")
                    filename = input("Podaj nazwę utworzonego pliku: ").strip()

                if not Path(filename).suffix:
                    filename += ".txt"

                output_folder = Path("text_encrypted") / mode_name
                break

            elif option == "2":
                text = input("Podaj nazwę pliku: ").strip()
                filename = text if text.endswith(".txt") else f"{text}.txt"

                try:
                    with open(Path("text_samples") / filename, "rb") as file:
                        data = file.read()

                    output_folder = Path("text_encrypted") / mode_name
                    break

                except FileNotFoundError:
                    print("Nie znaleziono pliku. Spróbuj ponownie.")

            elif option == "3":
                image = input("Podaj nazwę pliku: ").strip()
                filename = image if image.endswith(".bmp") else f"{image}.bmp"

                image_path = Path("bmp_samples") / filename
                output_folder = Path("bmp_encrypted") / mode_name

                if image_path.exists():
                    break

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
                key = get_key()
                break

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
                    iv = get_iv()
                    break

                print("Nieprawidłowa opcja. Spróbuj ponownie.")

        rounds = get_rounds()

        if option == "3":

            output_folder.mkdir(parents=True, exist_ok=True)

            output_filename = f"{Path(filename).stem}_{mode_name}_{rounds}.bmp"

            print(f"Klucz: {key.hex()}")

            if iv is not None:
                print(f"IV: {iv.hex()}")

            try:
                encrypt_image(
                    str(Path("bmp_samples") / filename),
                    str(output_folder / output_filename),
                    mode_name, key, iv, rounds
                )

            except ValueError as e:
                print(f"Błąd szyfrowania obrazu: {e}")
                return

            save_image_result(key, iv, mode_name, rounds, filename)

            print(f"Zapisano zaszyfrowany obraz: {output_folder / output_filename}")

        else:

            if mode == "1":
                result = ecb.encrypt_ecb(data, key, rounds)

            elif mode == "2":
                result = encrypt_cbc(data, key, iv, rounds)

            else:
                result = encrypt_cfb(data, key, iv, rounds)

            print(f"Klucz: {key.hex()}")

            if iv is not None:
                print(f"IV: {iv.hex()}")

            print("Szyfrogram:", result)
            print("Szyfrogram Base64:", base64.b64encode(result).decode("ascii"))

            save_result(
                data, result, key, iv,
                mode_name, rounds, filename, str(output_folder)
            )

    elif choice == "2":

        print("""Wybierz co chcesz odszyfrować:

1. Wpisany szyfrogram
2. Tekst z pliku JSON
3. Obraz
""")

        while True:
            option = input("Wybierz opcję: ")

            if option in ("1", "2", "3"):
                break

            print("Nieprawidłowa opcja. Spróbuj ponownie.")

        if option == "1":

            while True:
                try:
                    encoded_data = input("Podaj szyfrogram w formacie Base64: ")
                    data = base64.b64decode(encoded_data, validate=True)
                    break

                except ValueError:
                    print("Nieprawidłowy szyfrogram Base64.")

            key = get_key()
            iv = get_iv() if mode in ("2", "3") else None
            rounds = get_rounds()

            original_filename = input("Podaj nazwę pliku wynikowego: ").strip()

            if not original_filename:
                original_filename = "decrypted_text.txt"
            elif not Path(original_filename).suffix:
                original_filename += ".txt"

            output_folder = Path("text_decrypted") / mode_name

        elif option == "2":

            while True:
                filename = input("Podaj nazwę pliku JSON: ").strip()

                if not filename.endswith(".json"):
                    filename += ".json"

                try:
                    data, key, iv, rounds, original_filename = load_result(
                        filename, mode_name
                    )
                    break

                except FileNotFoundError:
                    print("Nie znaleziono pliku. Spróbuj ponownie.")

                except (json.JSONDecodeError, KeyError, ValueError):
                    print("Nieprawidłowy plik JSON.")

            output_folder = Path("text_decrypted") / mode_name

        else:

            while True:
                filename = input("Podaj nazwę zaszyfrowanego pliku BMP: ").strip()

                if not filename.endswith(".bmp"):
                    filename += ".bmp"

                image_path = Path("bmp_encrypted") / mode_name / filename

                if image_path.exists():
                    break

                print("Nie znaleziono pliku. Spróbuj ponownie.")

            metadata_filename = f"{Path(filename).stem}_encrypted.json"
            metadata_path = Path("bmp_encrypted") / mode_name / metadata_filename

            try:
                with open(metadata_path, "r", encoding="utf-8") as file:
                    metadata = json.load(file)

                key = bytes.fromhex(metadata["key"])
                iv = bytes.fromhex(metadata["iv"]) if metadata["iv"] is not None else None
                rounds = metadata["rounds"]

            except FileNotFoundError:
                print(f"Nie znaleziono pliku z danymi szyfrowania: {metadata_path}")
                return

            except (json.JSONDecodeError, KeyError, ValueError):
                print("Nieprawidłowy plik JSON z danymi szyfrowania.")
                return

            output_folder = Path("bmp_decrypted") / mode_name
            output_folder.mkdir(parents=True, exist_ok=True)

            result_filename = f"{Path(filename).stem}_decrypted.bmp"

            try:
                decrypt_image(
                    str(image_path),
                    str(output_folder / result_filename),
                    mode_name, key, iv, rounds
                )

            except ValueError as e:
                print(f"Błąd odszyfrowania obrazu: {e}")
                return

            original_path = Path("bmp_samples") / metadata["original_filename"]
            decrypted_path = output_folder / result_filename

            if check_image_match(str(original_path), str(decrypted_path)):
                print("Odszyfrowany obraz jest zgodny z oryginałem")
            else:
                print("Odszyfrowany obraz różni się od oryginału")

            print(f"Zapisano odszyfrowany obraz: {output_folder / result_filename}")

            return

        try:
            if mode == "1":
                result = ecb.decrypt_ecb(data, key, rounds)

            elif mode == "2":
                result = decrypt_cbc(data, key, iv, rounds)

            else:
                result = decrypt_cfb(data, key, iv, rounds)

        except ValueError as e:
            print(f"Błąd odszyfrowania: {e}")
            return

        output_folder.mkdir(parents=True, exist_ok=True)

        output_path = output_folder / Path(original_filename).name

        with open(output_path, "wb") as file:
            file.write(result)

        print(f"Zapisano odszyfrowany plik: {output_path}")


main_menu()