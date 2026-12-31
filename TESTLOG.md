# Dziennik testów
## 2026-12-31 — P05D-B

- **Analiza statyczna i kompilacja.** Baza `ccc5d7d`, Windows x64, cel VP2 13.00.80.01. Odczytano importy i wybrane gałęzie trzech modułów, identyfikatory powiadomień oraz wpis restartu SWL. Zbudowano profil VP2_FIRST_RUN. PE32 0x1c2 CE 6.0, 7 168 B, 18 importów CoreDLL. Odczytano listę pięciu plików ZIP i manifest z obiema zgodami wyłączonymi. [Polecenia i sumy](research/P05D-B-results.md#odtworzenie-bez-testów).
- **Testy hosta, regresje i ARM926 — niewykonane.** Nie uruchamiano programów wynikowych. 36/36 dotyczy P05D-A. Brak nowych logów wykonania.
- **CE, stół i samochód — HOLD.** Oczekiwane są pojedyncze okno, EXIT, koniec procesu i powrót menu. Brak pomiaru, potwierdzonego startu i odzyskania. Nie podłączano sprzętu.

## 2026-12-31 — P05D-A

- **Analiza statyczna.** Baza `5a46ab7`, VP2 13.00.80.01. Po poprawieniu ścieżki importu osadzonego Pythona porównano trzy moduły z Enhance oraz profile pamięci USB i NAND. [Polecenia, SHA i środowisko](research/P05D-A-results.md#wyniki-i-odtworzenie).
- **Windows PASS.** VP2Apple odtworzony bajt w bajt. Oryginalny i ponownie zbudowany VP2ServicesP05C mają IL-only i 4 referencje CF 3.5. P02Host z danymi sztucznymi sprawdził 6 geometrii i 11 stron. VP2Diag.exe 16 896 B, PE 0x1c2 CE 6.0, 32 importy CoreDLL. ZIP HOLD sprawdzony z manifestem i SHA-256.
- **ARM926 PASS 36/36.** Wykonano kod VP2Diag.exe z symulowanymi API CE. EXIT, utrata fokusu, dezaktywacja, zegar 60 s z zawinięciem, błędy okna i pamięci, UNKNOWN, zgoda i anulowanie, odmowa dla NAND, zmiana lub odłączenie woluminu i błędy zapisu. Sprawdzono zwroty i liczbę operacji, w tym brak ponowienia.
- **Sprzęt BLOCKED.** Brak uruchomienia na CE i VP2 oraz zapisu na fizyczny nośnik. Bez pomiaru HMI, odzyskiwania i zwolnienia portu. Nie powtarzano WinUSB.

## 2026-12-31 — P05C i uzupełnienie P05A

- **Sprzęt OEM, relacja właściciela.** Citroën Jumper 2017, Continental Uconnect VP2 z TomTom, **13.00.80.01**, iPhone 15 Pro Max USB-C, iOS **27.2.1**. Właściciel potwierdził rozpoznanie jako iPod przez oryginalny port USB, muzykę, okładkę, wykonawcę, tytuł, czas odtwarzania, zmianę utworów z kierownicy, sterowanie z radia i słyszalne komunikaty Google Maps. Analogiczne funkcje działają przez Bluetooth. Obserwacje nie identyfikują protokołu iAP, aktywnej konfiguracji VP2, CDC-NCM ani uwierzytelniania CarPlay.
- **PC, relacja właściciela, BLOKADA.** Windows, iPhone 15 Pro Max USB-C z iOS 27.2.1. Właściciel potwierdził wykrycie `05AC:12A8`, cztery konfiguracje, aktywną 4, WinUSB na MI_01, GUID `664be590-54bd-4964-8a8c-6cd1314f6dc2`, Apple Ethernet na Netaapl, Composite na usbccgp i INF Apple `oem16.inf`. `CreateFileW` zwróciło Win32 **50** zarówno wyłącznie (0), jak i ze współdzieleniem (3). Właściciel lokalnie zmienił 0 → 3 w `tools/P05A.cs` i zachował `tools/P05A.cs.bak`. Nie potwierdzono aktywnych filtrów Apple ani przyczyny błędu. **MODE4 nie wysłano**. Brak wyniku po zmianie trybu. Linux Live odłożony.
- **Analiza statyczna.** [P05C](research/P05C-results.md) wiąże wywołania ARM z importami, rozgałęzieniami, szablonami lingo 4, ICI i waveOut. W pierwszym odczycie XIP skorygowano przeliczenie RVA nazw importów. Bez wykonania OEM.
- **Kompilacja na Windows.** VP2ServicesP05C.exe 15 360 B, VP2Apple.exe 14 336 B. W pierwszym linkowaniu skoki Thumb prowadziły bezpośrednio do stubów ARM. Po oznaczeniu funkcji w asemblerze ponowna kompilacja i inspekcja wykazały przejścia stanów. [Polecenia i SHA](research/P05C-results.md#odtworzenie).
- **Bez wykonania programów P05C.** Nie uruchamiano testów hosta, emulatora ani diagnostyki Windows i CE. Brak próby zapisu na pendrive, rzeczywistej sesji CarPlay i zweryfikowanego odzyskiwania.

## 2026-12-31 — P05B

- PASS. `.\local\py\python.exe -B tools/p05b.py` z zestawem P04. PE32 0x1c2 CE 6.0, 9 838 B. Dwie kompilacje z identycznym SHA-256. [Wyniki i polecenie](research/P05B-results.md#kompilacja-i-wyniki).
- PASS w Unicorn ARM926 pod dwiema bazami. ABI, relokacje, ARM/Thumb, deskryptory P05A, EP0, pipe, bulk, NCM alt 3, ramki NBT mux i NTB16, błędy, timeouty, anulowanie, odłączenie, ponowna enumeracja i granice pamięci. Poprawiono wadliwą próbkę długości w symulatorze i powtórzono zestaw.
- NOT TESTED ON HARDWARE. USBD i zgody na interfejsy symulowane. Bez połączenia z telefonem i VP2 oraz bez regresji spoza USB.

## 2026-12-30 — P05A

- Pomiar właściciela przed negocjacją, Windows PC. iPhone 15 Pro Max, iOS 27.2.1. [Cztery konfiguracje, aktywna 4, brak CDC-NCM, zero błędów diagnostyki](docs/P04-USB.md).
- Inwentaryzacja lokalna, Windows 10.0.19045. CIM początkowo odmówił dostępu w piaskownicy. Po zgodzie odczytano 0 podłączonych urządzeń Apple. Historia MI_01 wskazuje WinUSB. Kompilacja Add-Type w PowerShell 5.1 powiodła się. [Baza, polecenia i ograniczenia](research/P05A-results.md).
- NOT TESTED ON HARDWARE. Nie uruchamiano skryptu, transferu EP0, ponownej enumeracji ani odzyskiwania. Bez powtórki offline, emulacji i uruchamiania na VP2 13.00.80.01.

## 2026-12-30 — P04

- PASS, pomiar właściciela. Fizyczny iPhone na PC 05AC/12A8, aktywna 4, Audio + HID 2, brak mux + CDC-NCM. Na VP2 Bluetooth i zmiana utworów. NOT TESTED ON HARDWARE dla muzyki USB, trybu 4 i CarPlay.
- PASS, Windows i symulacja. Parser, BOS, model zmiany trybu oraz 64/512 B. Lokalny czytnik 1 koncentrator, 0 Apple, 0 błędów. Pierwsze zliczanie NTB po zamknięciu TCP FAIL, po opróżnieniu kolejki PASS. Każdy wariant 600 + 6 obrazów, dotyk, komunikaty, wyciszenie, 303 nagłówki mikrofonu. Regresje CF, TLS, TCP i ARM P03 PASS.
- PASS, ARM926. UsbInspect.dll bez importów, dwie relokacje, dwie bazy, ARM/Thumb i syntetyczny USBD. PARTIAL dla obiektu sesji ARM. BLOCKED dla RealVNC, autoryzacji i startu RAM. [Polecenia, koszty i zakres](research/P04-results.md).

## 2026-12-30 — P03B

- Analiza statyczna. Potwierdzono wartość 2, ścieżkę wyboru, 42 wskaźniki USBD i trzy zgodne eksporty. Rozwiązano importy USBHID, IPDSvc, entIPodDRM oraz VP2NativeLab. [Polecenia i wyniki](research/P03B-results.md).
- Host, PASS. Po wykryciu NDEBUG w Zig -O2 ponowiono testy z -UNDEBUG. Dla 64 i 512 B po dwa uzgodnienia TLS 1.2 z losowym PSK, StartService, SYN iAP2 i odłączenie. Oddzielnie sześć ramek NTB16, TCP/IPv6, podzielony SETUP i odpowiedź CSeq. Regresje NBT, CF, kolizja HID/NCM, rozdzielenie programów oraz manifest ZIP przeszły. PC wykrył jeden koncentrator i zero urządzeń Apple.
- GNU ARMv4T. Dwa nowe obiekty po częściowym linkowaniu, 88 912 i 92 928 B. Emulacja dotyczy wyłącznie wcześniejszego PE UDP. Obie próby uszkodzenia odrzucone, cztery scenariusze wyjścia przeszły.
- CEUSBKWrapper zatrzymany przed kompilacją. Brak testów DLL, sesji z telefonem, sprzętu i odzyskiwania. Dostęp do pikseli zdjęć FCC nie powiódł się.

## 2026-12-30 — P03

- Analiza statyczna 13.00.80.01. Zweryfikowano ZIP, drugie przypisanie HID, wybór Audio + HID, wywołania ICI oraz ścieżki startu i zapisu licznika. [Dowody i polecenia](research/P03-results.md).
- Host, PASS. Dwa EXE CF 3.5, 9 i 10 stron, sześć rozmiarów, parser konfiguracji, błędny Union, 86 ucięć, zerowa długość i duplikat. Regresje P02, ośmiu obiektów NBT i testów P02C przeszły. Windows wykrył jeden koncentrator, zero urządzeń Apple.
- Emulacja ARM926, PASS. VP2NativeLab.exe 131 072 B, PE 0x1c2, CE 6.0, 21 importów. NCM, lwIP, plist i avcC, trzy przebiegi po sześć klatek RGB565 43d31801, wyjście czasowe po jednej klatce. Odrzucono uszkodzony obraz wejściowy i blok NTB. Regresja VP2DirectReplay przeszła cztery scenariusze.
- Blokada przed build.exe. Przygotowano źródła CEUSBKWrapper z kontrolą układu pól. Brak licencjonowanej instalacji PB, SDK i DDK. Brak testów loadera CE, iPhone’a, fizycznego układu i odzyskiwania VP2.

## 2026-12-30 — P02C

- S1. ZIP 13.00.80.01 zweryfikowany. Trzy przypisania VID 05AC, ICI1 przypisany do entIPodDRM, ślady obsługi v2. Rewizja fizyczna nieznana.
- H1, PASS. Osiem obiektów NBT ARMv4T i filtr C++98. Testy Windows objęły symulowane USB, 4002 długości dla dwóch rozmiarów pakietów łącznie, sekwencje TCP, odpowiedzi lockdown, 1028 podziałów NTB16, 95 kontroli nawigacji iAP2, plist oraz 20 000 konwersji Annex B. Poprawiono obsługę zegara i podmiany pliku w próbie Windows.
- E1, PASS. ARM926, symulowane CE/GDI. VP2DirectReplay.exe 93 696 B. Trzy scenariusze po sześć klatek RGB565 43d31801, limit czasu po jednej klatce, lokalne raporty HID i zwolnienie przy utracie fokusu. Regresja P02B przeszła cztery scenariusze.
- B1. Przygotowanie źródeł CEUSBKWrapper przeszło. Kompilacja DLL zablokowana przed build.exe przez brak środowiska Platform Builder CE 6.0 ARMV4I i USB DDK.
- HW. PnP nie wykazał urządzeń USB Apple. Bez fizycznego iPhone’a, uwierzytelniania, instalacji i testów VP2. [Reprodukcja](research/P02C-results.md#reproduction).

## 2026-12-30 — P02B, USB

- S2, PASS. `.\local\py\python.exe -B tools/p02b_bindings.py` odczytał z zatwierdzonego ZIP 90 112 i 487 424 bajty po dekompresji. W boot.hv brak przypisań DLL w USB LoadClients. W default.hv 33 przypisania, siedem niezależnych od VID, jedno całkowicie ogólne (MTP). Zero jawnych wpisów VID 0x1314 lub klasy 255.
- H4, PASS. `.\local\py\python.exe -B tools/p02b_usb.py` sprawdził deskryptory, zwolnienie zasobów po sukcesie i błędzie, brak zajmowania interfejsu i transferów bulk w trybie odczytu. Symulacja aktywna przeszła z fragmentacją, Open i trzema heartbeat. Odrzucono endpoint zero i niejednoznaczne pary. Połączenie `--descriptors-pc --verified-ccpa-pc` odrzucone przed dostępem do USB (oczekiwany kod 2).
- HW, zablokowane. Ponowna enumeracja PnP wykazała zero pasujących urządzeń. Lokalny Python nie ma PyUSB. [Procedura stanowiskowa](docs/P02B-bench.md). Nie uruchamiano niczego na VP2.

## 2026-12-29 — P02B

Baza `7eb9e660f9e23368b2c3e075375bdcfb871e5771`, kod z commitu P02B. Windows x64, CPython 3.12.10, Zig 0.13.0, FFmpeg 7.1, devkitARM GCC 16.1.0, Unicorn 2.1.4. Wyłącznie inwentarz 13.00.80.01. [Reprodukcja, błędy i szczegółowe pomiary](research/P02B-results.md). Wyniki lokalne w `local/p02b/`.

| ID | Oczekiwanie | Wynik |
|---|---|---|
| P02B-S1 | Sprawdzić format i zależności AutoKit bez wykonania | PASS analizy, 88 PE i dwa pliki bez prawidłowego PE32. Importy głównej aplikacji dopasowane. 20 modułów z brakami. UnRAR poradził sobie z filtrem nieobsługiwanym przez tar |
| P02B-H1 | Zgodność wszystkich płaszczyzn z FFmpeg | PASS, Santa Fe 360/360 i CIC 360/360, w tym klatki zależne. Zmniejszono BATCH z 30 do 4 po przekroczeniu bufora |
| P02B-H2 | Symulacja fragmentacji, błędów, dotyku, audio i USB | PASS, Open i trzy heartbeat w symulacji. PnP bez podłączonego adaptera |
| P02B-H3 | Własność i wycofanie transferu w przykładzie LAN2100 | PASS 46/46 z adapterem wątków Windows po błędzie braku pthread.h. Bez testu prawdziwego sterownika |
| P02B-E1 | PE CE, ARM926, kontrola obrazu i zamknięcia | PASS, 96 256 B, 21 dopasowanych importów, RGB565 0x43d31801, wyjście dotykiem, po utracie fokusu, Escape i po czasie. Symulowane API CE |
| P02B-HW | Sesja telefonu z odbiornikiem na PC i VP2 | BLOCKED, brak sprzętu, potwierdzonego dostępu bulk i zaakceptowanego startu. Bez operacji na radiu |

## 2026-12-29 — P02

Baza `f3ff56c904d4cc92ec1f3e1db5cfe88321fc75f5`, kod z commitu P02. Windows x64, Python 3.12.10, csc 8.00.50727.9149, FPC 3.2.2, Unicorn 2.1.4. [Polecenia i wyniki](research/P02-results.md). Pliki lokalne w `local/p02/`. P01-H3–H5 nie powtarzano, nie zmieniano dekoderów BMW.

| ID | Oczekiwanie | Wynik |
|---|---|---|
| P02-H1 | Kompilacja bez bibliotek desktopowych | PASS, EXE IL-only 24 576 B, 4 referencje CF 3.5.0.0, osobne kontrakty 4 608 B |
| P02-H2 | Geometria, nawigacja, odczyt struktur, wzorzec | PASS, 6 rozmiarów, 8 stron, próg 90 s i przepełnienie zegara, dane syntetyczne CPU/RAM, piksele i ruch. Bez wykonania P/Invoke na CE |
| P02-H3 | Natywny PE CE 6.0 i powrót ARM/Thumb | PASS, próbka 4 748 B, 14/14 prób w emulatorze ARM926. Po wykryciu importu kernel32 usunięto kod startowy RTL, poprawiono parametr linkera i obsługę pustego deskryptora importów |
| P02-S1 | Porównanie z inwentarzem i odczyt dwóch FRG 13.00.80.01 | PASS, 15 nazw CoreDLL, 14 GUID H264 i 14 AVC1 w 4010107. Wynik statyczny |
| P02-HW | Start, wyjście, dotyk, obraz, USB i audio na urządzeniu | BLOCKED, brak zatwierdzonej procedury i zgody. Nie uruchamiano na radiu |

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
