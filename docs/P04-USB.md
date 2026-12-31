# P04 · Tryb USB iPhone’a i wybór konfiguracji

## Aktualizacja P05C · 31.12.2026

Citroën Jumper 2017, Continental Uconnect VP2 z TomTom, **13.00.80.01**, iPhone 15 Pro Max USB-C, iOS **27.2.1**. Właściciel potwierdził rozpoznanie jako iPod przez oryginalny port USB, muzykę, okładkę, wykonawcę, tytuł, czas odtwarzania, zmianę utworów z kierownicy, sterowanie z radia i słyszalne komunikaty Google Maps. Analogiczne funkcje działają przez Bluetooth. Obserwacje nie identyfikują protokołu iAP, aktywnej konfiguracji VP2, CDC-NCM ani uwierzytelniania CarPlay.

[Windows P05A](../research/P05A-results.md) zakończył się na otwarciu MI_01 z Win32 50 dla 0 i 3. Nie wysłano MODE4. Nie powtarzać diagnostyki. Poniżej stan z wcześniejszych etapów.

## Pomiar właściciela · PASS

Windows, fizyczny telefon, `.\local\p03\AppleHubPC.exe --apple-pc`. VID **05AC**, PID **12A8**, konfiguracja aktywna **4**, pierwsza Audio + HID **2**, wspólna usbmux + standardowe CDC-NCM **brak**. Jeden koncentrator, jedno urządzenie Apple odczytane, zero niekompletnych koncentratorów. Program wyliczył dla VP2 wartość **2**. Szczegóły uzupełnił właściciel w P05A.

| Konfiguracja | Liczba interfejsów | Interfejs | Alt | Klasa/podklasa/protokół (hex) | Endpointy |
|---|---:|---:|---:|---|---:|
| 1 | 1 | 0 | 0 | 06/01/01 | 3 |
| 2 | 3 | 0 | 0 | 01/01/00 | 0 |
| 2 | 3 | 1 | 0 | 01/02/00 | 0 |
| 2 | 3 | 1 | 1 | 01/02/00 | 1 |
| 2 | 3 | 2 | 0 | 03/00/00 | 1 |
| 3 | 2 | 0 | 0 | 06/01/01 | 3 |
| 3 | 2 | 1 | 0 | FF/FE/02 | 2 |
| 4 | 3 | 0 | 0 | 06/01/01 | 3 |
| 4 | 3 | 1 | 0 | FF/FE/02 | 2 |
| 4 | 3 | 2 | 0 | FF/FD/01 | 0 |
| 4 | 3 | 2 | 1 | FF/FD/01 | 2 |
| 4 | 3 | 2 | 2 | FF/FD/01 | 2 |

**Fizyczny VP2, relacja właściciela · PASS** dla odtwarzania muzyki z iPhone’a przez Bluetooth i zmiany utworów z radia. **NOT TESTED ON HARDWARE** dla muzyki przez USB, wyboru konfiguracji na radiu i CarPlay. Bluetooth nie rozstrzyga tych trzech kwestii.

## P05A · szczegółowy pomiar właściciela przed negocjacją

iPhone 15 Pro Max, USB-C, iOS **27.2.1** według właściciela. Windows PC, **05AC:12A8**, bcdUSB `0210`, bcdDevice `1602`, EP0 maxPacket 64 B. BOS 70 B, typ hex i długość w bajtach `02/7`, `05/28`, `03/10`, `0A/20`. Cztery konfiguracje, aktywna **4**, bez błędów diagnostyki. Numery EP w hex, kierunki względem hosta. Ostatnia kolumna podaje surowe bInterval.

| Konfiguracja | Funkcja | Endpointy | Typ | maxPacket | bInterval |
|---|---|---|---|---:|---:|
| 1 | PTP | OUT 02, IN 81 | bulk | 512 B | 0 |
| 1 | PTP | IN 83 | interrupt | 64 B | 10 |
| 2 | AudioStreaming alt 1 | IN 81 | isochronous | 192 B | 4 |
| 2 | HID | IN 83 | interrupt | 64 B | 1 |
| 3, 4 | usbmux FF/FE/02 | OUT 04, IN 85 | bulk | 512 B | 0 |
| 4 | Apple Ethernet FF/FD/01, alt 1 i 2 | OUT 05, IN 86 | bulk | 512 B | 0 |

PTP występuje też w konfiguracjach 3 i 4. Właściciel podał szczegóły EP PTP dla 1 oraz bInterval 0 dla wszystkich transferów bulk. Nie przypisujemy pozostałym PTP adresów przez analogię. Znamy dostępne alt, bieżący wybór pozostaje nieznany. Brak standardowego CDC-NCM w tym stanie. [Próba trybu 4 na PC](../research/P05A-results.md) pozostaje niewykonana.

## Interpretacja źródeł · PARTIAL

- 06/01/01 to interfejs obrazowania PTP. W konfiguracji 2 występują AudioControl, AudioStreaming z jednym endpointem w alt 1 oraz HID. Ten układ pasuje do fabrycznego iPoda. Brak tu transportu wymaganego przez NBT.
- [usbmuxd](https://github.com/libimobiledevice/usbmuxd/blob/362d747bf7cb63b68900729a62452df9d1a49e68/src/usb.c) rozpoznaje FF/FE/02 jako Apple USB Multiplexor. Po potwierdzeniu pary bulk służy m.in. do rozmowy z lockdown. [libusbmuxd](https://github.com/libimobiledevice/libusbmuxd/blob/9e277ffea2f43d95e1c39af5a181958547b88592/src/libusbmuxd.c) udostępnia klienta demona. [libimobiledevice](https://github.com/libimobiledevice/libimobiledevice/blob/d575e482df84eab43d84cbd8670e63892992bd20/src/lockdown.c) oddziela parowanie, StartSession i StartService. Sama enumeracja nie oznacza zaufania.
- [Linux ipheth](https://github.com/torvalds/linux/blob/f69035c81d74357401522b7e4275fa6d7f482a85/drivers/net/usb/ipheth.c) rozpoznaje FF/FD/01 jako Apple USB Ethernet. Alt 0 w pomiarze nie oferuje endpointów danych. Linux wybiera **alt 1**. Dla alt 2 widzimy też dwa endpointy. [Opublikowany przykład](https://theapplewiki.com/index.php?title=IOS_USB_device_modes&oldid=289041) pokazuje te same adresy bulk dla 1 i 2. Funkcja odróżniająca alt 2 pozostaje nieustalona. ipheth osobnym żądaniem włącza odbiór bloków podobnych do NTB. Brakuje standardowych deskryptorów CDC tej funkcji. Nie przypisywać alt 2 znaczenia NCM.
- [Linux cdc_ncm](https://github.com/torvalds/linux/blob/f69035c81d74357401522b7e4275fa6d7f482a85/drivers/net/usb/cdc_ncm.c) ma też wpisy Apple zależne od numeru interfejsu. Wiązanie wymaga analizy deskryptorów funkcji, w tym Union lub w pewnych przypadkach IAD. Numer 2 ani PID 12A8 nie wystarcza. P04 wymaga kontrolera 02/0D, jawnego Union do sąsiedniego 0A, osobnych adresów i jednoznacznych par bulk. To ograniczony profil lab. Brak dopasowania nie wyklucza innych układów USB.

### Różne generacje

[Zestawienie empiryczne, rewizja 289041](https://theapplewiki.com/index.php?title=IOS_USB_device_modes&oldid=289041) rozróżnia tryby początkowe 0/1 o czterech konfiguracjach, tryb 2 z Valerią, 3 z NCM w konfiguracji 5, 4 dodający konfigurację 6 i 5 z samym NCM Direct. Wersje iOS mogą się różnić. Zgłoszono brak trybu 4 na iPhone 5 z 10.3.4 i iPhone 6 z 12.5.7, a także zawieszenia po trybie 3. Na XS Max i 15 Pro Max z 17.5.1 zgłoszono obsługę trybu 4. To obserwacje innych użytkowników. [NBT](https://github.com/valinet/nbt-aacp/blob/8335a3a701dc3208a65b350b2723714e38d8bf9a/src/carplay/cp_usb.c) osobno odnotowuje sześć konfiguracji na 15 Pro Max oraz potrzebę jawnego NTB16 w późniejszym przypadku. Funkcja guess_mode z usbmuxd rozpoznaje 6 konfiguracji jako wskazówkę trybu 4. Cztery konfiguracje u właściciela nie ustalają numeru trybu ani wersji systemu.

## Model offline · PASS

**Tryb 4 i konfiguracja 4 to różne operacje.** [NBT](https://github.com/valinet/nbt-aacp/blob/8335a3a701dc3208a65b350b2723714e38d8bf9a/src/carplay/cp_usb.c), [CIC](https://github.com/wdijahah/bmw-cic-mmi/blob/bc395d9ae39124113efd65e2b0f1524db728eba4/cpl/src/cic/usb_qnx.c) i [xcertplay](https://github.com/shilapi/xcertplay/blob/1298fb35e29ee30e7bd849cb0e751b52aa22a13f/shared/src/main/java/com/shilapi/xcertplay/transport/IphoneUsbHost.kt) zgadzają się co do żądania. CIC dodatkowo odczytuje 4 bajty przez 0x45. Odpowiedź ma charakter diagnostyczny. NBT i CIC wybierają najwyższą pasującą konfigurację. P04 nie przenosi zatrzymywania usług, odzyskiwania kontrolera QNX ani przejmowania interfejsów.

[UsbModePlan](../src/Diagnostic/UsbModePlan.cs) tworzy w pamięci kolejne pakiety SETUP. Nie jest połączony z czytnikiem PC ani DLL. [Scenariusz](../tools/P04Mode.cs) odtwarza układ klas właściciela. Pozostałe pola, endpointy, wyłączność, generacje, czasy i konfiguracje 5/6 są syntetyczne.

1. Sprawdź pełny zestaw, zgodę na wyłączność i pary bulk. Jeśli jest użyteczna konfiguracja, pomiń zmianę trybu. Jeśli jest mux bez NCM, planuj raz `C0 52 00 00 04 00 01 00`. To vendor/device, kierunek IN, wartość 0, indeks 4, długość 1. Kierunek IN nie gwarantuje braku skutków ubocznych. NBT ustawia limit żądania 1 s.
2. Odrzuć poprzednie uchwyty. Wymagaj usunięcia, nowej generacji na tej samej kontrolowanej ścieżce i świeżych deskryptorów. Model dostaje numer generacji od symulatora i ma 3 s na zmianę. Brak powrotu, powtórna stara generacja lub nadal brak NCM kończą próbę. Bajt odpowiedzi nie daje sukcesu.
3. Wybierz najwyższą pasującą wartość bConfigurationValue. Scenariusz 5 i 6 wybiera 6. Gdy aktywna jest 2, model wystawia SET_CONFIGURATION i wymaga potwierdzenia nowego stanu. Rzeczywisty host musi odbudować obiekty urządzenia złożonego. Ponowna enumeracja może ponownie wybrać 2 według [reguły VP2](../research/P03B-results.md#factory-selection-and-coexistence).
4. Dla nieaktywnego alt 0 zaplanuj GET_NTB_PARAMETERS (A1/80, 28 B), przy obu formatach SET_NTB_FORMAT (21/84, NTB16), następnie SET_NTB_INPUT_SIZE (21/86, do 16 KiB). Model ogranicza się do symetrycznych pakietów 64/512 B, parametrów podziału 4/0 i wyrównania 4. Odrzuca wyłącznie NTB32. Zaplanuj SET_INTERFACE dla danych alt 1. Wymagaj ponownego potwierdzenia konfiguracji, endpointów i alt. Dopiero wtedy przekaż wielkości pakietów do [testu sesji](P04-session.md).
5. Odłączenie kończy generację. Nowa sesja wymaga nowego skanu. Żaden z etapów nie dowodzi, że VP2 udostępnia EP0, prawidłowy MAC, powiadomienia łącza lub bezpieczny mechanizm zmiany konfiguracji.
