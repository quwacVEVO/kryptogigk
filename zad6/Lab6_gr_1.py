from permutation_tables import IP_TABLE, FP_TABLE, E_TABLE, sbox, P_TABLE, PC1, PC2, SHIFTS

def permute(bits: list[int], table: list[int]) -> list[int]:
    permute_list = []
    for i in table:
        permute_list.append(bits[i - 1])
    return permute_list

#Permutacja początkowa, bloku 64-bitowego
def IP(bits: list[int]) -> list[int]:
    #idk czy ten warunek jest potrzebny, jest powtórzony w FP, E_extension
    if len(bits) != 64:
        raise Exception("Lista bitów musi mieć długość 64")
    else:
        return permute(bits, IP_TABLE) #zwraca LISTĘ

#Permutacja końcowa, bloku 64-bitowego
def FP(bits: list[int]) -> list[int]:
    if len(bits) != 64:
        raise Exception("Lista bitów musi mieć długość 64")
    else:
        return permute(bits , FP_TABLE) #zwraca LISTĘ

#Rozszerzenie 32-bitowego bloku do 48 bitów, według tablicey E
def E_extension(bits_32: list[int]) -> list[int]:
    if len(bits_32) != 32:
        raise Exception("Lista bitów musi mieć długość 32")
    else:
        return permute(bits_32 , E_TABLE) #zwraca LISTĘ

#Podział 48-bitowego bloku na 8 bloków po 6 bitów
def sbox_substitution(bits_48: list[int]) -> list[int]:
    if len(bits_48) != 48:
            raise Exception("Lista bitów musi mieć długość 48")
    else:
        sbox_output = []

        for i in range(8):
            block = bits_48[i * 6:(i + 1) * 6]
            row = block[0] *2 + block[5]
            collumn = block[1]*8 + block[2]*4 + block[3]*2 + block[4]
            sbox_value = sbox[i][row][collumn]
            output = [                   #końcówka w pełni z chata
                (sbox_value >> 3) & 1,
                (sbox_value >> 2) & 1,
                (sbox_value >> 1) & 1,
                sbox_value & 1
            ]
            sbox_output.extend(output)

        return sbox_output

#Tu wrzucamy wynik z sbox_substitution 
def P_permutation(bits_32: list[int]) -> list[int]:
    if len(bits_32) != 32:
        raise Exception("Lista bitów musi mieć długość 32")
    else:
        return permute(bits_32 , P_TABLE) #zwraca LISTĘ

# Obrót (przesunięcie) listy w lewo zgodnie z tablicą shift
def rotl(bits: list[int], shifts: list[int]) -> list[int]:
    return bits[shifts:] + bits[:shifts]

#generuje listę rounds podkluczy 48-bitowych
def generate_subkeys(key_bits: list[int], rounds: int) -> list[list[int]]:
    cd = permute(key_bits, PC1) # Skrócenie key_bits do 56 bitów
    C = cd[:28]
    D = cd[28:]

    subkeys = []
    for i in range(rounds):
        C = rotl(C, SHIFTS[i])
        D = rotl(D, SHIFTS[i])
        subkeys.append(permute(C + D, PC2)) # Sumujemy dwie połówki, skracamy do 48 bitów i dodajemy jako podklucz

    return subkeys

def xor(a: list[int], b: list[int]) -> list[int]:
    return [x ^ y for x, y in zip(a, b)]

#Jedna runda Feistela, NIE JESTEM PEWNY CZY JEST TO POPRAWNE !
def feistel_round(left: list[int], right: list[int], subkey: list[int]) -> tuple[list[int], list[int]]:
    if len(left) != 32 or len(right) != 32 or len(subkey) != 48:
        raise Exception("Nieprawidłowa długość bloków lub podklucza, Left:" + str(len(left)) + " Right:" + str(len(right)) + " Subkey:" + str(len(subkey)))
    else:
        #Rozszerzenie 32-bitowego bloku do 48 bitów
        expanded_right = E_extension(right)

        #Prawa połowa
        new_right = xor(expanded_right, subkey)
        sbox_result = sbox_substitution(new_right)
        p_result = P_permutation(sbox_result)

        #Lewa połowa
        new_left = xor(left, p_result)

        return right, new_left  #Zwraca nową prawą i lewą połowę, w formie listy bitów (Poprawiłem - do lewego powinno wchodzić prawie niezmienione)


#ChatGPT, zmiana bytes na bits, oraz bits na bytes
def bytes_to_bits(data: bytes) -> list[int]:
    return [
        (byte >> i) & 1
        for byte in data
        for i in range(7, -1, -1)
    ]

def bits_to_bytes(bits: list[int]) -> bytes:
    if len(bits) % 8 != 0:
        raise ValueError("Liczba bitów musi być wielokrotnością 8")

    result = bytearray()

    for i in range(0, len(bits), 8):
        byte = 0

        for bit in bits[i:i+8]:
            byte = (byte << 1) | bit

        result.append(byte)

    return bytes(result)

# szyfruje 1 blok 8-bajtowy (64 bitowy) w sieci Feistela (domyślnie 2 rundy).
def E_k(block: bytes, key: bytes, rounds: int = 2) -> bytes:
    #zmiana bajtów na bity
    block_bits = bytes_to_bits(block)
    key_bits = bytes_to_bits(key)

    #podział bloku na lewą i prawą połowę
    IP_block = IP(block_bits)
    Left = IP_block[:32]
    Right = IP_block[32:]

    #generowanie podkluczy
    subkeys = generate_subkeys(key_bits, rounds)

    for round in range(rounds):
        Left, Right = feistel_round(Left, Right, subkeys[round])

    Full_bits = Right + Left  
    Final_permutation = FP(Full_bits)
    return bits_to_bytes(Final_permutation)

#Deszyfruje, różnica wzg E_k odwrócona kolejność podkluczy
def D_k(block: bytes, key: bytes, rounds: int = 2) -> bytes:
    #zmiana bajtów na bity
    block_bits = bytes_to_bits(block)
    key_bits = bytes_to_bits(key)

    #podział bloku na lewą i prawą połowę
    IP_block = IP(block_bits)
    Left = IP_block[:32]
    Right = IP_block[32:]

    #generowanie podkluczy
    subkeys = generate_subkeys(key_bits, rounds)
    subkeys.reverse() 

    for round in range(rounds):
        Left, Right = feistel_round(Left, Right, subkeys[round])

    Full_bits = Right + Left  
    Final_permutation = FP(Full_bits)
    return bits_to_bytes(Final_permutation)