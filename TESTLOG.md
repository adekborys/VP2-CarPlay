# Dziennik testów
## 2026-12-29 — P01

Baza `c1c5813503ce0e306a3307f8f147a4e4cc8dfdbc`, narzędzia z commitu P01. Windows x64, PowerShell 5.1, Python 3.12.10, csc 8.00.50727.9149, Zig 0.13.0, FFmpeg 7.1. Pakiet 13.00.80.01 tylko dla H1/H2. [SHA źródeł, polecenia i wyniki w §1 i §7](research/P01-results.md). Inwentarz lokalny w `local/p01/inventory.json`, pozostałe wyniki z konsoli. Brak wcześniejszej bazy regresji i prób na radiu.

| ID | Czynność i oczekiwanie | Wynik |
|---|---|---|
| P01-H1 | Odczyt ZIP, CRC, struktury FRG/PE/XIP i powiązanie importów z eksportami | PASS, 50 FRG, 364 PE, 221 modułów, 7 kontroli OK. Osobna luka w symbolach notify.dll |
| P01-H2 | Kompilacja obu źródeł C# Enhance z docelowymi referencjami bez instalacji | PASS, 11 referencji, 40 960 B, exit 0 po poprawieniu ścieżek CS1504 |
| P01-H3 | NBT, zgodność konwersji NAL i granic bufora | PASS, 20 000/20 000 zgodnych, ALL OK |
| P01-H4 | NBT, bplist, poprawny odczyt Unicode i odrzucenie wadliwych danych | PASS, 10/10 |
| P01-H5 | CIC, dekodowanie pojedynczego IDR 800×480 i porównanie z FFmpeg | PASS, zgodne 576 000 B NV12 |
| P01-HW | Uruchomienie na VP2, adapter, obraz, dotyk, audio i sesja iPhone | BLOCKED, bez testów sprzętowych i zgody na uruchomienie |

Każdy wpis: data, ID, commit, środowisko, firmware, kroki, oczekiwany wynik, rzeczywisty wynik, PASS/FAIL/BLOCKED, logi, regresje. Nie oznaczać testu jako PASS bez wykonania.
