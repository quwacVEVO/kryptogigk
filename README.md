## **SZYFROWANIE BLOKOWE DES**
###### Poniżej znajduje się podział zadań. Jest to sprecyzowany podział wg tego zaproponowanego (zadania.pdf). Jest to sugestia wykonania zadań, tak aby były one spójne we wszystkich grupach. W przypadku nieścisłości lub pytań prosimy o kontakt.
---

#### **GRUPA 2** (Tryby pracy, pliki i padding)
1. **Wczytanie pliku do zaszyfrowania oraz klucza.** Należy zaimplementować funkcje:
	- `read_file(file_path: str) -> bytes` – wczytuje plik binarnie (`"rb"`) i zwraca bajty.
	- `read_key(key_path: str) -> bytes` – wczytuje klucz z pliku, sprawdza długość i zwraca `bytes` (8 bajtów).

2. **Zamiana tekstu na ciągi/tablice bitów i podział na bloki 64-bitowe z paddingiem.** Należy zaimplementować funkcje:
	- `bytes_to_bits(data: bytes) -> list[int]` – konwertuje bajty/tekst na listę bitów (`0`/`1`).
	- `pad(data: bytes) -> bytes` – dopisuje padding do wielokrotności 8 bajtów (64 bitów).
	- `split_blocks(data: bytes) -> list[bytes]` – dzieli dane na bloki 64-bitowe (8-bajtowe).

3. **Implementacja trybów CBC i CFB z wektorem inicjalizacyjnym (`IV`).** Należy zaimplementować funkcje:
	- `xor_bytes(a: bytes, b: bytes) -> bytes` – wykonuje XOR na dwóch 8-bajtowych blokach.
	- `encrypt_cbc(data: bytes, key: bytes, iv: bytes, rounds: int = 2) -> bytes` – dodaje padding i szyfruje w trybie CBC.
	- `encrypt_cfb(data: bytes, key: bytes, iv: bytes, rounds: int = 2) -> bytes` – dodaje padding i szyfruje w trybie CFB.

4. **Połączenie bloków, zamiana na tekst, usunięcie paddingu i zapis do pliku.** Należy zaimplementować funkcje:
	- `join_blocks(blocks: list[bytes]) -> bytes` – łączy bloki w ciąg bajtów.
	- `bits_to_bytes(bits: list[int]) -> bytes` – konwertuje listę bitów na bajty/tekst.
	- `unpad(data: bytes) -> bytes` – usuwa padding po deszyfrowaniu.
	- `write_file(file_path: str, data: bytes)` – zapisuje bajty binarnie (`"wb"`) do pliku.
	- `encrypt_file(in_path: str, out_path: str, key: bytes, iv: bytes, mode: str, rounds: int = 2)` – wczytuje plik, szyfruje wybranym trybem i zapisuje wynik (np. `iv + ciphertext`).

5. **Analogiczna implementacja deszyfrowania.** Należy zaimplementować funkcje:
	- `decrypt_cbc(ciphertext: bytes, key: bytes, iv: bytes, rounds: int = 2) -> bytes` – deszyfruje w trybie CBC i usuwa padding.
	- `decrypt_cfb(ciphertext: bytes, key: bytes, iv: bytes, rounds: int = 2) -> bytes` – deszyfruje w trybie CFB i usuwa padding.
	- `decrypt_file(in_path: str, out_path: str, key: bytes, iv: bytes, mode: str, rounds: int = 2)` – wczytuje zaszyfrowany plik, deszyfruje wybranym trybem, usuwa padding i zapisuje wynik.

6. **DODATKOWO:**
	- Kontrola błędów bez zawieszania programu: brak pliku, zły format klucza/`IV`, wykrywanie błędnego klucza lub uszkodzonego paddingu.
	- Testy plików o różnej długości (np. 0 B, 1 B, 7 B, 8 B, 9 B, długi plik).

####
	Należy wybrać stosowany padding (np. PKCS#7) i zaznaczyć dokładnie wybór, aby Grupy 3 i 5 użyły tego samego (może być informacja do grupy koordynującej).
	Do czasu ukończenia prac przez Grupę 1 należy testować tylko na XOR.

---

#### **HARMONOGRAM**:
- **Grupa 2** 
	- *10.12 do godz. 14* (wymagania podstawowe - przy czym dwa pierwsze punkty mogą być zrobione niezależnie)
	- *13.12 do godz. 20* (wymaganie dodatkowe)

*Zadania na pierwsze deadliny są **OBOWIĄZKOWE**, w razie problemów z resztą zadań, należy zgłosić się do grupy koordynującej*

#### jeśli macie coś odpuścić lub wiecie, że nie dacie rady czasowo prosimy o PILNY kontakt

#### **OSTATECZNY TERMIN NA PRZESŁANIE SPRAWOZDAŃ 13.12 GODZINA 20.00**

---

#### **WYMAGANIA OGÓLNE**
- **Rejestracja czasu pracy:** Każdy członek grupy rejestruje swoje roboczogodziny z podziałem na zadania (z końcowym podsumowaniem).
- **Sprawozdanie własne grupy:** Każda grupa przygotowuje sprawozdanie ze swojej części, zawierające obowiązkowo **wnioski**: elementy łatwe i problematyczne, napotkane błędy, sposób ich rozwiązania oraz elementy, których nie udało się zrealizować.

---
#### **PRZYKŁADOWE ŹRÓDŁA INFORMACJI**
- wykłady z kryptografii oraz materiał w zadaniu,
- https://share.google/IMJyJx0gck7Q8NHKC
- https://share.google/NHmFngsCGFH5dlspJ
- https://en.wikipedia.org/wiki/Data_Encryption_Standard

####
	Wszelkie pytania i wątpliwości należy natychmiast zgłaszać grupie koordynującej.