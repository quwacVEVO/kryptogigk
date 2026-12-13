# Wyniki analizy (Grupa 3)

Obraz: `obraz_testowy.bmp` (BMP, 196608 bajtow pikseli = 24576 blokow 64-bit)
Klucz: `2FF7AD8C074AD025`, IV: `2A55FF3334E43B95`, rundy: 16, powtorzen pomiaru: 3 (bierzemy minimum)

## Czas szyfrowania i deszyfrowania

| Tryb | Szyfrowanie [s] | Deszyfrowanie [s] | Szyfr. [KB/s] | Deszyfr. [KB/s] | Odszyfrowany == oryginal |
|---|---|---|---|---|---|
| ECB | 0.537 | 0.522 | 357.7 | 367.5 | True |
| CBC | 0.597 | 0.655 | 321.6 | 293.0 | True |
| CFB | 0.633 | 0.609 | 303.3 | 315.4 | True |

## Statystyki bajtow pikseli

| Obraz | Entropia [bit/bajt] (max 8) | Chi^2 wzgledem rozkladu jednostajnego (255 st. swobody, ~255 = losowe) |
|---|---|---|
| Oryginal | 2.496 | 14770807 |
| ECB | 5.677 | 1656200 |
| CBC | 7.999 | 271 |
| CFB | 7.999 | 264 |

## Propagacja bledu

Zmieniono 1 bit w bajcie 59035 szyfrogramu (blok nr 7379).

| Tryb | Uszkodzone bloki (nr: liczba blednych bitow) | Liczba uszkodzonych blokow |
|---|---|---|
| ECB | 7379: 32 | 1 |
| CBC | 7379: 34, 7380: 1 | 2 |
| CFB | 7379: 1, 7380: 37 | 2 |

## Wplyw liczby rund (2, 4, 8, 16)

| Rundy | Efekt lawinowy (sr. zmienionych bitow z 64 przy zmianie 1 bitu) | Entropia ECB | Chi^2 ECB | Entropia CBC | Chi^2 CBC |
|---|---|---|---|---|---|
| 2 | 10.51 | 5.553 | 1773034 | 7.999 | 235 |
| 4 | 30.14 | 5.624 | 1683172 | 7.999 | 266 |
| 8 | 32.14 | 5.596 | 1718699 | 7.999 | 297 |
| 16 | 31.65 | 5.677 | 1656200 | 7.999 | 271 |

Pliki: `porownanie_trybow.png`, `propagacja_bledu.png`, `wplyw_rund.png`, `enc_*`, `dec_*`, `propagacja_*`, `rundy_*`, `timing.csv`.
