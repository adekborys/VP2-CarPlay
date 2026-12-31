# P05D-A · Pierwsza diagnostyka VP2

31.12.2026 · baza `5a46ab78a5b2282727eec12a4cc4a23fe2513bce` · Citroën Jumper 2017 · Continental Uconnect VP2 z TomTom · wyłącznie **13.00.80.01**

**HOLD. Pakiet nie jest gotowy do zatwierdzenia pierwszej próby w samochodzie.** Istnieje fabryczny mechanizm uruchomienia procesu z nośnika. Nie potwierdzono obsługiwanej przez OEM, autoryzowanej procedury jednorazowego startu tej aplikacji bez trwałych zmian i niezależnego przywrócenia HMI. [Instrukcja dla właściciela](../docs/P05D-A-owner.md). Nie wkładać nośnika do VP2.

**Najkrótsza droga do decyzji** to uzyskanie od serwisu procedury jednorazowego wykonania EXE z pamięci ulotnej na tym wydaniu, zakończenia procesu poza aplikacją, zwolnienia nośnika i odzyskania HMI przy niedziałającym ekranie i USB. Następnie operator powinien przećwiczyć ją na izolowanym odpowiedniku. Do pasywnego odczytu nie trzeba najpierw rozwiązać autoryzacji CarPlay. Odczyt kontrolera pozostaje wyłączony.

[Pomiar właściciela](P05C-results.md) dla iPhone’a 15 Pro Max z iOS 27.2.1 potwierdza fabryczną muzykę USB, okładki, metadane, sterowanie z kierownicy i komunikaty Google Maps. P05D-A nie zmienia tych ustaleń. Nie powtarzano WinUSB, nie podłączano telefonu, nie zmieniano usług ani konfiguracji VP2.

## Porównanie AutoLaunch

Aktualny HEAD [Enhance](https://github.com/moppeeer/enhance-uconnect-5/tree/71313886697011e7e798bfbb3edc43f553097cda) był zgodny z czystą lokalną kopią. [Dokumentacja USB](https://github.com/moppeeer/enhance-uconnect-5/blob/71313886697011e7e798bfbb3edc43f553097cda/usb-autolaunch/README.md) opisuje **13.00.78.01**. [Analizator](../tools/p05da_factory.py) ponownie używa parsera FRG Enhance, narzędzi P01, P02B, P03 i P04. Odczyt tylko w pamięci, po sprawdzeniu [SHA-256 ZIP 13.00.80.01](P05C-results.md#co-wynika-z-kodu). Porównano kompletne rekordy PE w 4010107.FRG z [opublikowanymi sumami Enhance](https://github.com/moppeeer/enhance-uconnect-5/blob/71313886697011e7e798bfbb3edc43f553097cda/firmware/analysis/autorun_analysis.md#binary-evidence).

| Moduł | SHA-256 w 13.00.80.01 | Względem Enhance |
|---|---|---|
| SSW_AUTOLAUNCHER.DLL | `97729afbbdc2692d982b7f2c05312511284adb072e8da79ba6b07b4ef28329b8` | Identyczna suma |
| SSW_AUTOLAUNCHER.EXE | `b45fa0f46145586dac7bf8d1482994d6779d98e98a6fe4df580e2967a5bf4e1e` | Inna |
| SSW_SWLMEDIADETECTOR.DLL | `72758d4b5ef5a2f150c5af200a1d0f41ff45a77801ab31324d3b86b075bc7308` | Inna |

**Wnioski statyczne.** Zgodność dotyczy logiki w DLL. Różny skrót hosta sam w sobie nie dowodzi zmiany zachowania. Nie wykonano OEM. Poniższe przesunięcia szesnastkowe liczone są od początku PE.

- [P03](P03-results.md#first-test-and-recovery--conditional-procedure) wykazał wpis ALA1 o kolejności 4280. EXE wywołuje LoadLibraryW i LoadDriver przy 2930/2938. W DLL widać rejestrację powiadomień 1344, odczyt kolejki 10d4 i porównania nazw Hard Disk oraz Storage Card przy 10ec/1118. Przetwarzanie przy 1004–1070 pamięta jedno zaakceptowane źródło do odpowiadającego mu odłączenia. Odnalezienie listy poleceń może wystarczyć do zajęcia tego miejsca nawet po niepowodzeniu startu. Ponowna enumeracja lub restart mogą wywołać następny start.
- DLL czyta listę `AutoLaunch\Autolaunch.txt`, sprawdza plik wykonywalny i przekazuje ścieżkę oraz argumenty do CreateProcessW przy d9c. Możliwe jest wywołanie procesu bez osobnego instalatora. Brak dowodu wykonania wyłącznie z RAM i zwolnienia pliku EXE. [Generator Enhance](https://github.com/moppeeer/enhance-uconnect-5/blob/71313886697011e7e798bfbb3edc43f553097cda/usb-autolaunch/tools/make_autolaunch.py) przygotowuje wpis, a instalator Phone Mirror kopiuje plugin do pamięci wewnętrznej i wymaga restartu. Oba pozostawiono poza pakietem. Detekcja aktualizacji SWL jest osobna. Nie wygenerowano wpisu, walidatora ani plików aktualizacji. SHA-256 archiwum służy do kontroli integralności i nie daje uprawnień do startu.
- **Licznik jest warunkowy.** Po akceptacji wpisu, przed CreateProcessW, d44 wywołuje 94c. Wyszukanie znacznika `%COUNT%` przy 974/9bc uruchamia helper 810 przez 98c. Dla pojedynczego przetwarzania listy wartość jest buforowana (bfc–c04, 830–840). Przy pierwszym użyciu możliwe jest otwarcie lub utworzenie `COUNT` w głównym katalogu nośnika, odczyt czterech bajtów, zwiększenie, przejście 9999 → 0, powrót na początek i zapis czterech bajtów (87c, 8a4, 8e8, 900, 908). Krótki odczyt prowadzi do wartości 0 po zawinięciu. Wynik WriteFile nie jest tu sprawdzany. [Szablon licznika](https://github.com/moppeeer/enhance-uconnect-5/blob/71313886697011e7e798bfbb3edc43f553097cda/usb-autolaunch/templates/counter/README.md) nie dowodzi startu procesu ani liczby podróży. Bez znacznika nie zaobserwowano tej ścieżki zapisu. Nie wyklucza to innych zapisów OEM.
- **Oczekiwanie.** Po sukcesie dc8–dd0 rozdziela tryby. Wariant oczekujący powtarza WaitForSingleObject z 1000 ms i GetExitCodeProcess, dopóki kod wynosi 259 (df0–e10). Brak widocznej granicy całkowitej i sprawdzenia sukcesu zapytania. Ten sam wątek obsługuje kolejkę, więc komunikat odłączenia może czekać. Plik poleceń otwarty przy bdc jest zamykany przy e98 po przetworzeniu. Przy braku oczekiwania dziecko może nadal działać. Nie znaleziono bezpośredniego CloseHandle dla zwróconej pary uchwytów w pętli startowej. Możliwość wycieku wymaga sprawdzenia na CE.
- **HMI.** Żaden z trybów nie potwierdza bezpiecznego wysunięcia. Nie wykazano nadzorcy, automatycznego przywrócenia fokusu, obsługi kamery ani powrotu audio. Nie wolno zwalniać portu przez wyjęcie pendrive’a w trakcie działania. Brak zatwierdzonej procedury odzyskania radia w tej wersji.

## Jedna aplikacja

[Okno VP2Apple](../src/Diagnostic/AppleWindow.c) i [odczyty](../src/Diagnostic/AppleSnapshot.c) rozwinięto na podstawie [Probes.cs z VP2ServicesP05C](../src/Diagnostic/Probes.cs). SHA obu archiwalnych EXE odpowiada [P05C](P05C-results.md#odtworzenie). Odtworzono również identyczny binarnie VP2Apple w osobnym katalogu. [Budowa historyczna](../tools/p05c.py) pobiera dwie wersje źródłowe C z lokalnego commitu P05C. Nowy **VP2Diag.exe** pracuje natywnie, bez uruchamiania drugiego procesu i zależności od CLR.

- Siedem stron po pięć wierszy tej samej migawki. Wersja CE, architektura i typ CPU, rozdzielczość, wolna i całkowita pamięć fizyczna i wirtualna w KiB, rejestracje usług, biblioteki Apple, USB, audio, wideo i CF. Typ procesora pochodzi z systemu. Próba ARM926 w emulatorze nie identyfikuje układu radia.
- `mapped` oznacza moduł widoczny w procesie, `file` oznacza widoczny plik w Windows, `listed` dopasowanie nazwy przez Device Manager. Żaden wynik nie potwierdza gotowości usługi. `UNKNOWN` obejmuje brak danych i odmowę. ICI1 jest tylko nazwą usługi. Brak udokumentowanego biernego API kontrolera, zatem wersja i status ACP pozostają UNKNOWN. Bez LoadLibrary, prób odtwarzania, sterowania IPDSvc, I²C, IOCTL, resetów i operacji na interfejsach USB.
- Czerwony EXIT zajmuje górną prawą ćwiartkę szerokości i 1/5 wysokości. Wyjście również po utracie fokusu, dezaktywacji, Back/Escape, zamknięciu i po **60 000 ms od wejścia do programu**. Aktywność nie przedłuża limitu. Okno bez wymuszania pierwszego planu. Błąd utworzenia okna, zerowa dostępna RAM przy znanej pojemności i awaria rysowania kończą pracę. Blokujący odczyt, GDI, zapis lub wywołanie OEM mogą opóźnić wyjście. Zegar wątku UI nie jest niezależnym zabezpieczeniem.

### Zapis

Jeden zapis po **Zapisz → TAK** w różnych miejscach ekranu, po narysowaniu potwierdzenia. Stały cel `\Hard Disk\VP2-P05DA\REPORT.TXT`. Profil USBHDProfile wskazuje Hard Disk, sterownik AUTOUSBDISK6 wskazuje też USB Disk, a DSK występuje przy NAND. Aplikacja odrzuca nieznane mapowanie. Wymaga [CE_VOLUME_INFO](https://learn.microsoft.com/en-us/previous-versions/windows/embedded/aa517292%28v%3Dmsdn.10%29) z nazwą DSKn: i zgodnego [DEVMGR_DEVICE_INFORMATION](https://learn.microsoft.com/en-us/previous-versions/windows/embedded/ms898294%28v%3Dmsdn.10%29) z dokładną ścieżką klienta USB Mass_Storage_Class, podklasa 6. Nie czyta ani nie zmienia rejestru.

Sprawdzenie przed otwarciem oraz ponownie przed zapisem, z porównaniem uchwytu urządzenia. Wyłącznie istniejący plik, bez współdzielenia, dokładnie 29 bajtów wzorca, ten sam uchwyt przy odczycie i dopisaniu. Jedna próba, kontrola długości, FlushFileBuffers i CloseHandle. Bez katalogu zapasowego. Błąd może pozostawić fragment raportu. Raport nie zawiera ścieżek urządzeń, uchwytów ani danych telefonu. Na CE trzeba potwierdzić rozmiary, poziom informacji, nazwy zwracane przez API i powiązanie z fizycznym USB. Zmiana montowania w trakcie operacji nie jest atomowo wykluczona. Nie rozszerzać listy dozwolonych ścieżek na podstawie samej nazwy.

## Wyniki i odtworzenie

| Zakres | Wynik |
|---|---|
| Statyczny PE | PASS dla budowy i inwentarza P01. PE32 0x1c2, podsystem CE 9 v6.0, baza stała 0x10000, obraz 24 576 B. 32 importy tylko CoreDLL, ARMv4T, Thumb-1, interworking, soft float, WCHAR 2 B. Kandydat ARMV4I. |
| Windows, CF 3.5 | PASS dla oryginalnego i ponownie zbudowanego VP2ServicesP05C.exe. IL-only i cztery referencje 3.5.0.0. P02Host uruchamia kod widoków na desktopie z danymi sztucznymi, sześć geometrii, jedenaście stron, pola CPU i RAM, nawigacja, EXIT i wzorzec. Nie uruchamia P/Invoke ani CLR radia. |
| [Unicorn ARM926](../tools/p05da_emulate.py) | **36/36 PASS** na nowym PE. Symulowane API CE, dotyk i czas. 33 przebiegi 400×240 oraz komplet stron dla 320×240, 800×480 i 479×271. Sprawdzono argumenty rysowania, bez pomiaru czytelności czcionek na LCD. |
| Wyjście i błędy | EXIT, Back, Escape, dezaktywacja, utrata fokusu podczas potwierdzania, WM_CLOSE, WM_DESTROY, WM_QUIT, limit 60 s z dotykiem w 59. sekundzie i zawinięciem zegara. Nieudana rejestracja, brak okna, zero wolnej RAM, błąd pędzla, opóźniony odczyt i błąd DestroyWindow dały oczekiwane kody. Brak 20 opcjonalnych DLL, informacji CE i wpisów usług dał UNKNOWN. Brak wymaganego importu CoreDLL może uniemożliwić sam start. |
| Zapis w pamięci emulatora | Sukces po potwierdzeniu, 35 wierszy. Zero zapisów po anulowaniu, przed wyświetleniem potwierdzenia, dla NAND, błędu wyszukiwania, braku lub podmiany nośnika, odłączenia przed zapisem, błędnego pliku, odmowy otwarcia i upływu limitu. Błędy zapisu, krótki zapis, błąd opróżnienia buforów i zamknięcia zgłoszone bez ponowienia. |
| CE i sprzęt | **BLOCKED.** Nie użyto SDK producenta, prawdziwego loadera, GDI, portu ani pendrive’a. Brak testu fizycznego odłączenia, zawieszenia sterownika, reakcji HMI, odzyskania i zgody na wykonanie w aucie. |

**Pakiet prywatny** `local/p05da/VP2-P05D-A-HOLD.zip`, 28 293 B, SHA-256 `87818b170f63a920d585359381c38a2790e44119f683b535cf75e62bf58e4839`. **VP2Diag.exe** 16 896 B, SHA-256 `68dfa37a6e92276d7d6e71b7ab1b3e5777646089f83ff10c4324549f4aa530ea`. Sprawdzono odczyt ZIP, CRC, sześć pozycji, długości i skróty, zgodność EXE z testowanym obrazem i status HOLD. Manifest obejmuje EXE, formularz, instrukcję i notices. SHA256SUMS obejmuje też manifest. Tylko źródła i dokumentacja w Git.

Windows x64, Python 3.12.10, Unicorn 2.1.4, devkitARM GCC 16.1.0, csc 8.00.50727.9149, [prywatny zestaw P05C](P05C-results.md#odtworzenie), z katalogu repozytorium. Pierwsze uruchomienie analizatora w osadzonym Pythonie wymagało dodania katalogu tools do ścieżki importu. Po korekcie odczyt się powiódł.

```powershell
$env:VP2_ARM = 'C:/devkitPro/devkitARM'
git -C upstream/enhance-uconnect-5 ls-remote origin HEAD
git -C upstream/enhance-uconnect-5 rev-parse HEAD
.\local\py\python.exe -B tools/p05da_factory.py
.\local\py\python.exe -B tools/p05da.py
& "$env:VP2_ARM/bin/arm-none-eabi-readelf.exe" -A local/p05da/replay.elf
& "$env:VP2_ARM/bin/arm-none-eabi-nm.exe" local/p05da/replay.elf | Select-String 'from_thumb|from_arm'
.\local\py\python.exe -B -c "import hashlib,zipfile,pathlib; p=pathlib.Path('local/p05da/VP2-P05D-A-HOLD.zip'); z=zipfile.ZipFile(p); assert z.testzip() is None and len(z.namelist())==6; assert all(hashlib.sha256(z.read(s[66:])).hexdigest()==s[:64] for s in z.read('SHA256SUMS').decode().splitlines()); print(hashlib.sha256(p.read_bytes()).hexdigest())"
```

Opcjonalne lokalne sprawdzenie instrukcji przez `.\local\py\python.exe -B tools/p05da_factory.py --disassemble`. Nie publikować wyjścia. [Budowa](../tools/p05da.py) pakuje tylko po przejściu testów. Nie wywołuje instalatora. Oryginał CF jest dodatkowo sprawdzany, jeśli zachowano go w katalogu P05C z historyczną sumą SHA-256. Ponowna kompilacja CF zmienia metadane.

### Kryteria zwolnienia HOLD

1. Serwis potwierdza zgodność urządzenia, autoryzację aplikacji i mechanizmu jednorazowego startu, brak instalacji, budżet RAM, sposób wykrycia końca procesu i bezpieczne wysunięcie. Potrzebny niezależny nadzór lub sprawdzona procedura odzyskiwania bez ekranu i USB.
2. Na izolowanym odpowiedniku sprawdzić loader, brak niezamierzonych zapisów i ponownego startu, odmowę startu, EXIT, utratę fokusu, limit, zawieszenie oraz odzyskanie. Przed i po sprawdzić ekran, priorytet kamery, audio, przyciski i fabrycznego iPoda. Osobno sprawdzić mapowanie Storage Manager, obsługę usunięcia nośnika i trwałość raportu. Gdy nie ma potwierdzenia mapowania, nie dopuszczać zapisu.
3. Po udokumentowaniu wyników i odrębnej zgodzie właściciela pierwsza próba na postoju obejmuje tylko start, natychmiastowe EXIT i powrót do HMI. Bez telefonu i zapisu. Przerwać przy utracie funkcji, nieoczekiwanym zapisie lub ponownym uruchomieniu.

### Źródła i licencje

Enhance, moppeeer i współtwórcy, `71313886697011e7e798bfbb3edc43f553097cda`, [AGPL-3.0-only](https://github.com/moppeeer/enhance-uconnect-5/blob/71313886697011e7e798bfbb3edc43f553097cda/LICENSE). Lokalny parser FRG i dokumentacja, bez dołączania kodu Enhance do EXE. [Santa Fe i Grandeur](../NOTICE-P02B.md), cluth17 i współtwórcy oraz Suoliman, MIT, odpowiednio `6f0e70cb85fe35aa6162fbc992d2629c2f98cfee` i `fd9702c9453d69aafa13ae3b087ea8d6b9f07f53`. Sprawdzono zdalne HEAD, użyto deklaracji CE, czytnika hive i istniejącego generatora PE. Zachowano notices i [zależności analizy P02C](P02C-results.md#sources-and-terms). Bez dystrybucji firmware, bibliotek OEM, binariów, prywatnych danych, kluczy i certyfikatów.
