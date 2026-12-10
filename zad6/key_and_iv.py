import secrets

def generate_random_key() -> bytes:
    return secrets.token_bytes(8)

def generate_random_iv() -> bytes:
    return secrets.token_bytes(8)

key = generate_random_key()
iv = generate_random_iv()

print("Klucz:", key)
print("Długość klucza:", len(key))

print("IV:", iv)
print("Długość IV:", len(iv))