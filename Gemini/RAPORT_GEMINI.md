# Dokumentacja procesu i wyników — Grupa 5 (implementacja w Gemini)

## 1. Informacje ogólne
- **Narzędzie GenAI:** Gemini Plus (wersja darmowa studencka)
- **Zrealizowany zakres:** 100% wymagań podstawowych oraz dodatkowych Grup 1, 2 i 3 (`des_core.py`, `modes.py`, `image_analysis.py`, `run_tests.py`).
- **Stos technologiczny:** Python 3.14, biblioteki standardowe (`secrets`, `time`, `os`, `tempfile`) oraz `matplotlib` (histogramy) i `pycryptodome` (weryfikacja referencyjna 16-rundowego DES).

---

## 2. Przebieg współpracy z modelem i zestawienie promptów

Proces generowania rozwiązania przebiegał iteracyjnie w 4 krokach:

| Etap | Treść / cel promptu | Format odpowiedzi modelu | Rezultat |
| :--- | :--- | :--- | :--- |
| **1. Analiza specyfikacji** | Przekazanie instrukcji (`instrukcja_lab_6.pdf`, `zadania.pdf`) oraz slajdów wykładowych z prośbą o wyodrębnienie wymagań i interfejsów międzygrupowych. | Ustrukturyzowana lista wymagań dla G1–G3 i G5 oraz identyfikacja nieścisłości w materiałach. | Ustalono wspólny interfejs (`bytes` 8 B, bitowa reprezentacja Big-Endian `list[int]`, indeksowanie tablic `idx - 1`). |
| **2. Weryfikacja repozytorium** | Przekazanie zawartości gałęzi `zad6` oraz `zad6-gr1..gr5` z GitHuba w celu dopasowania struktury katalogów i próbek testowych. | Analiza konwencji nazw katalogów (`zad6/`) oraz zasad izolacji kodu Grupy 5. | Potwierdzono konieczność zachowania pełnej niezależności kodu G5 przy wykorzystaniu wspólnych plików testowych. |
| **3. Generowanie kodu (G1–G3)** | Polecenie wygenerowania kompletnego, modułowego kodu w Pythonie realizującego rdzeń DES, tryby `ECB`/`CBC`/`CFB`, padding PKCS#7, obsługę BMP, histogramy, pomiary czasu i propagację błędu. | 4 kompletne pliki źródłowe `.py` z typowaniem, walidacją danych wejściowych i dokumentacją docstring. | Kod gotowy do uruchomienia bez konieczności ręcznej ingerencji w logikę kryptograficzną. |
| **4. Automatyzacja testów i pakietowanie** | Dostosowanie skryptu `run_tests.py` do pracy jako samowystarczalna paczka `.zip` oraz zapisu wyników do pliku raportowego. | Zaktualizowany `run_tests.py`, `requirements.txt` oraz szablon dokumentacji. | Pełna automatyzacja testów i generowania wykresów jednym poleceniem (`py run_tests.py`). |

---

## 3. Weryfikacja poprawności i analiza błędów

- **Liczba błędów w kodzie wygenerowanym przez Gemini wymagających ręcznych poprawek:** **0**.
- **Metody weryfikacji kodu:**
  1. **Testy wektorowe i referencyjne:** 16-rundowy DES (`E_k` i `D_k`) porównano bit-po-bicie z biblioteką `pycryptodome` oraz oficjalnym wektorem testowym NIST FIPS 46-3 (`key = 0x133457799BBCDFF1`, `pt = 0x0123456789ABCDEF` $\rightarrow$ `ct = 0x85E813540F0AB405`).
  2. **Testy odwracalności sieci Feistela:** sprawdzono warunek $D_k(E_k(x, k, r), k, r) = x$ dla losowych bloków i kluczy przy liczbie rund $r \in \{1, 2, 4, 8, 16\}$.
  3. **Testy przypadków brzegowych i obsługi błędów:** zweryfikowano poprawność paddingu PKCS#7 dla plików o długościach `0 B, 1 B, 7 B, 8 B, 9 B, 64 B, 1025 B` oraz zgłaszanie kontrolowanych wyjątków przy próbie deszyfrowania błędnym kluczem lub z uszkodzonym paddingiem.
  4. **Testy na danych repozytorium:** wszystkie pliki `text_samples/sample_1..4.txt` oraz obrazy `bmp_samples/bmp_sample_0..1.bmp` zostały zaszyfrowane i odszyfrowane z zachowaniem 100% zgodności binarnej (`True`).
- **Wykryty błąd merytoryczny w materiałach wykładowych:**
  - Na slajdzie **10/21** prezentacji wykładowej wzór na deszyfrowanie w trybie CFB zapisano błędnie jako $X_i = D_k(Y_{i-1}) \oplus Y_i$. W standardzie CFB (przy szyfrowaniu $Y_i = E_k(Y_{i-1}) \oplus X_i$) strumień klucza odtwarza się za pomocą funkcji **szyfrującej** $E_k(Y_{i-1})$, a nie $D_k$. W module `modes.py` zastosowano poprawny wzór $X_i = E_k(Y_{i-1}) \oplus Y_i$.

---

## 4. Wyniki eksperymentów i wnioski

### A. Pomiary czasu szyfrowania i deszyfrowania obrazów BMP (2 rundy)

| Obraz testowy | Tryb | Czas szyfrowania [s] | Czas deszyfrowania [s] | Zgodność binarna 1:1 |
| :--- | :---: | :---: | :---: | :---: |
| `bmp_sample_0.bmp` | **ECB** | `0.342686` | `0.442839` | `True` |
| `bmp_sample_0.bmp` | **CBC** | `0.322401` | `0.352973` | `True` |
| `bmp_sample_0.bmp` | **CFB** | `0.331280` | `0.337754` | `True` |
| `bmp_sample_1.bmp` | **ECB** | `5.234147` | `5.145165` | `True` |
| `bmp_sample_1.bmp` | **CBC** | `5.389451` | `5.814033` | `True` |
| `bmp_sample_1.bmp` | **CFB** | `5.502448` | `5.454671` | `True` |

**Wnioski wydajnościowe:**
- Czas wykonania rośnie liniowo wprost proporcjonalnie do rozmiaru danych pikseli (liczby 8-bajtowych bloków).
- Różnice czasowe między trybami `ECB`, `CBC` i `CFB` są minimalne (poniżej kilku procent), ponieważ koszt dodatkowej operacji XOR między blokami jest pomijalny względem operacji bitowych wewnątrz rund sieci Feistela realizowanych w czystym Pythonie.

### B. Analiza wizualna obrazów, histogramów oraz wpływu liczby rund (2, 4, 8, 16)
- **Tryb ECB:** każdy 8-bajtowy blok pikseli szyfrowany jest niezależnie tym samym kluczem. Na jednolitych obszarach obrazu (tło, sierść) powtarzające się bloki dają identyczne bloki szyfrogramu — na obrazie wynikowym widoczne są wyraźne kontury obiektów, a na histogramie występują wysokie piki. Zwiększenie liczby rund z 2 do 16 nie eliminuje tej podatności, ponieważ deterministyczne odwzorowanie $X_i \mapsto Y_i$ pozostaje zachowane.
- **Tryby CBC i CFB:** zastosowanie wektora inicjalizacyjnego `IV` oraz sprzężenia z poprzednim blokiem szyfrogramu całkowicie zaciera strukturę przestrzenną obrazu. Już dla 2 rund obraz wynikowy przypomina jednorodny szum, a jego histogram przyjmuje postać płaskiego rozkładu jednostajnego na całym przedziale wartości bajtów `0–255`.

### C. Analiza propagacji błędu 1 bitu w szyfrogramie
Przekłamanie pojedynczego bitu w 2. bloku szyfrogramu ($Y_2$) spowodowało następującą liczbę uszkodzonych 8-bajtowych bloków tekstu jawnego po deszyfrowaniu:

| Tryb pracy | Liczba uszkodzonych bloków | Mechanizm propagacji |
| :--- | :---: | :--- |
| **ECB** | **1 blok** ($X_2$) | Błąd niszczy wyłącznie blok $X_2 = D_k(Y_2)$ (efekt lawinowy wewnątrz jednego bloku); pozostałe bloki są nienaruszone. |
| **CBC** | **2 bloki** ($X_2, X_3$) | Blok $X_2 = D_k(Y_2) \oplus Y_1$ ulega całkowitemu zniszczeniu, a w bloku $X_3 = D_k(Y_3) \oplus Y_2$ przekłamany zostaje dokładnie 1 odpowiadający bit. |
| **CFB** | **2 bloki** ($X_2, X_3$) | W bloku $X_2 = E_k(Y_1) \oplus Y_2$ zmieniony zostaje 1 bit na tej samej pozycji, natomiast kolejny blok $X_3 = E_k(Y_2) \oplus Y_3$ ulega całkowitemu zniekształceniu przez wejście błędnego $Y_2$ do funkcji $E_k$. |

---

## 5. Rejestracja czasu pracy (roboczogodziny)

| Zadanie | Czas [h] |
| :--- | :---: |
| Analiza specyfikacji zadania, prezentacji oraz struktury repozytorium GitHub | `0.5` |
| Przygotowanie promptów i wygenerowanie kodu modułów G1–G3 w Gemini | `0.5` |
| Konfiguracja środowiska, uruchomienie testów na próbkach, weryfikacja wykresów i opracowanie raportu | `0.5` |
| **SUMA** | **`1.5`** |