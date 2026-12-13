"""Command-line interface for the DES/Feistel educational project."""
import argparse
import sys
from modes_files import (
    random_key,
    parse_key,
    parse_iv,
    encrypt_file,
    decrypt_file,
)
from image_analysis import encrypt_image, decrypt_image, analyze_image


def _resolve_key(args: argparse.Namespace, allow_random: bool = False) -> bytes:
    if allow_random and getattr(args, "random_key", False):
        k = random_key()
        print(f"Losowy klucz (zapisz go bezpiecznie): {k.hex()}")
        return k
    if args.key_file:
        return parse_key(args.key_file, is_file=True)
    if args.key:
        return parse_key(args.key)
    msg = "Podaj --key, --key-file" + (" albo --random-key." if allow_random else ".")
    raise ValueError(msg)


def _add_key_args(parser: argparse.ArgumentParser, allow_random: bool) -> None:
    parser.add_argument("--key", help="Klucz 8-bajtowy (tekst) lub 16 znaków hex.")
    parser.add_argument("--key-file", help="Ścieżka do pliku z kluczem (8 B binarny, tekst lub hex).")
    if allow_random:
        parser.add_argument("--random-key", action="store_true", help="Wylosuj bezpieczny klucz DES.")


def main() -> int:
    p = argparse.ArgumentParser(description="Edukacyjny szyfr DES/Feistel")
    sub = p.add_subparsers(dest="command", required=True)

    # file-encrypt
    fe = sub.add_parser("file-encrypt", help="Zaszyfruj plik.")
    fe.add_argument("input")
    fe.add_argument("output")
    _add_key_args(fe, allow_random=True)
    fe.add_argument("--mode", choices=["ECB", "CBC", "CFB"], default="CBC")
    fe.add_argument("--iv", help="Wektor IV (8 znaków lub 16 znaków hex); pominięcie losuje IV.")
    fe.add_argument("--rounds", type=int, choices=range(1, 17), default=16)
    fe.add_argument("--prepend-iv", action="store_true", help="Dołącz IV na początku pliku wyjściowego.")
    fe.add_argument(
        "--ascii-parity",
        action="store_true",
        help="Koduj plik tekstowy jako 7-bit ASCII (bez diakrytyków) + bit parzystości.",
    )

    # file-decrypt
    fd = sub.add_parser("file-decrypt", help="Odszyfruj plik.")
    fd.add_argument("input")
    fd.add_argument("output")
    _add_key_args(fd, allow_random=False)
    fd.add_argument("--mode", choices=["ECB", "CBC", "CFB"], default="CBC")
    fd.add_argument("--iv", help="Wektor IV (wymagany dla CBC/CFB bez --has-prepended-iv).")
    fd.add_argument("--rounds", type=int, choices=range(1, 17), default=16)
    fd.add_argument("--has-prepended-iv", action="store_true", help="Odczytaj IV z początku pliku.")
    fd.add_argument(
        "--ascii-parity",
        action="store_true",
        help="Dekoduj tekst z 7-bit ASCII + weryfikacja bitu parzystości.",
    )

    # image-encrypt
    ie = sub.add_parser("image-encrypt", help="Zaszyfruj obraz BMP/PNG.")
    ie.add_argument("input")
    ie.add_argument("output")
    _add_key_args(ie, allow_random=True)
    ie.add_argument("--mode", choices=["ECB", "CBC", "CFB"], default="CBC")
    ie.add_argument("--iv", help="Wektor IV; pominięcie losuje IV dla CBC/CFB.")
    ie.add_argument("--rounds", type=int, choices=range(1, 17), default=16)

    # image-decrypt
    id_p = sub.add_parser("image-decrypt", help="Odszyfruj obraz z kontenera .fimg.")
    id_p.add_argument("input")
    id_p.add_argument("output")
    _add_key_args(id_p, allow_random=False)
    id_p.add_argument("--verify-with", help="Opcjonalna ścieżka do oryginału w celu weryfikacji zgodności.")

    # analyze
    a = sub.add_parser("analyze", help="Uruchom pełny pakiet analizy obrazów (Grupa 3).")
    a.add_argument("--input", help="Ścieżka do obrazu BMP/PNG (pominięcie generuje sample.png).")
    a.add_argument("--results", default="results", help="Katalog wyjściowy na wyniki i wykresy.")
    _add_key_args(a, allow_random=False)

    args = p.parse_args()
    try:
        if args.command == "analyze":
            key = (
                parse_key(args.key_file, is_file=True)
                if args.key_file
                else (parse_key(args.key) if args.key else None)
            )
            analyze_image(args.input, args.results, key)
            return 0

        if args.command == "file-encrypt":
            key = _resolve_key(args, allow_random=True)
            iv = parse_iv(args.iv) if args.iv else None
            actual_iv = encrypt_file(
                args.input,
                args.output,
                key,
                args.mode,
                iv,
                args.rounds,
                args.prepend_iv,
                args.ascii_parity,
            )
            if actual_iv:
                print(f"IV: {actual_iv.hex()}")
        elif args.command == "file-decrypt":
            key = _resolve_key(args, allow_random=False)
            iv = parse_iv(args.iv) if args.iv else None
            decrypt_file(
                args.input,
                args.output,
                key,
                args.mode,
                iv,
                args.rounds,
                args.has_prepended_iv,
                args.ascii_parity,
            )
        elif args.command == "image-encrypt":
            key = _resolve_key(args, allow_random=True)
            iv = parse_iv(args.iv) if args.iv else None
            meta = encrypt_image(args.input, args.output, key, args.mode, args.rounds, iv)
            print(f"Zapisano zaszyfrowany kontener; IV={meta['iv']}")
        elif args.command == "image-decrypt":
            key = _resolve_key(args, allow_random=False)
            ok = decrypt_image(args.input, args.output, key, verify_against=args.verify_with)
            if args.verify_with:
                print(f"Obraz odszyfrowany. Zgodność z oryginałem: {'TAK' if ok else 'NIE'}")
                return 0 if ok else 1
            print("Obraz odszyfrowany.")
        return 0
    except (OSError, ValueError, KeyError) as exc:
        print(f"Błąd: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
