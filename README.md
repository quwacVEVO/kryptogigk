## **SZYFROWANIE BLOKOWE DES**
###### Poniżej znajduje się podział zadań. Jest to sprecyzowany podział wg tego zaproponowanego (zadania.pdf). Jest to sugestia wykonania zadań, tak aby były one spójne we wszystkich grupach. W przypadku nieścisłości lub pytań prosimy o kontakt.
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

#### **HARMONOGRAM**:
- **Grupa 3** 
	- *10.12 do godz. 14* (wymagania podstawowe - 4 pierwsze punkty mogą być zrobione niezależnie)
	- *13.12 do godz. 20* (dwa ostatnie wymagania podstawowe + wymaganie dodatkowe)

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