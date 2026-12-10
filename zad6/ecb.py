from Lab6_gr_1 import E_k, D_k
from Lab6_gr_2 import pad, unpad, _check

def encrypt_ecb(data: bytes, key: bytes, rounds: int = 2) -> bytes:
    if len(key) != 8:
        raise ValueError("Klucz musi mieć 8 bajtów")
    
    if not 1 <= rounds <= 16:
        raise ValueError("Liczba rund musi być z zakresu 1-16")

    data = pad(data)
    encrypted_data = bytearray()

    for i in range(0, len(data), 8):
        block = data[i:i+8]
        encrypted_data.extend(E_k(block, key, rounds))

    return bytes(encrypted_data)


def decrypt_ecb(ciphertext: bytes, key: bytes, rounds: int = 2) -> bytes:
    if len(key) != 8:
        raise ValueError("Klucz musi mieć 8 bajtów")
    
    if not 1 <= rounds <= 16:
        raise ValueError("Liczba rund musi być z zakresu 1-16")

    if len(ciphertext) == 0 or len(ciphertext) % 8 != 0:
        raise ValueError("Błędna długość zaszyfrowanego tekstu")

    decrypted_data = bytearray()

    for i in range(0, len(ciphertext), 8):
        block = ciphertext[i:i+8]
        decrypted_data.extend(D_k(block, key, rounds))

    return unpad(bytes(decrypted_data))