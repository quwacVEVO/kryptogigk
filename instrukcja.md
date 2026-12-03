## **SZYFROWANIE BLOKOWE DES**
###### Poniżej znajduje się podział zadań. Jest to sprecyzowany podział wg tego zaproponowanego (zadania.pdf). Jest to sugestia wykonania zadań, tak aby były one spójne we wszystkich grupach. W przypadku nieścisłości lub pytań prosimy o kontakt.
---

#### **OGÓLNE USTALENIA**
1. **Przepływ danych:**
   - **Przygotowanie (G2 / G3):** `plik / obraz / tekst` → `bytes` → `padding (wielokrotność 8 B)` → `bloki po 8 bajtów`
   - **Rdzeń DES (G1):** `blok 8 B` → `tablica 64 bitów [0, 1, ...]` → `rundy DES` → `blok 8 B`
   - **Wynik (G2 / G3):** `łączenie bloków (bytes)` → *(przy deszyfrowaniu: `unpad`)* → `zapis do pliku`
2. **Pliki i tekst:** pliki należy wczytywać i zapisywać binarnie (`"rb"` / `"wb"`), aby operować na typie `bytes` (tekst z konsoli należy konwertować na bajty w UTF-8).
3. **Interfejs między grupami:** blok, klucz oraz wektor `IV` mają długość **8 bajtów (64 bity)** i w takiej formie (`bytes`) należy przekazywać je między funkcjami (`E_k`, `D_k`, `CBC`, `CFB`, `ECB`).
4. **Klucz i `IV` na wejściu:** przy wczytywaniu z pliku lub z klawiatury należy zapewnić, aby po konwersji na bajty miały zawsze **8 bajtów (64 bity)**.
5. **Reprezentacja bitowa (Grupa 1 oraz konwersja w Grupie 2):** bajty należy przekształcać na bity w kolejności **Big-Endian** (od najstarszego bitu bajtu) i przechowywać jako listę `0` i `1`, np. `[0, 1, 0, 1, ...]` (64 elementy na blok).
6. **Indeksowanie w permutacjach:** tablice DES numerują bity od **`1` do `N`**, więc przy odwołaniach do listy bitów w Pythonie należy odejmować `1` od indeksu.
7. **Padding:** dane należy dopełnić do wielokrotności 8 bajtów (np. PKCS#7 – wybór określa i dokumentuje Grupa 2) i stosować go spójnie we wszystkich trybach (`ECB`, `CBC`, `CFB`).
8. **Wspólne testy:** wszystkie grupy (w tym Grupa 5) testują kod na tym samym pliku tekstowym, obrazie BMP oraz kluczach od Grupy 4.
9. **Git:** każda grupa działa na swoim wewnętrznym branchu, **PLIKI POTRZEBNE DO WYKONANIA NASTĘPNYCH ZADAŃ** będą na głównym branchu, ich łączeniem zajmuje się **GRUPA KOORDYNUJĄCA**. Gotowe rozwiązania również będą znajdować się na głównym branchu. **W PRZYPADKU PYTAŃ, NALEŻY BEZWŁOCZNIE, NATYCHMIASTOWO KONTAKTOWAĆ SIĘ Z GRUPĄ KOORDYNUJĄCĄ**.

---

#### **GRUPA 1** (Sieć Feistela i DES)
1. **Implementacja w Pythonie permutacji IP i FP, rozszerzenia E, S-boxów, permutacji P oraz harmonogramu podkluczy.** 
Należy zaimplementować funkcje:
	- `permute(bits: list[int], table: list[int]) -> list[int]` – przestawia bity według tablicy (indeksy od `1` do `N`).
	- `IP(bits: list[int]) -> list[int]` i `FP(bits: list[int]) -> list[int]` – permutacja początkowa i końcowa bloku 64-bitowego.
	- `E_extension(bits_32: list[int]) -> list[int]` – rozszerza prawą połowę bloku (32 bity) do 48 bitów według tablicy `E`.
	- `sbox_substitution(bits_48: list[int]) -> list[int]` – dzieli 48 bitów na osiem 6-bitowych bloków, przepuszcza przez 8 standardowych S-boxów (`S1`–`S8`), zwraca 32 bity.
	- `P_permutation(bits_32: list[int]) -> list[int]` – permutuje 32 bity po S-boxach według tablicy `P`.
	- `generate_subkeys(key_bits: list[int], rounds: int) -> list[list[int]]` – generuje listę `rounds` podkluczy 48-bitowych.

2. **Implementacja `E_k` i `D_k` w sieci Feistela dla bloku 64-bitowego, z użyciem dwóch rund DESa.** Należy zaimplementować funkcje:
	- `feistel_round(left: list[int], right: list[int], subkey: list[int]) -> tuple[list[int], list[int]]` – wykonuje jedną rundę sieci Feistela.
	- `E_k(block: bytes, key: bytes, rounds: int = 2) -> bytes` – szyfruje 1 blok 8-bajtowy (64-bitowy) w sieci Feistela (domyślnie 2 rundy).
	- `D_k(block: bytes, key: bytes, rounds: int = 2) -> bytes` – deszyfruje 1 blok 8-bajtowy (odwrócona kolejność podkluczy).

3. **Parametryzacja liczby rund, tak aby `E_k` i `D_k` mogły używać kilku rund DESa.** Należy zaimplementować:
	- obsługę parametru `rounds` (np. `2, 4, 8, 16`, zakres `1–16`) w `generate_subkeys`, `E_k` oraz `D_k` z walidacją wartości.

4. **Testy poprawności: `D_k(E_k(x)) = x` dla wielu losowych bloków i kluczy.**
	- Należy utworzyć testy sprawdzające `D_k(E_k(x, key, rounds), key, rounds) == x` dla losowych bloków, kluczy oraz różnych wartości `rounds`.

5. **Udostępnienie pozostałym grupom interfejsu `E_k(block, key, rounds)` i `D_k(block, key, rounds)`.**
	- Należy udostępnić pozostałym grupom funkcje `E_k(block, key, rounds)` i `D_k(block, key, rounds)` w formacie `bytes`.

6. **DODATKOWO:**
	- Wersja 16-rundowa i porównanie bit po bicie ze standardową biblioteką (np. `pycryptodome`) na znanych wektorach testowych DES.

####
	Wszystkie tablice (`IP`, `FP`, `E`, `S1`–`S8`, `P`, `PC1`, `PC2`) muszą być standardowe z DES.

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
	- `bits_to_bytes(bits: list[int]) -> bytes` – konwertuje listę bitów na bajty/	tekst.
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

#### **GRUPA 3** (Szyfrowanie obrazów i analiza)
1. **Wczytanie obrazu (BMP lub PNG), pozostawienie nagłówka jawnego, zaszyfrowanie danych pikseli i zapis wyniku jako obrazu.** Należy zaimplementować funkcje:
	- `split_bmp_header(raw_bytes: bytes) -> tuple[bytes, bytes]` – oddziela nagłówek obrazu od danych pikseli *(do wczytywania i zapisu obrazów, można użyć biblioteki np. `Pillow`)*.
	- `encrypt_image(in_path: str, out_path: str, mode: str, key: bytes, iv: bytes, rounds: int = 2)` – szyfruje dane pikseli wybranym trybem i zapisuje obraz z jawnym nagłówkiem.

2. **Deszyfrowanie obrazu i sprawdzenie zgodności z oryginałem.** Należy zaimplementować funkcje:
	- `decrypt_image(in_path: str, out_path: str, mode: str, key: bytes, iv: bytes, rounds: int = 2)` – deszyfruje dane pikseli i zapisuje obraz z jawnym nagłówkiem.
	- `check_image_match(orig_path: str, dec_path: str) -> bool` – sprawdza zgodność odszyfrowanego obrazu z oryginałem.

3. **Implementacja trybu ECB oraz wybór trybu (`ECB`, `CBC`, `CFB`) przez użytkownika.** Należy zaimplementować funkcje:
	- `encrypt_ecb(data: bytes, key: bytes, rounds: int = 2) -> bytes` – dodaje padding i szyfruje każdy blok osobno.
	- `decrypt_ecb(ciphertext: bytes, key: bytes, rounds: int = 2) -> bytes` – deszyfruje każdy blok osobno i usuwa padding.
	- `main_menu()` – interfejs w konsoli (wybór trybu `ECB` / `CBC` / `CFB`, podanie lub wylosowanie klucza i `IV`, wybór liczby rund).

4. **Możliwość wylosowania klucza i `IV`.** Należy zaimplementować funkcje:
	- `generate_random_key() -> bytes` – losuje 8-bajtowy klucz (np. przez `random` lub `secrets`).
	- `generate_random_iv() -> bytes` – losuje 8-bajtowy wektor `IV`.

5. **Porównanie trybów ECB, CBC i CFB na tym samym obrazie wraz z histogramami pikseli przed i po szyfrowaniu.** Należy zaimplementować:
	- `compare_modes_on_image(...)` – szyfrowanie trybami `ECB`, `CBC` i `CFB` na tym samym obrazie i porównanie wyników.
	- `plot_histogram(pixel_bytes: bytes, title: str, out_path: str)` – generowanie histogramów pikseli przed i po szyfrowaniu dla każdego trybu (np. w `matplotlib`).

6. **Pomiar czasu szyfrowania i deszyfrowania w każdym trybie; zestawienia tabelaryczne i wnioski.** Należy zaimplementować:
	- `measure_time(...) -> float` – pomiar czasu szyfrowania i deszyfrowania w każdym trybie (np. przez `time.perf_counter()`).
	- Zestawienie czasów w tabeli oraz wnioski.

7. **DODATKOWO:**
	- Propagacja błędu: `flip_one_bit(data: bytes, byte_idx: int, bit_idx: int) -> bytes` – zmiana 1 bitu szyfrogramu i sprawdzenie uszkodzonych bloków po deszyfrowaniu (dla ECB, CBC, CFB).
	- Wpływ liczby rund (`2, 4, 8, 16`) na wygląd zaszyfrowanego obrazu i histogramy.

####
	`CBC` i `CFB` należy zaimportować z modułu Grupy 2, a `ECB` napisać w takim samym stylu.

---

#### **GRUPA 5** (Realizacja z wykorzystaniem GenAI)
1. **Realizacja całego zakresu Grup 1–3 (rdzeń DES, tryby i pliki, obrazy) przy wykorzystaniu narzędzi GenAI:**
	- Wygenerowanie pełnego rozwiązania według powyższych wymagań przy użyciu narzędzi GenAI.

2. **Testowanie różnych modeli GenAI oraz dokumentowanie procesu:**
	- Porównanie użytych modeli AI, zebranie promptów, opisu formatu odpowiedzi, sposobu weryfikacji wyników oraz listy błędów wymagających ręcznych poprawek.

3. **Przekazanie gotowego rozwiązania Grupie 4:**
	- Dostarczenie kodu wraz z dokumentacją procesu w celu porównania z Grupami 1–3.

4. **DODATKOWO:**
	- Wskazanie najlepszego modelu dla każdego typu zadania, analiza liczby błędów wymagających poprawek, zebranie najciekawszych promptów oraz rekomendacje.

####
	Rozwiązanie należy przetestować na tych samych danych testowych co Grupy 1–3.

---

#### **HARMONOGRAM**:
- **Grupa 1** 
	- *6.12 do godz. 20* (wymagania podstawowe)
	- *13.12 do godz. 20* (wymaganie dodatkowe)

- **Grupa 2** 
	- *10.12 do godz. 14* (wymagania podstawowe - przy czym dwa pierwsze punkty mogą być zrobione niezależnie)
	- *13.12 do godz. 20* (wymaganie dodatkowe)

- **Grupa 3** 
	- *10.12 do godz. 14* (wymagania podstawowe - 4 pierwsze punkty mogą być zrobione niezależnie)
	- *13.12 do godz. 20* (dwa ostatnie wymagania podstawowe + wymaganie dodatkowe)

*Zadania na pierwsze deadliny są **OBOWIĄZKOWE**, w razie problemów z resztą zadań, należy zgłosić się do grupy koordynującej*

#### jeśli macie coś odpuścić lub wiecie, że nie dacie rady czasowo prosimy o PILNY kontakt

- **Grupa 5** 
	- 10.12 do godz. 14 (wszystkie wymagania)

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