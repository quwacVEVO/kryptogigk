# Mikro raport – Grupa 5 (realizacja Grup 1–3 z GenAI)

Kryptologia, lab 6: DES i tryby szyfrowania blokowego
Model: Claude Opus 5.5 (Claude Code, agent z dostępem do terminala). Python 3.7, numpy, Pillow, matplotlib.

## 1. Czas pracy

| Etap | Od–do | Czas |
|---|---|---|
| Przeczytanie zadań i prezentacji (21 slajdów) | 21:22:00 – 21:23:30 | ~1,5 min |
| Grupa 1: `des_core.py` + pierwszy test na wektorze DES | 21:23:30 – 21:24:20 | ~1 min |
| Grupa 2 + Grupa 3 + testy (`modes.py`, `image_crypto.py`, `test_all.py`) | 21:24:20 – 21:27:20 | ~3 min |
| Testy, poprawki, analiza obrazu, test CLI | 21:27:20 – 21:29:10 | ~2 min |
| Raport | 21:29:10 – ~21:31 | ~2 min |
| **Razem** | | **ok. 9–10 minut** |

## 2. Poprawki (łącznie 4, żadna w samym DES)

| # | Gdzie | Problem | Jak wykryty | Poprawka |
|---|---|---|---|---|
| 1 | `image_crypto.make_test_image` | marginesy obrazu testowego na sztywno (20 px) – dla małego obrazu 64×48 Pillow rzucał `ValueError` | test jednostkowy (1. uruchomienie) | marginesy proporcjonalne do rozmiaru |
| 2 | `image_crypto.load_image` + testy | niezamknięte uchwyty plików (`ResourceWarning`, na Windows mogą blokować plik) | ostrzeżenia w testach | `with Image.open(...)`, funkcje pomocnicze w testach |
| 3 | rysunek `propagacja_bledu.png` | uszkodzony blok wypadał przy krawędzi obrazu, rysunek nieczytelny | oględziny wykresu | inny blok + kadr wyśrodkowany na uszkodzeniu |
| 4 | `image_crypto.avalanche` | losowe 64-bitowe liczby miały zawsze zerowe bity 31–32 | przegląd kodu przed uruchomieniem | `rng.bytes(8)` |

Rdzeń DES (Grupa 1) i tryby (Grupa 2) przeszły wszystkie testy za pierwszym razem, łącznie z 9 znanymi wektorami testowymi DES.

**Błędy znalezione w prezentacji** (warto zgłosić prowadzącemu):
* slajd 10 (CFB): deszyfrowanie zapisano jako `X1 = D_k(IV) ⊕ Y1`. Poprawnie jest `X_i = E_k(Y_{i-1}) ⊕ Y_i`: CFB w obie strony używa **E_k**. Test `test_cfb_decryption_with_Dk_would_fail` pokazuje, że z D_k odszyfrowanie nie działa.
* slajd 18, S5 wiersz 0: jest `2 14 4 …`, powinno być `2 12 4 …` (14 występuje w wierszu dwa razy).
* slajd 19, S7 wiersz 3: jest `… 1 4 0 7 …`, powinno być `… 1 4 10 7 …` (0 występuje dwa razy).
  Wykrywa to test `test_sboxes_are_row_permutations`. Każdy wiersz S-boxa musi być permutacją 0..15.

## 3. Co zrobiono – zagadnienia z kartki

### Grupa 1 – rdzeń szyfru (`des_core.py`)
- [x] permutacje IP i FP (FP sprawdzona jako odwrotność IP)
- [x] rozszerzenie E, S-boxy S1–S8, permutacja P
- [x] harmonogram podkluczy (PC-1, przesunięcia, PC-2); K1 i K16 zgodne ze znanym przykładem
- [x] E_k i D_k w sieci Feistela dla bloku 64-bit, **domyślnie 2 rundy DES**
- [x] parametr liczby rund `rounds` od 1 do 16
- [x] testy `D_k(E_k(x)) = x`: 2400 losowych par blok/klucz dla rund 1, 2, 3, 4, 5, 8, 12 i 16
- [x] interfejs `E_k(block, key, rounds)` / `D_k(block, key, rounds)` (bytes(8) albo int)
- [x] **dodatkowo:** wersja 16-rundowa zgodna bit w bit z 9 znanymi wektorami DES i z iteracyjnym testem Rivesta (1985)
- [~] porównanie z biblioteką (pycryptodome): test jest gotowy, ale pomija się, bo biblioteka nie jest zainstalowana. Zamiast niej użyłem wektorów testowych. Żeby go włączyć: `pip install pycryptodome`.
- [x] przykład ze slajdów 14–21 (jedna runda: E, XOR z K, S-boxy, P, R1) odtworzony krok po kroku w teście
- [x] atrapa E/D (XOR z kluczem) z punktu 2 planu prac, użyta w teście integracyjnym

### Grupa 2 – tryby, pliki, padding (`modes.py`)
- [x] wczytanie pliku i klucza (plik z 16 cyframi hex) oraz generowanie klucza z bitami nieparzystości DES
- [x] zamiana tekstu na bity: metoda ze slajdów 11–12 (usunięcie polskich znaków, 7 bitów i bit parzystości; „Adaś1” daje dokładnie ciąg ze slajdu) oraz zwykła zamiana bajtów na bity
- [x] podział na bloki 64-bit z paddingiem: bitowy (1000…, domyślny), PKCS#7 i zerowy (ze slajdu 2)
- [x] tryby CBC i CFB z IV (oraz ECB)
- [x] złączenie bloków, usunięcie paddingu, zapis do pliku; deszyfrowanie analogicznie
- [x] **dodatkowo:** obsługa błędów bez zawieszania programu (komunikat `BLAD: …`, bez tracebacku):
  brak pliku, zły format klucza, **zły klucz** (wartość kontrolna KCV w nagłówku pliku, a w trybie tekstowym także bity parzystości), **uszkodzony padding**, obcięty lub obcy plik
- [x] **dodatkowo:** testy plików o długościach 0, 1, 7, 8, 9, 100 i 4097 B oraz danych o 12 długościach od 0 do 1000 B we wszystkich trybach

### Grupa 3 – obrazy (`image_crypto.py`)
- [x] BMP: nagłówek (bfOffBits) zostaje jawny, szyfrowane są tylko piksele, zapis jako BMP. PNG: piksele przez Pillow
- [x] deszyfrowanie i sprawdzenie zgodności z oryginałem (bajt w bajt)
- [x] tryb ECB i wybór trybu ECB/CBC/CFB (`--mode`)
- [x] losowanie klucza i IV (`--key random`, `--iv random`)
- [x] porównanie trybów na tym samym obrazie z histogramami: `results/porownanie_trybow.png`
- [x] pomiar czasu szyfrowania i deszyfrowania dla każdego trybu z tabelą (`results/WYNIKI.md`, `timing.csv`)
- [x] **dodatkowo:** propagacja błędu po zmianie 1 bitu szyfrogramu: `results/propagacja_bledu.png`
- [x] **dodatkowo:** wpływ liczby rund (2, 4, 8, 16) na obraz i histogram oraz efekt lawinowy: `results/wplyw_rund.png`

## 4. Najważniejsze wyniki i wnioski (obraz 256×256, 24 576 bloków, DES-16)

| Tryb | Szyfr. [s] | Deszyfr. [s] | Entropia [bit/B] | Wygląd |
|---|---|---|---|---|
| ECB | 0,52 | 0,51 | 5,70 | kształty wyraźnie widoczne |
| CBC | 0,62 | 0,70 | 8,00 | szum |
| CFB | 0,64 | 0,61 | 8,00 | szum |

(oryginał: entropia 2,50). Czasy z jednego uruchomienia; na innym komputerze będą inne.

* **ECB nie ukrywa struktury.** Te same bloki dają ten sam szyfrogram, więc kontury figur są widoczne przy każdej liczbie rund. Histogram ECB ma wyraźne piki, a CBC i CFB mają histogram płaski (χ² ≈ 220–250, czyli jak dla danych losowych).
* **Czas:** ECB jest najszybszy. CBC i CFB są o ok. 20% wolniejsze przez XOR-y i łańcuchowanie w czystym Pythonie. Szybkość implementacji to ok. 48 tys. bloków/s, bo permutacje i S-boxy są stablicowane z tablic standardu.
* **Propagacja błędu po zmianie 1 bitu:** w ECB psuje się 1 blok. W CBC psuje się cały bieżący blok i 1 bit w następnym. W CFB psuje się 1 bit w bieżącym bloku i cały następny. Zgadza się to z teorią i jest sprawdzane w testach.
* **Rundy:** efekt lawinowy (ile z 64 bitów szyfrogramu zmienia się po zmianie 1 bitu tekstu jawnego) wynosi 10,5 dla 2 rund, ok. 30 dla 4 rund i ok. 32 dla 8 i 16 rund. Przy 2 rundach DES jest więc słaby, choć obraz i histogram tego nie pokazują: CBC wygląda losowo już przy 2 rundach, a ECB ujawnia strukturę przy każdej liczbie rund. Wniosek: o bezpieczeństwie tego, jak wygląda obraz, decyduje głównie tryb pracy, a liczba rund decyduje o odporności na kryptoanalizę.

## 5. Jak samemu sprawdzić, że działa

W folderze z plikami:

```powershell
python -m unittest -v test_all
```
Uruchamia 39 testów wszystkich grup; oczekiwany wynik to `OK (skipped=1)`.

```powershell
python des_core.py
```
Szyfruje wektor 0123456789ABCDEF kluczem 133457799BBCDFF1; wynik powinien być 85E813540F0AB405.

Szyfrowanie pliku:
```powershell
python modes.py genkey klucz.txt
```
```powershell
python modes.py encrypt demo.txt demo.enc --key klucz.txt --mode cbc --rounds 16
```
```powershell
python modes.py decrypt demo.enc wynik.txt --key klucz.txt
```
Odszyfrowanie z innym kluczem albo z uszkodzonym plikiem kończy się komunikatem `BLAD: …`.

Obrazy (generowanie obrazu testowego, szyfrowanie, pełna analiza):
```powershell
python image_crypto.py maketest obraz_testowy.bmp
```
```powershell
python image_crypto.py encrypt obraz_testowy.bmp zaszyfrowany.bmp --mode ecb --key random --rounds 16
```
```powershell
python image_crypto.py analyze obraz_testowy.bmp --outdir results
```
Działa też z własnym obrazem BMP lub PNG. Wyniki trafiają do `results/WYNIKI.md` i plików `.png`.

## 6. Ocena pracy z AI (dla Grupy 4)

* **Łatwe dla AI:** tablice DES, sieć Feistela, tryby, CLI, wykresy. Kod był poprawny od pierwszej wersji.
* **Gdzie potrzebna jest kontrola człowieka:** AI przepisuje tablice z pamięci, a nie ze slajdów. Gdyby przepisało je ze slajdów, wprowadziłoby 2 błędy S-boxów i błąd w CFB. Dlatego kluczowe są testy na **niezależnych** wektorach (znane wektory DES, test Rivesta, sprawdzenie, czy każdy wiersz S-boxa jest permutacją), a nie tylko test `D(E(x)) = x`. Ten test przejdzie także dla błędnego S-boxa.
* **Rekomendacje dla promptów:** wymagaj od AI testów na znanych wektorach i przykładu krok po kroku ze slajdów, zapisu czasu i listy poprawek. Każ też porównać tablice ze slajdów ze standardem FIPS 46-3.
* **Czego nie zrobiono:** nie porównano z biblioteką na żywo (brak pycryptodome, test jest gotowy). Nie testowano innych modeli GenAI. Całość wykonał jeden model, więc wybór najlepszego modelu dla każdego typu zadania pozostaje do zrobienia przez zespół.
