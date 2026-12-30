# P04 · Dodatkowy odczyt na komputerze

**Tylko Windows PC.** Podłącz jeden iPhone bezpośrednio przewodem danych. Odłącz inne urządzenia Apple, jeśli można to zrobić bezpiecznie. Nie zmieniaj ustawień telefonu, nie akceptuj nowego zaufania i nie zatrzymuj usług. W PowerShell w katalogu projektu uruchom jedno polecenie.

```powershell
.\local\p04\AppleHubPC.exe --apple-detail
```

Program jest zbudowany lokalnie. W świeżym klonie można go odtworzyć poleceniem `.\local\py\python.exe -B tools/p04.py --pc-only` w [środowisku projektu](../research/P04-results.md#reproduction). Bez firmware i bez instalacji sterownika.

Raport konsoli podaje PID, aktywną konfigurację PC, pierwszą Audio + HID, kandydatów mux + NCM i prognozę VP2. Dalej są bcdUSB, bcdDevice, deskryptor urządzenia i wszystkie dostępne konfiguracje z interfejsami, alt, adresami EP, kierunkiem, rodzajem, maksymalnym pakietem i interwałem. bcdDevice to rewizja USB. Model i wersję iOS można podać osobno ręcznie. Alt w raporcie oznacza dostępność, nie bieżący wybór.

Program korzysta z [odczytu deskryptorów koncentratora Windows](https://learn.microsoft.com/en-us/windows-hardware/drivers/ddi/usbioctl/ns-usbioctl-_usb_descriptor_request). Pobiera całe bloki konfiguracji do 8192 B, pokazuje pola standardowe i typowe deskryptory klasowe USB Audio, HID i CDC. Dla bcdUSB od 2.01 próbuje odczytać BOS. Brak BOS nie przerywa pomiaru. Wypisuje tylko typy i długości capabilities. Pomija identyfikatory kontenerów, nieznane dane, napisy urządzenia, numer seryjny, MAC i dane parowania. Bez żądań vendor, otwierania interfejsu telefonu i zapisu logu.

Oczekiwane zakończenie to `Apple devices parsed 1, incomplete hubs 0`. Przy braku telefonu, wielu urządzeniach, błędzie albo nieoczekiwanym pytaniu przerwij. Przekaż prywatnie tylko tabelę konfiguracji, endpointów, deskryptory klasowe i status BOS. Nie publikuj surowego zrzutu. Odczyt nie włączy trybu 4. Osobnym bezpiecznym punktem odniesienia jest zachowanie zwykłego fabrycznego iPoda po podłączeniu i odłączeniu na postoju, bez nośnika startowego i aplikacji projektu.

## Oddzielna przyszła próba aktywna · BLOCKED

Tylko po potwierdzeniu modelu i iOS, odrębnej zgodzie właściciela i zweryfikowaniu metody przywrócenia połączenia. Potrzebny izolowany PC z legalnym dostępem do EP0, bez zajętych interfejsów lub konkurencyjnego przełączania trybu, bez synchronizacji lub trwających transferów. Jeśli wymagałoby to wymiany sterownika, zatrzymania usługi albo zmiany zaufania, przerwij. Nie ma w projekcie narzędzia wysyłającego to żądanie do sprzętu.

1. Zachowaj prywatny odczyt bazowy. Upewnij się, że poprzednie uchwyty są zamknięte i telefon można bezpiecznie odłączyć.
2. Zatwierdzone narzędzie laboratoryjne mogłoby jednorazowo zażądać trybu 4 według [planu](P04-USB.md). Oczekuj zaniku i powrotu urządzenia. Ryzyko obejmuje przerwanie transmisji, utratę sieci, brak powrotu i zawieszenie telefonu. Nie ponawiaj żądania ani nie próbuj innych trybów.
3. Po powrocie wystarczy ponownie odczytać deskryptory. Zapisz tylko klasy, Union i endpointy nowych konfiguracji. Nie wybieraj ich aktywnie, nie paruj, nie uruchamiaj CarPlay.
4. Zamknij narzędzie, odłącz przewód i podłącz normalnie. Porównaj raport z bazą oraz sprawdź zwykłe działanie. Odłączenie zwykle przywraca początkowy tryb, brak gwarancji dla tego telefonu. Przy braku powrotu przerwij i skorzystaj z instrukcji Apple dla konkretnego modelu. Bez resetowania portu przez program, przywracania ustawień lub prób na VP2.
