# P05D-A · Instrukcja dla właściciela

**HOLD — nie wkładaj pendrive’a z projektem do radia.** Archiwum służy do oceny na komputerze. Nie ma w nim instalatora ani polecenia startowego. Nie potwierdzono dozwolonego jednorazowego startu i awaryjnego powrotu do fabrycznego ekranu. Samo rozpakowanie plików nie uruchomi diagnostyki.

## Co możesz zrobić teraz

1. Na postoju sprawdź w zwykłym ekranie informacji o systemie lub w dokumentacji serwisu, że to Continental Uconnect VP2 z TomTom w Citroënie Jumperze 2017 i wersja **13.00.80.01**. Potrzebny jest pełny numer oprogramowania radia, nie wersja map. Przy różnicy lub wątpliwości przerwij. Nie aktualizuj radia na potrzeby próby.
2. Poproś serwis o wskazanie dopuszczonego sposobu jednorazowego uruchomienia własnego EXE bez instalacji, bezpiecznego momentu wyjęcia USB i sposobu przywrócenia radia, gdy nie działa ani ekran, ani USB. Poproś o sprawdzenie tych trzech rzeczy na osobnym urządzeniu tej samej wersji. Przed próbą w samochodzie potrzebne są zapisane wyniki, zdjęcie blokady HOLD i Twoja osobna zgoda.
3. Do przyszłej próby zapisu odłóż pusty, sprawny pendrive z jedną partycją FAT32, bez prywatnych danych, programów startowych i aktualizacji. To propozycja do weryfikacji przez serwis. Nie formatuj nośnika z danymi. Teraz nic na niego nie kopiuj.

## Co zawiera ZIP

- `VP2Diag.exe` jest jedyną aplikacją. Serwis musi potwierdzić jej sumę SHA-256 i sposób uruchomienia z pamięci ulotnej. Nie używaj wcześniejszych EXE.
- `VP2-P05DA/REPORT.TXT` to pusty formularz z jedną linią kontrolną. Po dopuszczeniu **osobnej próby zapisu** tylko ten katalog z formularzem ma trafić do katalogu głównego pendrive’a. Nie edytuj pliku.
- `manifest.json` zawiera rozmiary i sumy plików, `SHA256SUMS` obejmuje też manifest. `HOLD-PL.md` to ta instrukcja, a `NOTICE-P02B.md` zawiera informacje o licencjach. Te pliki zostają na PC.

## Dopiero po dopuszczeniu przez serwis i właściciela

1. Zaparkuj bezpiecznie, zaciągnij hamulec postojowy i zapewnij stabilne zasilanie zgodnie z zaleceniami serwisu. Sprawdź fabryczny ekran, dotyk, przyciski, audio i kamerę, jeśli jest. Pierwsza próba ma się odbyć **bez iPhone’a, bez zapisu i bez huba**.
2. Operator uruchamia aplikację jeden raz zatwierdzoną procedurą. Przy propozycji instalacji lub aktualizacji niczego nie zatwierdzaj. Jeśli program się nie pojawi, nie ponawiaj próby.
3. Od razu dotknij czerwonego **EXIT** w prawym górnym rogu. Po utracie aktywności lub fokusu aplikacja również kończy pracę. Limit wynosi 60 sekund od startu, nawet przy dotykaniu ekranu. Zawieszone wywołanie systemu może zatrzymać odliczanie.
4. Operator potwierdza zakończenie procesu i zamknięcie plików. Sprawdź powrót fabrycznego ekranu i wcześniejszych funkcji. Po bezpiecznym zwolnieniu portu sprawdź fabrycznego iPoda. Nie wyjmuj nośnika na podstawie samego zniknięcia okna.
5. W osobno dopuszczonej próbie odczytu użyj **Dalej** i **Wstecz**. `UNKNOWN` oznacza brak potwierdzonej informacji. W próbie z przygotowanym pendrive’em wybierz **Zapisz**, a następnie **TAK** po lewej. **Anuluj** rezygnuje z zapisu. Po jednej próbie nie ma ponownego zapisu. Przy **Blad** plik może być niepełny. Zakończ przez **EXIT** i wykonaj punkt 4. Nie zamieniaj pendrive’a na telefon w trakcie pracy.

## Gdy ekran nie wraca lub radio działa inaczej

Przerwij próbę, pozostań na postoju i nie wyciągaj pracującego nośnika. Operator stosuje wyłącznie sprawdzoną wcześniej procedurę producenta niezależną od USB i ekranu. Jeżeli jej brakuje lub zawiedzie, skontaktuj się z autoryzowanym serwisem. Nie odcinaj zasilania, nie wyjmuj bezpieczników, nie próbuj przypadkowych kombinacji klawiszy ani wgrywania oprogramowania.

## Jak przekazać wynik

Po zgodzie operatora na odłączenie nośnika otwórz na komputerze kopię `VP2-P05DA/REPORT.TXT`. Pełny raport ma nagłówek i 35 wierszy danych, od Windows CE po `Firmware UNKNOWN`. Sam nagłówek oznacza brak raportu. Sprawdź treść i przekaż prywatnie wyłącznie ten tekst, wersję radia, sposób wyjścia i informację, czy wróciły fabryczne funkcje. Zaznacz każdy błąd, nawet przy pełnym pliku. Pomiń VIN, numery seryjne, zdjęcia z danymi, logi i pliki radia. Nie dodawaj raportu do publicznego GitHuba.
