# P05C · Diagnostyka Apple na VP2 13.00.80.01

**STOP dla samochodu.** Nie wkładaj do VP2 pendrive’a z plikami projektu. Nie uruchamiaj EXE, AutoLaunch, Enhance ani UsbInspect. Nie odłączaj nośnika działającego programu. Nie ma zweryfikowanej procedury awaryjnego powrotu. Właściciel zakończył pomiar fabrycznego iPoda. Nie trzeba powtarzać ani tego pomiaru, ani próby Windows. Nie zmieniaj sterowników. Linux Live odłożony.

Właściciel może poprosić serwis o potwierdzenie wariantu płyty z dokumentacji, oznaczenia kontrolera Apple, obsługiwanych usług oraz procedury odzyskiwania dla tej wersji. Bez otwierania radia. Nie publikować VIN, numerów seryjnych ani logów. [Zakres pytań do OEM](../research/P05C-results.md#warunki-przejścia).

## Pliki prywatne na PC

| Plik | Przeznaczenie |
|---|---|
| `local/p05c/HOLD/VP2Apple.exe` | Natywny wariant ARM/Thumb dla CE 6.0. Sześć stron jednego odczytu, ręczne odświeżenie i opcjonalny zapis. |
| `local/p05c/HOLD/VP2ServicesP05C.exe` | Rozszerzenie VP2Services dla .NET CF 3.5, IL. Jedenaście stron, bez zapisu. Uruchamiać osobno. |
| `local/p05c/blank/REPORT.TXT` | Pusty formularz z jednym nagłówkiem ASCII i CRLF, 27 B. Nie jest wynikiem pomiaru. |

[Budowa i skróty plików](../research/P05C-results.md#odtworzenie). Programy nie są częścią aktualizacji. Nie zawierają klienta P05B. Żaden nie identyfikuje samodzielnie wersji pakietu VP2.

## Wyłącznie dla przyszłego izolowanego stanowiska

Poniżej opis obsługi po dopuszczeniu startu przez operatora OEM. Nie przygotowano polecenia AutoLaunch. Potrzebny jest zatwierdzony, jednorazowy start na równoważnym CE 6.0 z 13.00.80.01, bez trwałego zapisu, ze znaną metodą zakończenia procesu niezależną od UI i USB. Najpierw potwierdzić na stanowisku zasady dostępu, wersję, pamięć, priorytet kamery, standardowy HMI, kontrolę dźwięku i odzyskiwanie.

1. Uruchomić tylko jeden program przez zatwierdzony mechanizm serwisowy. Najpierw sprawdzić **EXIT** w prawym górnym rogu i powrót do HMI. Oba warianty reagują też na dostarczone Back/Escape i dezaktywację. ARM zamyka okno po 90 s od wejścia w pętlę, CF po 90 s bezczynności. Blokujące wywołanie systemowe może zatrzymać UI i timer. Nie ma niezależnego nadzorcy.
2. W wariancie ARM **Next** zmienia stronę, **Refresh** ponawia odczyt i wraca na pierwszą. W CF użyć **Prev** od strony System, aby przejść do Connection evidence, ponownie **Prev** dla Apple media i kolejny raz dla Device Manager. Ponowne wejście odświeża stronę. Środkowy przycisk CF służy do wzorca ekranu.
3. `mapped` oznacza widoczność modułu przez GetModuleHandleW w kontekście procesu, `file` widoczny plik w Windows, `listed` dopasowanie [FindFirstDevice](https://learn.microsoft.com/en-us/previous-versions/windows/embedded/aa447798%28v%3Dmsdn.10%29). `unseen/?` obejmuje też odmowę i nieobsługiwane wyszukiwanie. Przy `close error` zakończyć. IHD* to poszlaka obecności klienta iPoda. HID* może należeć do innego urządzenia. IPD1 i ICI1 mogą istnieć bez telefonu. `unknown` nie oznacza braku połączenia. RAM i przestrzeń wirtualna (VA) w KiB to migawka systemowa, bez gwarancji dostępności ciągłego bufora.
4. Obserwacja telefonu wymaga uruchomienia z potwierdzonej pamięci ulotnej, bez otwartych plików na nośniku i z portem zwolnionym zgodnie z dokumentacją OEM. Wówczas porównać IHD* przed podłączeniem, w trakcie i po odłączeniu na ekranie. Bez zgody na takie warunki zakończyć na obserwacji bez telefonu. Nie używać huba. Nie wyjmować pendrive’a, aby zrobić miejsce dla telefonu.
5. **Zapis tylko w osobnej próbie z nośnikiem**. Operator musi niezależnie potwierdzić, że `\Hard Disk` to przeznaczony do zapisu pendrive. To założenie stanowiska, sama nazwa i nagłówek tego nie dowodzą. Na PC umieścić tylko pusty formularz jako `VP2-P05C\REPORT.TXT` na tym nośniku. Żadnego AutoLaunch ani plików aktualizacji. Po autoryzowanym starcie ARM dotknąć **Save**, potem **Confirm** po lewej, aby dopisać wyświetloną migawkę. **Cancel** anuluje. Program nie tworzy katalogów ani plików, otwiera wyłącznie istniejący plik, sprawdza długość i nagłówek, dopisuje przez ten sam uchwyt i żąda opróżnienia buforów. Brak alternatywnej ścieżki. Po jednej próbie odświeżanie i zapis są zablokowane. Przy **Failed** plik może być niepełny. Nie ponawiać. **Saved** wymaga późniejszej weryfikacji na PC.
6. Zakończyć, potwierdzić zniknięcie procesu i zamknięcie uchwytów przed dozwolonym wysunięciem. Sprawdzić HMI, kamerę, audio, telefon, przyciski i ponowną obsługę iPoda. Przy zawieszeniu lub utracie funkcji użyć wyłącznie uprzednio sprawdzonej procedury OEM. Bez zgadywania kombinacji klawiszy i odcinania zasilania. Zachować raport prywatnie.

## Dlaczego bez AutoLaunch

[Enhance](https://github.com/moppeeer/enhance-uconnect-5/blob/71313886697011e7e798bfbb3edc43f553097cda/usb-autolaunch/README.md) bada inne wydanie. [P03](../research/P03-results.md#first-test-and-recovery--conditional-procedure) i [P04](../research/P04-results.md#factory-apple-service-and-first-launch) wykazały w 13.00.80.01 usługę ALA1, CreateProcessW, zapis licznika i pętlę oczekiwania. Sekunda jest odstępem odpytywania. Brak potwierdzenia dopuszczenia EXE, startu z RAM, bezpiecznego wysunięcia, limitu oczekiwania na proces i niezależnej procedury odzyskania radia. Instalator Enhance zapisuje pliki na stałe. Nie używać.
