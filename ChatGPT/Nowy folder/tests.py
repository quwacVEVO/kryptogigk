"""Unit and integration tests. Run: python -m unittest -v"""
import os
import random
import tempfile
import unittest
from pathlib import Path
from PIL import Image
from des_core import E_k, D_k
from modes_files import (
    crypt_bytes,
    pad_pkcs7,
    unpad_pkcs7,
    parse_key,
    KeyFormatError,
    PaddingError,
    ParityError,
    encode_ascii_parity,
    decode_ascii_parity,
    encrypt_file,
    decrypt_file,
)
from image_analysis import encrypt_image, decrypt_image, verify_images, analyze_image


class DESTests(unittest.TestCase):
    def test_known_vector(self):
        k = bytes.fromhex("133457799BBCDFF1")
        p = bytes.fromhex("0123456789ABCDEF")
        self.assertEqual(E_k(p, k).hex().upper(), "85E813540F0AB405")
        self.assertEqual(D_k(E_k(p, k), k), p)

    def test_roundtrip_random_all_rounds(self):
        rng = random.Random(44)
        for rounds in (2, 4, 8, 16):
            for _ in range(100):
                key = rng.randbytes(8)
                block = rng.randbytes(8)
                self.assertEqual(D_k(E_k(block, key, rounds), key, rounds), block)

    def test_bool_rounds_rejected(self):
        k = bytes.fromhex("133457799BBCDFF1")
        p = bytes.fromhex("0123456789ABCDEF")
        with self.assertRaises(ValueError):
            E_k(p, k, True)  # type: ignore[arg-type]

    def test_pycryptodome_reference(self):
        try:
            from Crypto.Cipher import DES
        except ImportError:
            self.skipTest("PyCryptodome nie jest zainstalowany.")
        rng = random.Random(123)
        for _ in range(100):
            key = rng.randbytes(8)
            block = rng.randbytes(8)
            self.assertEqual(E_k(block, key), DES.new(key, DES.MODE_ECB).encrypt(block))

        # Reference check for CBC and CFB-64 modes
        key = rng.randbytes(8)
        iv = rng.randbytes(8)
        data = rng.randbytes(61)
        padded = pad_pkcs7(data)
        self.assertEqual(
            crypt_bytes(data, key, "CBC", iv, 16, decrypt=False, padding=True),
            DES.new(key, DES.MODE_CBC, iv=iv).encrypt(padded),
        )
        self.assertEqual(
            crypt_bytes(data, key, "CFB", iv, 16, decrypt=False, padding=True),
            DES.new(key, DES.MODE_CFB, iv=iv, segment_size=64).encrypt(padded),
        )


class ModeTests(unittest.TestCase):
    key = bytes.fromhex("133457799BBCDFF1")
    wrong_key = bytes.fromhex("F1DFBC9B79573413")
    iv = bytes.fromhex("0102030405060708")

    def test_padding(self):
        for n in range(40):
            d = os.urandom(n)
            self.assertEqual(unpad_pkcs7(pad_pkcs7(d)), d)
        with self.assertRaises(PaddingError):
            unpad_pkcs7(b"12345678")

    def test_modes_various_lengths(self):
        for n in (0, 1, 7, 8, 15, 16, 1000, 8193):
            data = os.urandom(n)
            for mode in ("ECB", "CBC", "CFB"):
                iv = None if mode == "ECB" else self.iv
                c = crypt_bytes(data, self.key, mode, iv, 16, decrypt=False, padding=True)
                self.assertEqual(
                    crypt_bytes(c, self.key, mode, iv, 16, decrypt=True, padding=True),
                    data,
                )

    def test_parse_key_from_file(self):
        with tempfile.TemporaryDirectory() as td:
            p_bin = Path(td) / "k.bin"
            p_hex = Path(td) / "k.hex"
            p_txt = Path(td) / "k.txt"
            p_bad = Path(td) / "k.bad"

            p_bin.write_bytes(self.key)
            p_hex.write_text("133457799BBCDFF1\n", encoding="utf-8")
            p_txt.write_text("ABCDEFGH\r\n", encoding="utf-8")
            p_bad.write_text("za_krotki", encoding="utf-8")

            self.assertEqual(parse_key(str(p_bin), is_file=True), self.key)
            self.assertEqual(parse_key(str(p_hex), is_file=True), self.key)
            self.assertEqual(parse_key(str(p_txt), is_file=True), b"ABCDEFGH")
            with self.assertRaises(KeyFormatError):
                parse_key(str(p_bad), is_file=True)
            with self.assertRaises(KeyFormatError):
                parse_key(str(Path(td) / "missing.key"), is_file=True)

    def test_text_parity_matches_lecture_example(self):
        # Lecture slide example: "Adaś1" -> 10000010 11001001 11000011 11100111 01100011
        encoded = encode_ascii_parity("Adaś1")
        expected_bits = "1000001011001001110000111110011101100011"
        actual_bits = "".join(f"{b:08b}" for b in encoded)
        self.assertEqual(actual_bits, expected_bits)

        b = encode_ascii_parity("Zażółć gęślą jaźń")
        self.assertEqual(decode_ascii_parity(b), "Zazolc gesla jazn")
        with self.assertRaises(ParityError):
            decode_ascii_parity(bytes([b[0] ^ 0x01]))

    def test_file_roundtrip_lengths_and_parity(self):
        with tempfile.TemporaryDirectory() as td:
            for n in (0, 1, 7, 8, 15, 16, 1024):
                src = Path(td) / "in"
                enc = Path(td) / "enc"
                dec = Path(td) / "out"
                data = os.urandom(n)
                src.write_bytes(data)
                encrypt_file(str(src), str(enc), self.key, "CBC", self.iv, prepend_iv=True)
                decrypt_file(str(enc), str(dec), self.key, "CBC", has_prepended_iv=True)
                self.assertEqual(dec.read_bytes(), data)

            txt_in = Path(td) / "msg.txt"
            txt_enc = Path(td) / "msg.enc"
            txt_out = Path(td) / "msg.dec"
            txt_in.write_text("Zażółć gęślą jaźń 123!", encoding="utf-8")
            encrypt_file(str(txt_in), str(txt_enc), self.key, "CBC", self.iv, ascii_parity=True)
            decrypt_file(str(txt_enc), str(txt_out), self.key, "CBC", self.iv, ascii_parity=True)
            self.assertEqual(txt_out.read_text(encoding="utf-8"), "Zazolc gesla jazn 123!")

    def test_errors_and_wrong_key(self):
        with self.assertRaises(ValueError):
            E_k(b"12345678", b"bad")

        c = crypt_bytes(b"wiadomosc testowa do sprawdzenia klucza", self.key, "CBC", self.iv)
        with self.assertRaises(PaddingError):
            crypt_bytes(c, self.wrong_key, "CBC", self.iv, decrypt=True)

        corrupted = bytearray(c)
        corrupted[-1] ^= 0xFF
        with self.assertRaises((PaddingError, ValueError)):
            crypt_bytes(bytes(corrupted), self.key, "CBC", self.iv, decrypt=True)

        with self.assertRaises(FileNotFoundError):
            encrypt_file("nieistniejacy_plik_12345.bin", "out.bin", self.key, "ECB")


class ImageTests(unittest.TestCase):
    key = bytes.fromhex("133457799BBCDFF1")

    def test_image_roundtrip_png_bmp_and_palette(self):
        with tempfile.TemporaryDirectory() as td:
            # PNG RGB
            src_png = Path(td) / "src.png"
            enc_png = Path(td) / "enc.fimg"
            dec_png = Path(td) / "dec.png"
            Image.new("RGB", (17, 13), (20, 40, 60)).save(src_png)
            encrypt_image(str(src_png), str(enc_png), self.key, "CBC", 16, bytes(8))
            self.assertTrue(decrypt_image(str(enc_png), str(dec_png), self.key, verify_against=str(src_png)))

            # BMP RGB
            src_bmp = Path(td) / "src.bmp"
            enc_bmp = Path(td) / "enc_bmp.fimg"
            dec_bmp = Path(td) / "dec.bmp"
            Image.new("RGB", (19, 11), (100, 150, 200)).save(src_bmp)
            encrypt_image(str(src_bmp), str(enc_bmp), self.key, "CFB", 16, bytes(8))
            self.assertTrue(decrypt_image(str(enc_bmp), str(dec_bmp), self.key, verify_against=str(src_bmp)))

            # Indexed PNG ("P" mode with palette)
            src_p = Path(td) / "src_p.png"
            enc_p = Path(td) / "enc_p.fimg"
            dec_p = Path(td) / "dec_p.png"
            img_p = Image.new("RGB", (16, 16), (220, 40, 80)).convert("P", palette=Image.ADAPTIVE, colors=16)
            img_p.save(src_p)
            encrypt_image(str(src_p), str(enc_p), self.key, "ECB", 16)
            self.assertTrue(decrypt_image(str(enc_p), str(dec_p), self.key, verify_against=str(src_p)))
            self.assertTrue(verify_images(str(src_p), str(dec_p)))

    def test_analyze_outputs_and_error_propagation(self):
        with tempfile.TemporaryDirectory() as td:
            src = Path(td) / "tiny.png"
            res = Path(td) / "res"
            Image.new("RGB", (24, 16), (120, 60, 200)).save(src)
            rows = analyze_image(str(src), str(res), self.key)
            by_mode = {r["mode"]: r for r in rows}

            # 1-bit flip in ciphertext damages 1 block in ECB and 2 blocks in CBC/CFB
            self.assertEqual(by_mode["ECB"]["damaged_blocks"], 1)
            self.assertEqual(by_mode["CBC"]["damaged_blocks"], 2)
            self.assertEqual(by_mode["CFB"]["damaged_blocks"], 2)

            for fname in (
                "ecb_encrypted.png",
                "cbc_encrypted.png",
                "cfb_encrypted.png",
                "modes_comparison.png",
                "error_propagation.png",
                "rounds_images.png",
                "rounds_histograms.png",
                "report_tables.md",
            ):
                self.assertTrue((res / fname).exists(), f"Brak oczekiwanego pliku: {fname}")


if __name__ == "__main__":
    unittest.main()
