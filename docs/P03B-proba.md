# P03B · karta próby VP2 · 13.00.80.01

**STOP. Pakiet służy do przygotowania próby. Nie ma jeszcze potwierdzonego startu ani odzyskiwania dla tego radia. Nie wkładaj pakietu do samochodu.** Nie uruchomiono niczego na VP2. Nie instaluj sterownika. Możesz teraz wykonać wyłącznie część PC.

## Kontrola na komputerze

1. Rozpakuj prywatne archiwum do pustego katalogu na PC. W PowerShell w tym katalogu sprawdź oba programy i kartę poleceniem poniżej. Porównaj sumy z SHA256SUMS oraz sumę oryginalnego ZIP z wynikiem lokalnej kompilacji. Przy różnicy przerwij. Sumy kontrolują spójność plików, nie potwierdzają pochodzenia obcego archiwum.
2. Opcjonalnie podłącz jeden telefon bezpośrednio do komputera. Użyj tylko programu w katalogu PC. Nie akceptuj nowego parowania, aktualizacji ani instalacji sterownika. Zamknij próbę przy takim żądaniu.

~~~powershell
Get-FileHash -Algorithm SHA256 -LiteralPath .\PC\AppleHubPC.exe,.\HOLD\VP2Services.exe,.\KARTA.md
.\PC\AppleHubPC.exe --apple-pc
~~~

Program odczytuje numeryczne deskryptory przez koncentrator Windows. Zapisz liczbę urządzeń i niepełnych odczytów. Przy wyniku innym niż jedno urządzenie Apple i zero niepełnych odczytów nie wyciągaj wniosków o konfiguracji. VID Apple obejmuje też inne produkty. PC active dotyczy Windows. VP2 model wybiera wartość 2 lub pierwszą konfigurację, jeśli brakuje 2. „link” oznacza oferowane pary bulk i zgodny Union. „A+H” oznacza Audio i HID. „alt” to ustawienie dostępne w deskryptorze. Faktycznego ustawienia i właściciela interfejsu nie znamy.

## Warunki dopuszczenia do przyszłej próby

Każde puste pole blokuje uruchomienie. Potwierdzenia przechowuj prywatnie.

- [ ] Zgoda właściciela na konkretny zakres, operator i osoba odpowiedzialna za odzyskiwanie ____________________
- [ ] Continental VP2, wersja sprzętu i potwierdzone 13.00.80.01 ____________________
- [ ] Dokumentacja OEM dla jednorazowego startu bez zapisu, potwierdzenia zakończenia procesu i bezpiecznego odłączenia nośnika ____________________
- [ ] Niezależna od USB procedura OEM na zawieszenie, czas oczekiwania, kryterium przerwania oraz kontakt serwisowy ____________________
- [ ] Próba na odizolowanym zgodnym stanowisku obejmująca odmowę startu, EXIT, utratę aktywności, odłączenie telefonu, zawieszenie i odzyskiwanie ____________________
- [ ] Postój, stabilne zasilanie, działające HMI, przyciski, audio, kamera i fabryczny iPod po podłączeniu i odłączeniu ____________________

## Dopiero po spełnieniu wszystkich warunków

1. Bez programu sprawdź zwykłą obsługę jednego telefonu w porcie OEM. Przy żądaniu zaufania, zapisu, instalacji lub aktualizacji przerwij.
2. Jedyny kandydat to lokalnie zbudowany **HOLD/VP2Services.exe** dla CF 3.5, bez argumentów. Użyj wyłącznie zatwierdzonego trybu jednorazowego. Nie kopiuj ZIP ani katalogu PC na nośnik. Bez skryptu, AutoLaunch, instalatora, DLL, zapisu do pamięci radia i zmian ustawień.
3. Przy pierwszym starcie natychmiast dotknij czerwonego **EXIT** w prawym górnym rogu. Potwierdź zakończenie procesu i powrót HMI. Przy kolejnym starcie wybierz **Prev** z System, aby zobaczyć Device Manager. Gdy nośnik zajmuje jedyny port, zakończ na obserwacji bez telefonu. Nie wyjmuj nośnika działającego programu.
4. Obserwacja z telefonem wymaga zatwierdzonego startu ulotnego niezależnego od USB. Opuść stronę i wróć, aby odświeżyć wynik w każdym etapie. Nie używaj koncentratora. Wpisuj wyłącznie listed, unseen / ? lub close error. Listed oznacza widoczną rejestrację. Nie potwierdza autoryzacji ani dostępu do USB.

| Stan | IPD1 | ICI1 | IHD* | HID* | UKW0 | HMI/audio/kamera |
|---|---|---|---|---|---|---|
| Przed | | | | | | |
| Telefon | | | | | | |
| Po odłączeniu | | | | | | |

## Wyjście i odzyskiwanie

- Przy opóźnieniu, błędzie zamykania, utracie audio, kamery, sterowania lub obcym komunikacie zakończ przez EXIT. Dostarczony Escape lub Back oraz utrata aktywności również zamykają aplikację. Limit 90 s bezczynności wymaga sprawnej pętli UI.
- Po odmowie startu nie ponawiaj. Po zawieszeniu zastosuj wyłącznie wpisaną i przećwiczoną procedurę OEM. Bez odcinania zasilania, zgadywania skrótów klawiszowych, kasowania plików i wgrywania oprogramowania.
- Po potwierdzeniu zakończenia procesu usuń nośnik zgodnie z procedurą. Sprawdź HMI, sterowanie, kamerę, audio, połączenia i ponowne podłączenie iPoda. Przy różnicy przerwij i przekaż sprzęt serwisowi. Nie publikuj zdjęć ekranu, identyfikatorów, plików diagnostycznych ani danych telefonu.
