# Raport analizy DES

Obraz: `results\sample.png`

Entropia danych wejściowych: **2.7028 bit/bajt**

| Tryb | Szyfrowanie [s] | Deszyfrowanie [s] | KB/s | Entropia szyfrogramu | Uszkodzone bloki | Uszkodzone piksele |
|---|---:|---:|---:|---:|---:|---:|
| ECB | 14.084640 | 14.181445 | 34.08 | 6.0620 | 1 | 3 |
| CBC | 14.761234 | 14.760986 | 32.52 | 7.9996 | 2 | 4 |
| CFB | 15.495906 | 18.351004 | 30.98 | 7.9996 | 2 | 5 |

## Wpływ liczby rund

| Tryb | Rundy | Entropia |
|---|---:|---:|
| ECB | 2 | 6.0817 |
| CBC | 2 | 7.9996 |
| ECB | 4 | 6.0742 |
| CBC | 4 | 7.9996 |
| ECB | 8 | 6.1614 |
| CBC | 8 | 7.9996 |
| ECB | 16 | 6.0620 |
| CBC | 16 | 7.9997 |