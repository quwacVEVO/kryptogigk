import json
import unittest
import Lab6_gr_1

with open("vectors.json") as f:
    vectors: list[list[int]] = json.load(f)

with open("keys.json") as f:
    keys: list[list[int]] = json.load(f)


class test(unittest.TestCase):
    def test_encryption(self): # Testuje czy D_k(E_k) daje id
        key = Lab6_gr_1.bits_to_bytes(keys[0])
        for vector in vectors:
            block = Lab6_gr_1.bits_to_bytes(vector)
            E = Lab6_gr_1.E_k(block, key)
            D = Lab6_gr_1.D_k(E, key)
            self.assertEqual(D, block)

    def test_known_vector(self): # Testuje poprawność algorytmu dla znanego wektora (sugestia clankera)
        c = Lab6_gr_1.E_k(bytes.fromhex("0123456789ABCDEF"),
                          bytes.fromhex("133457799BBCDFF1"), rounds=16)
        self.assertEqual(c, bytes.fromhex("85E813540F0AB405"))

if __name__ == "__main__":
    unittest.main()


