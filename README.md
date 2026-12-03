## **SZYFROWANIE BLOKOWE DES**
###### Poniżej znajduje się podział zadań. Jest to sprecyzowany podział wg tego zaproponowanego (zadania.pdf). Jest to sugestia wykonania zadań, tak aby były one spójne we wszystkich grupach. W przypadku nieścisłości lub pytań prosimy o kontakt.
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

#### **HARMONOGRAM**:
- **Grupa 1** 
	- *6.12 do godz. 20* (wymagania podstawowe)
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