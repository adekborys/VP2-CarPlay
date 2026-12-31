# VP2 · Pierwsze okno i odzyskiwanie

**HOLD · 31.12.2026 · tylko Continental Uconnect VP2 5″ z TomTom, Citroën Jumper 2017, 13.00.80.01.** Nie podłączaj pakietu do radia. Nie wyjmuj bezpieczników, nie odłączaj akumulatora i nie wgrywaj aktualizacji. Poniższy plan czeka na zatwierdzenie. Nie wykonano próby fizycznej.

## Co właściciel może zrobić teraz

1. Przygotuj zdjęcie panelu i dostępnego w zwykłym menu ekranu z **pełną wersją radia**. Numer map TomTom nie wystarczy. Jeśli numeru nie widać, wystarczy dotychczasowy odczyt serwisowy. Nie wchodź do ukrytych menu.
2. Z dokumentów, wcześniejszych zdjęć lub przy okazji obsługi warsztatowej zbierz numer części OEM, oznaczenie Continental, rewizję HW, rynek, NAV, DAB i wariant kamery. Przydadzą się zdjęcia etykiety, schematu na obudowie i złączy z widocznym kluczem. Nie demontuj radia w tym celu. Zasłoń VIN, numer seryjny, kody kreskowe i dane telefonu. Nie udostępniaj kodu antykradzieżowego.
3. Z istniejącej diagnostyki przepisz prywatnie identyfikator modułu, HW, SW lub Flash Part i ewentualne numery błędów. Nie kasuj błędów. Jeśli masz legalnie pozyskane drugie radio, ustal jego dane i dostępność dokumentów własności oraz oryginalnego kodu. Nie kupuj dawcy wyłącznie według wyglądu.
4. Poproś niezależny warsztat VP2 o ocenę tych danych. [OEMatic opisuje stanowisko dla 250 i 250 FL](https://oematic.pl/en/vehicle-brands/fiat/ducato-iii/). To trop do weryfikacji, bez potwierdzenia zgodności z tym Jumperem i bez zgody na wykonanie aplikacji. Najpierw poproś o odpowiedź na pytania poniżej. Nie wysyłaj jeszcze radia ani plików.

> Czy dla podanego numeru części i HW macie schemat z widokiem styków, stanowisko z obsługą fabrycznej autoryzacji i zgodny egzemplarz 13.00.80.01? Czy potraficie pokazać start do działającego menu, odróżnić uśpienie od ponownego rozruchu CE i odzyskać menu bez dotyku i USB? Czy istnieje dopuszczony jednorazowy start własnego EXE z RAM bez USB, instalacji i zmian konfiguracji oraz niezależny odczyt stanu procesu? Proszę tylko o ocenę możliwości, bez programowania, kodowania i prób na moim radiu.

## Co można odzyskać

**Potwierdzona** oznacza, że źródło dokumentuje konkretną funkcję w podanym zakresie. **Prawdopodobna** oznacza wniosek z pokrewnej wersji lub relacji. **Niezweryfikowana** oznacza brak dowodu skuteczności dla celu. Żadna metoda awaryjna nie została potwierdzona na radiu właściciela.

| Zdarzenie lub metoda | Ocena i granice |
|---|---|
| Działający VP2Diag → EXIT | **Potwierdzona w kodzie** obsługa dotyku i zamknięcia. **Niezweryfikowana na CE** reakcja panelu, koniec procesu i powrót menu. Aplikacja nie uruchamia ponownie HMI. [Kod okna](https://github.com/adekborys/VP2-CarPlay/blob/main/src/Diagnostic/AppleWindow.c) |
| Brak dotyku, ale działa pętla okna | **Potwierdzona w kodzie** reakcja na utratę fokusu, dezaktywację, Back/Escape, zamknięcie oraz limit 60 s od wejścia. Dostarczenie zdarzeń przez sprzęt jest **niezweryfikowane**. Limit nie przerwie zablokowanego wywołania CE. |
| Zawieszony proces | **Niezweryfikowana** zewnętrzna możliwość zakończenia wyłącznie VP2Diag. W obrazie są funkcje watchdoga, brak dowodu nadzoru nad tym EXE. Nie wznawiać aplikacji automatycznie, nie zatrzymywać usług radia. [Analiza P05D-B](https://github.com/adekborys/VP2-CarPlay/blob/main/research/P05D-B-results.md) |
| Krótkie naciśnięcie zasilania, wyłączenie ekranu, STOP i oczekiwanie | **Potwierdzona** obsługa włączania, osobnego wygaszenia ekranu i opóźnionego wyłączenia radia w [instrukcji Jumpera, część multimedialna](https://service.citroen.com/ACddb/modeles/jumper/eGuide_jumper_jumper_ed01-17/pdfs/9999_9999_156_en-GB.pdf#page=187). **Niezweryfikowany** restart CE. Ciemny ekran może oznaczać czuwanie. |
| Długie przytrzymanie POWER lub dwóch pokręteł | **Niezweryfikowana** procedura. [Relacja o 10 s dotyczy 500X z innym SW](https://www.fiatforum.com/threads/uconnect-5-problem.512934/). Nie przenosić kombinacji z innych jednostek. |
| Tryb inżynierski | **Prawdopodobna** możliwość odczytu General → Base Line. [Opis serwisowy z forum Ducato, rys. 14–16](https://www.ducatoforum.de/forum2018/index.php?attachment%2F68973-uconnect-5-updateprozedere-pdf%2F=#page=5) wskazuje RADIO + MEDIA + BROWSE/ENTER. To identyfikacja przy sprawnym panelu. Reset CE i wyjście z zawieszenia tą drogą są **niezweryfikowane**. |
| Pełna utrata zasilania | **Prawdopodobny** zimny start po rzeczywistym zaniku wszystkich zasilań. **Niezweryfikowane** bezpieczne przerwanie pracy i powrót HMI. [Citroën opisuje obsługę akumulatora](https://service.citroen.com/ACddb/modeles/jumper/eGuide_jumper_jumper_ed01-17/pdfs/9999_9999_156_en-GB.pdf#page=156), w tym 2 min po wyłączeniu zapłonu przed odłączeniem i 1 min inicjalizacji po ponownym włączeniu zapłonu przed rozruchem silnika. To czasy serwisowe auta, bez ustalonego czasu resetu VP2. [Fiat 500](https://www.fiatforum.com/threads/problem-with-turning-off-uconnect-5-radio.505485/) wrócił do tego samego zawieszenia po nocy bez akumulatora. |
| Usterka aktualizacji, logo w pętli lub uszkodzona pamięć | **Potwierdzona dla starszego zakresu FCA** ponowna próba po błędzie aktualizatora przy działającym SWL. [Biuletyn 55.007.19](https://lab-aftersales.fiat.com/elearn_testreda/250002649.pdf) wyklucza wersje od 13.00.65.02 wzwyż. Restore Apps dotyczy Uconnect LIVE. **Niezweryfikowane** przywrócenie 13.00.80.01, niezależny tryb ratunkowy, rollback i pełny backup. Nie uruchamiać SWL ani resetu ustawień. |

## Stanowisko do zatwierdzenia

Najmniejsze ryzyko dla auta daje **drugi zgodny VP2 na istniejącym stanowisku serwisowym**. Zwykłego zasilacza i luźnego radia nie kwalifikujemy do próby. Wyposażenie jest potrzebne do pracy warsztatowej. Cel projektu pozostaje bez dodatkowego sprzętu w aucie.

- **Zasilanie.** [Instrukcja Jumpera, bezpieczniki tablicy i akumulator](https://service.citroen.com/ACddb/modeles/jumper/eGuide_jumper_jumper_ed01-17/pdfs/9999_9999_156_en-GB.pdf#page=151) potwierdza instalację 12 V i wspólne obwody audio 36 (10 A, plus akumulatora) oraz 49 (5 A, po zapłonie). To zabezpieczenia pojazdu. Nie określają prądu rozruchu, nastawy zasilacza ani osobnego wejścia ACC w radiu. Wymagane są dane producenta dla danego P/N, stabilizowany zasilacz z ograniczeniem prądu, zabezpieczona wiązka i pomiar poboru. Bez danych o napięciu roboczym, polaryzacji, prądzie i kolejności załączania pozostawić bez zasilania.
- **Złącze.** [Alpine KIT-7DU-VP](https://www.alpine.de/fileadmin/user_upload/manuals/2021/KIT-7DU-VP/IM_KIT-7DU-VP_IF_EN.pdf) i [ACV](https://dev.acvgmbh.de/de/lfb-citroenfiatopelpeugeot-vp1vp2-52pin---9311-4336.html) potwierdzają rodzinę 52-stykową dla tej generacji. [ACV, rysunek Jumper II](https://www.multiplanet.ch/media/products/95712_Anleitung-%20herunterladen.pdf) podaje dla gniazda w desce CAN-H 2, CAN-L 12. **Prawdopodobne** dla badanego wariantu. Brak potwierdzenia numeracji od strony radia, B+, mas i budzenia dla konkretnej części. Wymagany schemat po VIN z serwisu, zgodna wtyczka i kontrola wiązki bez zasilania. Nie podłączać według tej tabeli ani schematów ISO.
- **CAN i kod.** Citroën opisuje ochronę wiążącą system z autem. [Fiat, rozdział Theft protection](https://aftersales.fiat.com/eLumData/EN/77/290_DUCATO/77_290_DUCATO_530.07.530_EN_01_03.14_SI_UCR5/77_290_DUCATO_530.07.530_EN_01_03.14_SI_UCR5.pdf#page=7) dokumentuje sprawdzenie przez Body Computer i możliwość żądania kodu przy niezgodności. [Próba Fiat 250 VP2](https://www.fiatforum.com/threads/can-bus-fiat-250-vp2-radio.483850/) doszła do błędu kodu. Wyświetlenie komunikatu bez auta jest **prawdopodobne**, pełne menu bez CAN i właściwego środowiska **niezweryfikowane**. Wymagane legalne stanowisko zachowujące kontrolę dostępu lub dopasowany zestaw dawcy z modułami wymaganymi przez serwis. Bez odtwarzania ramek autoryzacji, zgadywania kodu i zmian parowania.
- **Diagnostyka.** Potrzebny kompatybilny tester z odczytem identyfikacji i błędów, dokumentacja dostępu serwisowego oraz niezależny sposób obserwacji procesu i rozruchu. Odczyt identyfikacji modułu w pojeździe nie gwarantuje dostępu do procesów CE. Dla stołu nie potwierdzono dostępnej konsoli, złącza debugowania ani odzyskiwania po USB.

## Kolejność prac po osobnym zatwierdzeniu

**Etap 0 · bez programu.** Warsztat potwierdza na piśmie zgodność części i schematu, legalne uruchomienie bez zmian, dopuszczalny czas powrotu do menu oraz działania na wypadek braku obrazu. Najpierw na dawcy bez oprogramowania projektu dokumentuje start do HMI, działanie dotyku, przycisków i audio, zachowanie przy normalnym wyłączeniu oraz niezależny powrót bez dotyku i USB. Rozruch CE potwierdza odczytem czasu pracy lub zdarzeniem startu w zatwierdzonym narzędziu. Samo logo nie wystarcza. Brak metody, żądanie kodu, restart w pętli lub niezgodność oznaczają STOP.

**Warunki dopuszczenia EXE.** Wymagane udokumentowane uprawnienia do jednorazowego uruchomienia tego obrazu z RAM bez USB, instalatora i trwałego zapisu, zgodność z loaderem CE, możliwość rozpoznania końca procesu i przećwiczona procedura awaryjna niezależna od okna. W izolowanym środowisku serwisowym należy wcześniej potwierdzić obsługę odmowy startu i braku odpowiedzi bez ryzyka dla radia właściciela. Operator zapisuje metodę, graniczny czas reakcji, kryterium zakończenia oraz wynik. Potrzebna osobna zgoda właściciela na zakres i konkretny SHA-256. Do tego czasu HOLD.

**Pierwsza próba na dawcy · tylko cztery kroki**

1. Operator sprawdza SHA-256 z manifestem i zatwierdzonym raportem. Uruchamia **raz** VP2Diag.exe z profilu P05D-B. Bez telefonu, nośnika USB i dodatkowych argumentów.
2. Oczekiwane jest okno **VP2Diag P05D-B HOLD** z napisem **Dotknij EXIT**. Widok danych, przycisk zapisu, pytanie o aktualizację lub brak okna oznaczają przerwanie próby.
3. Dotknąć raz czerwonego **EXIT** w prawym górnym rogu. Nie czekać celowo na limit. Wyjście samoczynne nie zalicza próby EXIT.
4. Operator potwierdza niezależnie koniec procesu, brak kolejnego startu i powrót działającego fabrycznego menu z dotykiem. Porównuje stan z bazowym. Wynik zapisuje poza radiem. Bez raportu z aplikacji, telefonu, operacji USB, kontroli Apple i zmian ustawień.

**W razie błędu** nie ponawiać startu. Gdy okno działa, użyć EXIT. Przy braku reakcji, pozostałym procesie, utracie HMI lub nieoczekiwanym zapisie operator stosuje wyłącznie uprzednio przećwiczoną procedurę dla tego stanowiska. Przy niepowodzeniu pozostawia urządzenie pod nadzorem warsztatu, bez improwizowanego odcięcia zasilania, resetu ustawień i prób aktualizacji. Wynik pozostaje HOLD. Ewentualna próba w aucie wymaga osobnego etapu, w tym oceny priorytetu kamery i funkcji OEM.

**Karta wyniku poza radiem** · data, P/N i HW bez danych unikalnych, SW, wariant stołu i procedura, SHA-256 EXE, zgoda, stan wyjściowy, czasy startu / okna / EXIT / końca procesu / HMI, ponowny start tak lub nie, błędy, sposób odzyskania, stan końcowy i decyzja operatora.

## Co jest w archiwum

Prywatny ZIP **VP2-P05D-B-HOLD.zip** pozostaje na PC. Zawiera wyłącznie VP2Diag.exe, tę instrukcję jako HOLD-PL.md, NOTICE-P02B.md, manifest.json i SHA256SUMS. Suma ZIP jest w [raporcie](https://github.com/adekborys/VP2-CarPlay/blob/main/research/P05D-B-results.md). Sumy identyfikują pliki, nie udzielają zgody. Starsze archiwum P05D-A zawiera pełną diagnostykę i formularz. Nie łączyć pakietów.
