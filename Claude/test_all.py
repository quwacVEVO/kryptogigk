# -*- coding: utf-8 -*-
"""Testy wszystkich grup.  Uruchomienie:  python -m unittest -v test_all"""
import os
import random
import shutil
import subprocess
import sys
import tempfile
import unittest

import des_core as d
import modes
import image_crypto as ic

HERE = os.path.dirname(os.path.abspath(__file__))

# Znane wektory testowe DES (16 rund): (klucz, tekst jawny, szyfrogram)
KNOWN_VECTORS = [
    ("133457799BBCDFF1", "0123456789ABCDEF", "85E813540F0AB405"),
    ("0E329232EA6D0D73", "8787878787878787", "0000000000000000"),
    ("0000000000000000", "0000000000000000", "8CA64DE9C1B123A7"),
    ("FFFFFFFFFFFFFFFF", "FFFFFFFFFFFFFFFF", "7359B2163E4EDC58"),
    ("3000000000000000", "1000000000000001", "958E6E627A05557B"),
    ("1111111111111111", "1111111111111111", "F40379AB9E0EC533"),
    ("0123456789ABCDEF", "1111111111111111", "17668DFC7292532D"),
    ("1111111111111111", "0123456789ABCDEF", "8A5AE1F81AB8F2DD"),
    ("FEDCBA9876543210", "0123456789ABCDEF", "ED39D950FA74BCC4"),
]

try:
    from Crypto.Cipher import DES as LibDES  # pycryptodome (opcjonalnie)
except ImportError:
    LibDES = None


def b(h):
    return bytes.fromhex(h)


def read(path):
    with open(path, "rb") as f:
        return f.read()


def img_info(path):
    from PIL import Image
    with Image.open(path) as im:
        return im.size, im.tobytes()


# ===========================================================================
# GRUPA 1
# ===========================================================================
class TestGrupa1(unittest.TestCase):

    def test_sboxes_are_row_permutations(self):
        # kazdy wiersz S-boxa DES to permutacja 0..15 (wykrywa literowki ze slajdow)
        for i, box in enumerate(d.SBOX):
            for r, row in enumerate(box):
                self.assertEqual(sorted(row), list(range(16)), "S%d wiersz %d" % (i + 1, r))

    def test_fp_is_inverse_of_ip(self):
        for _ in range(200):
            x = random.getrandbits(64)
            self.assertEqual(d.final_permutation(d.initial_permutation(x)), x)
        inv = [0] * 64
        for i, p in enumerate(d.IP):
            inv[p - 1] = i + 1
        self.assertEqual(inv, d.FP)

    def test_sbox_examples_from_slide6(self):
        self.assertEqual(d.sbox_lookup(0, 0b010011), 6)
        self.assertEqual(d.sbox_lookup(0, 0b100111), 2)
        self.assertEqual(d.sbox_lookup(0, 0b111010), 10)
        self.assertEqual(d.sbox_lookup(0, 0b010100), 6)

    def test_round_example_from_slides_14_21(self):
        L0 = int("01100010000110010110001000011001", 2)
        R0 = int("00100010010110010010000110010011", 2)
        K = int("000011110000010111100110000011110000010111100110", 2)
        e = d.expand(R0)
        self.assertEqual(e, int("100100000100001011110010100100000011110010100110", 2))
        self.assertEqual(e ^ K, int("100111110100011100010100100111110011100101000000", 2))
        s = d.sboxes(e ^ K)
        self.assertEqual(s, int("00101100001010000111111011011101", 2))
        f = d.p_permutation(s)
        self.assertEqual(f, int("00111010001111000000101011111101", 2))
        self.assertEqual(d.feistel_f(R0, K), f)          # wersja szybka = wolna
        R1 = L0 ^ f
        self.assertEqual(R1, int("01011000001001010110100011100100", 2))

    def test_fast_f_equals_slow_f(self):
        for _ in range(2000):
            r, k = random.getrandbits(32), random.getrandbits(48)
            self.assertEqual(d.feistel_f(r, k), d.feistel_f_slow(r, k))

    def test_key_schedule_known(self):
        # klasyczny przyklad (J. Orlin Grabbe): K1 i K16 dla klucza 133457799BBCDFF1
        ks = d.key_schedule(0x133457799BBCDFF1)
        self.assertEqual(ks[0], int("000110110000001011101111111111000111000001110010", 2))
        self.assertEqual(ks[15], int("110010110011110110001011000011100001011111110101", 2))

    def test_known_vectors_16_rounds(self):
        for k, p, c in KNOWN_VECTORS:
            self.assertEqual(d.E_k(b(p), b(k), 16).hex().upper(), c, "klucz %s" % k)
            self.assertEqual(d.D_k(b(c), b(k), 16).hex().upper(), p, "klucz %s" % k)

    def test_rivest_iterative(self):
        # R. Rivest, "Testing implementations of DES" (1985):
        # x0 = 9474B8E8C73BCA7D, x_{i+1} = E_{x_i}(x_i) dla parzystych i, D dla nieparzystych
        x = b("9474B8E8C73BCA7D")
        for i in range(16):
            x = d.E_k(x, x, 16) if i % 2 == 0 else d.D_k(x, x, 16)
        self.assertEqual(x.hex().upper(), "1B1A2DDB4C642438")

    def test_dk_ek_random_many_rounds(self):
        rng = random.Random(42)
        for rounds in (1, 2, 3, 4, 5, 8, 12, 16):
            for _ in range(300):
                x, k = rng.getrandbits(64).to_bytes(8, "big"), rng.getrandbits(64).to_bytes(8, "big")
                y = d.E_k(x, k, rounds)
                self.assertEqual(d.D_k(y, k, rounds), x)

    def test_default_is_two_rounds_and_differs(self):
        x, k = b("0123456789ABCDEF"), b("133457799BBCDFF1")
        self.assertEqual(d.E_k(x, k), d.E_k(x, k, 2))
        self.assertNotEqual(d.E_k(x, k, 2), d.E_k(x, k, 16))

    def test_interface_validation(self):
        with self.assertRaises(ValueError):
            d.E_k(b"short", b"12345678")
        with self.assertRaises(ValueError):
            d.E_k(b"12345678", b"12345678", 0)
        with self.assertRaises(ValueError):
            d.E_k(b"12345678", b"12345678", 17)

    @unittest.skipIf(LibDES is None, "brak pycryptodome - porownanie z biblioteka pominiete")
    def test_compare_with_library(self):
        rng = random.Random(7)
        for _ in range(500):
            x, k = rng.getrandbits(64).to_bytes(8, "big"), rng.getrandbits(64).to_bytes(8, "big")
            self.assertEqual(d.E_k(x, k, 16), LibDES.new(k, LibDES.MODE_ECB).encrypt(x))


# ===========================================================================
# GRUPA 2
# ===========================================================================
class TestGrupa2(unittest.TestCase):
    KEY = b("133457799BBCDFF1")
    IV = b("0011223344556677")

    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_text_to_bits_slide12(self):
        bits = modes.text_to_bits7p("Adaś1")
        self.assertEqual("".join(map(str, bits)), "1000001011001001110000111110011101100011")
        self.assertEqual(modes.bits7p_to_text(bits), "Adas1")
        bad = list(bits)
        bad[3] ^= 1
        with self.assertRaises(modes.WrongKeyError):
            modes.bits7p_to_text(bad)

    def test_strip_diacritics(self):
        self.assertEqual(modes.strip_diacritics("Zażółć gęślą jaźń ĄĆĘŁŃÓŚŹŻ"),
                         "Zazolc gesla jazn ACELNOSZZ")

    def test_bits_bytes_roundtrip(self):
        data = os.urandom(37)
        self.assertEqual(modes.bits_to_bytes(modes.bytes_to_bits(data)), data)

    def test_padding_all_lengths(self):
        for scheme in ("bit", "pkcs7"):
            for n in range(0, 41):
                data = os.urandom(n)
                p = modes.pad(data, scheme)
                self.assertEqual(len(p) % 8, 0)
                self.assertGreater(len(p), len(data))
                self.assertEqual(modes.unpad(p, scheme), data)

    def test_bad_padding_detected(self):
        with self.assertRaises(modes.PaddingError):
            modes.unpad(b"AAAAAAAA", "bit")
        with self.assertRaises(modes.PaddingError):
            modes.unpad(b"AAAAAAA\x09", "pkcs7")

    def test_cbc_definition(self):
        x = os.urandom(24)
        y = modes.cbc_encrypt(x, self.KEY, self.IV, 16)
        self.assertEqual(y[:8], d.E_k(modes.xor(x[:8], self.IV), self.KEY, 16))
        self.assertEqual(y[8:16], d.E_k(modes.xor(x[8:16], y[:8]), self.KEY, 16))

    def test_cfb_definition(self):
        x = os.urandom(24)
        y = modes.cfb_encrypt(x, self.KEY, self.IV, 16)
        self.assertEqual(y[:8], modes.xor(d.E_k(self.IV, self.KEY, 16), x[:8]))
        self.assertEqual(y[8:16], modes.xor(d.E_k(y[:8], self.KEY, 16), x[8:16]))

    def test_cfb_decryption_with_Dk_would_fail(self):
        # ilustracja bledu na slajdzie 10 (X1 = D_k(IV) xor Y1 jest niepoprawne)
        x = os.urandom(16)
        y = modes.cfb_encrypt(x, self.KEY, self.IV, 16)
        wrong = modes.xor(d.D_k(self.IV, self.KEY, 16), y[:8])
        self.assertNotEqual(wrong, x[:8])
        self.assertEqual(modes.cfb_decrypt(y, self.KEY, self.IV, 16), x)

    def test_modes_roundtrip_various_lengths(self):
        for mode in modes.MODES:
            for rounds in (2, 16):
                for n in (0, 1, 7, 8, 9, 15, 16, 17, 63, 64, 65, 1000):
                    data = os.urandom(n)
                    blob = modes.encrypt_bytes(data, self.KEY, mode, rounds)
                    self.assertEqual(modes.decrypt_bytes(blob, self.KEY), data,
                                     "%s r=%d n=%d" % (mode, rounds, n))

    def test_cfb_partial_block_no_padding(self):
        for n in (1, 5, 13, 21):
            data = os.urandom(n)
            c = modes.cfb_encrypt(data, self.KEY, self.IV)
            self.assertEqual(len(c), n)
            self.assertEqual(modes.cfb_decrypt(c, self.KEY, self.IV), data)

    def test_file_roundtrip_various_lengths(self):
        for mode in modes.MODES:
            for n in (0, 1, 7, 8, 9, 100, 4097):
                src = os.path.join(self.tmp, "in_%d.bin" % n)
                enc = os.path.join(self.tmp, "enc.bin")
                dec = os.path.join(self.tmp, "dec.bin")
                data = os.urandom(n)
                with open(src, "wb") as f:
                    f.write(data)
                modes.encrypt_file(src, enc, self.KEY, mode, 4)
                modes.decrypt_file(enc, dec, self.KEY)
                with open(dec, "rb") as f:
                    self.assertEqual(f.read(), data)

    def test_text_file_polish(self):
        text = "Zażółć gęślą jaźń. Kryptologia lab 6 - DES!\n" * 5
        src = os.path.join(self.tmp, "t.txt")
        with open(src, "w", encoding="utf-8") as f:
            f.write(text)
        modes.encrypt_file(src, src + ".enc", self.KEY, "cbc", 16)
        modes.decrypt_file(src + ".enc", src + ".dec", self.KEY)
        with open(src + ".dec", encoding="utf-8") as f:
            self.assertEqual(f.read(), text)

    def test_text_7p_path(self):
        blob = modes.encrypt_text_7p("Adaś1 i Zażółć", self.KEY, "cfb", 16)
        self.assertEqual(modes.decrypt_text_7p(blob, self.KEY), "Adas1 i Zazolc")

    def test_wrong_key_detected(self):
        blob = modes.encrypt_bytes(b"tajna wiadomosc", self.KEY, "cbc", 16)
        with self.assertRaises(modes.WrongKeyError):
            modes.decrypt_bytes(blob, b("0000000000000001"))

    def test_corrupted_padding_detected(self):
        # poprawny klucz, ale ostatni blok szyfrogramu odszyfrowuje sie do "AAAAAAAA"
        body = modes.ecb_encrypt(b"AAAAAAAA", self.KEY, 2)
        blob = (modes.MAGIC + bytes([1, 0, 2, 0]) + b"\x00" * 8 +
                modes.key_check_value(self.KEY, 2) + body)
        with self.assertRaises(modes.PaddingError):
            modes.decrypt_bytes(blob, self.KEY)

    def test_truncated_and_foreign_file(self):
        blob = modes.encrypt_bytes(b"x" * 20, self.KEY, "cbc")
        with self.assertRaises(modes.FileFormatError):
            modes.decrypt_bytes(blob[:-3], self.KEY)
        with self.assertRaises(modes.FileFormatError):
            modes.decrypt_bytes(b"to nie jest szyfrogram", self.KEY)

    def test_key_format_errors(self):
        for bad in ("", "123", "ZZZZZZZZZZZZZZZZ", "133457799BBCDFF1FF", b"\xff\xfe"):
            with self.assertRaises(modes.KeyFormatError):
                modes.parse_key(bad)
        self.assertEqual(modes.parse_key("13 34 57 79 9B BC DF F1\n"), self.KEY)
        self.assertEqual(modes.parse_key("0x133457799bbcdff1"), self.KEY)

    def test_missing_file(self):
        with self.assertRaises(FileNotFoundError):
            modes.encrypt_file(os.path.join(self.tmp, "nie_ma.txt"), "x", self.KEY)
        with self.assertRaises(FileNotFoundError):
            modes.read_key_file(os.path.join(self.tmp, "brak_klucza.txt"))

    def test_random_key_parity(self):
        for _ in range(50):
            k = modes.random_key()
            self.assertTrue(all(bin(x).count("1") % 2 == 1 for x in k))

    def test_dummy_xor_cipher_integration(self):
        # krok 2 planu prac: tryby dzialaja tez z atrapa E/D
        data = os.urandom(32)
        y = modes.cbc_encrypt(data, self.KEY, self.IV, enc=d.E_xor_dummy)
        self.assertEqual(modes.cbc_decrypt(y, self.KEY, self.IV, dec=d.D_xor_dummy), data)

    def test_cli_no_traceback(self):
        py = sys.executable
        kf = os.path.join(self.tmp, "k.txt")
        with open(kf, "w") as f:
            f.write("niepoprawny klucz")
        r = subprocess.run([py, os.path.join(HERE, "modes.py"), "encrypt",
                            os.path.join(self.tmp, "brak.txt"), "o.bin", "--key", kf],
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.assertEqual(r.returncode, 1)
        self.assertIn(b"BLAD", r.stderr)
        self.assertNotIn(b"Traceback", r.stderr)


# ===========================================================================
# GRUPA 3
# ===========================================================================
class TestGrupa3(unittest.TestCase):
    KEY = b("0E329232EA6D0D73")
    IV = b("A1B2C3D4E5F60718")

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.png = os.path.join(cls.tmp, "t.png")
        ic.make_test_image(cls.png, (64, 48))
        cls.bmp = os.path.join(cls.tmp, "t.bmp")
        from PIL import Image
        Image.open(cls.png).save(cls.bmp)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_bmp_roundtrip_header_plain(self):
        for mode in modes.MODES:
            enc = os.path.join(self.tmp, "e_%s.bmp" % mode)
            dec = os.path.join(self.tmp, "d_%s.bmp" % mode)
            ic.process_image(self.bmp, enc, self.KEY, mode, self.IV, 16)
            ic.process_image(enc, dec, self.KEY, mode, self.IV, 16, decrypt=True)
            orig = read(self.bmp)
            e = read(enc)
            off = int.from_bytes(orig[10:14], "little")
            self.assertEqual(e[:off], orig[:off], "naglowek musi zostac jawny")
            self.assertNotEqual(e[off:], orig[off:])
            self.assertEqual(read(dec), orig)

    def test_png_roundtrip(self):
        for mode in modes.MODES:
            enc = os.path.join(self.tmp, "e_%s.png" % mode)
            dec = os.path.join(self.tmp, "d_%s.png" % mode)
            ic.process_image(self.png, enc, self.KEY, mode, self.IV, 4)
            ic.process_image(enc, dec, self.KEY, mode, self.IV, 4, decrypt=True)
            self.assertEqual(img_info(dec), img_info(self.png))
            self.assertEqual(img_info(enc)[0], img_info(self.png)[0])
            self.assertNotEqual(img_info(enc)[1], img_info(self.png)[1])

    def test_ecb_leaks_patterns_cbc_not(self):
        pix = b"\x10\x20\x30\x40\x50\x60\x70\x80" * 50
        e = ic.encrypt_pixels(pix, self.KEY, "ecb", self.IV, 16)
        c = ic.encrypt_pixels(pix, self.KEY, "cbc", self.IV, 16)
        self.assertEqual(len(set(modes.split_blocks(e))), 1)
        self.assertEqual(len(set(modes.split_blocks(c))), 50)

    def test_non_multiple_of_8_pixels(self):
        pix = os.urandom(8 * 10 + 5)
        for mode in modes.MODES:
            e = ic.encrypt_pixels(pix, self.KEY, mode, self.IV, 2)
            self.assertEqual(len(e), len(pix))
            self.assertEqual(ic.decrypt_pixels(e, self.KEY, mode, self.IV, 2), pix)

    def test_error_propagation(self):
        pix = os.urandom(8 * 20)
        expected = {"ecb": [10], "cbc": [10, 11], "cfb": [10, 11]}
        for mode in modes.MODES:
            e = ic.encrypt_pixels(pix, self.KEY, mode, self.IV, 16)
            p = ic.decrypt_pixels(ic.flip_bit(e, 10 * 8 + 2), self.KEY, mode, self.IV, 16)
            dmg = ic.damaged_blocks(pix, p)
            self.assertEqual([blk for blk, _ in dmg], expected[mode], mode)
        # CBC: drugi blok ma dokladnie 1 bledny bit; CFB: pierwszy blok ma 1 bledny bit
        e = ic.encrypt_pixels(pix, self.KEY, "cbc", self.IV, 16)
        dmg = ic.damaged_blocks(pix, ic.decrypt_pixels(ic.flip_bit(e, 82), self.KEY, "cbc", self.IV, 16))
        self.assertEqual(dmg[1][1], 1)
        e = ic.encrypt_pixels(pix, self.KEY, "cfb", self.IV, 16)
        dmg = ic.damaged_blocks(pix, ic.decrypt_pixels(ic.flip_bit(e, 82), self.KEY, "cfb", self.IV, 16))
        self.assertEqual(dmg[0][1], 1)

    def test_unsupported_format(self):
        p = os.path.join(self.tmp, "x.txt")
        with open(p, "w") as f:
            f.write("hello")
        with self.assertRaises(modes.DesLabError):
            ic.load_image(p)


if __name__ == "__main__":
    unittest.main(verbosity=2)
