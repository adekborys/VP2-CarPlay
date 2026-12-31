# P05B · Natywny transport USB dla WinCE

31.12.2026 · baza `3d59690ba7103706106d80a1b8d5b207528856ce` · Citroën Jumper 2017, Continental Uconnect VP2 **13.00.80.01**, Windows Embedded CE 6.0, ARM926EJ-S / ARMV4I. Wyłącznie fabryczny port, bez adaptera.

**Gotowy do dalszej integracji w laboratorium. Wdrożenie na VP2 zablokowane.** W emulatorze ARM kod NBT wymienił ramki w obu kierunkach przez skompilowaną DLL i symulowane USBD. Brak próby USB na telefonie i radiu. Nie instalowano sterownika ani nie zmieniano konfiguracji systemu. Zakres kończy się na P05B.

## Aktualizacja z P05C · 31.12.2026

[P05A na rzeczywistym PC](P05A-results.md) zatrzymało się na CreateFileW z błędem 50 dla obu trybów współdzielenia, przed MODE4. Linux Live odłożony. [Fabryczny iPod na radiu działa](P05C-results.md). Nie zmienia to zakresu wcześniejszej emulacji ani statusu sterownika.

## Co zmierzono, a co zasymulowano

[Pomiar właściciela](../docs/P04-USB.md) obejmuje iPhone 15 Pro Max USB-C, iOS 27.2.1, 05AC:12A8, bcdUSB 0210, bcdDevice 1602, EP0 64 B, BOS 70 B i cztery konfiguracje. Na PC aktywna 4, Audio + HID w 2. Mux FF/FE/02 w 3 i 4 ma OUT 04 / IN 85. Apple Ethernet FF/FD/01 w 4 ma alt 0 bez danych oraz alt 1 i 2 z OUT 05 / IN 86. Bulk 512 B. Bieżący alt nieznany. Brak standardowego CDC-NCM. BOS nie służy do wyboru pipe.

[P05A](P05A-results.md) wykazało historyczny WinUSB na MI_01. Brak wyniku aktywnego żądania, nowych konfiguracji i powrotu po odłączeniu. Konfiguracja 4 nie określa trybu telefonu. Program P05A pozostaje oddzielny. W symulacji odtworzono zmierzone klasy, alt i pary. Nieznane pola PTP w 3/4 i część pól Audio/HID są sztuczne. Dodatkowe wartości **6 i 9**, zmiana adresów i alt 3 są wyłącznie danymi testowymi.

## Sterownik i granice ABI

[Typy CE32](../native/UsbCe.h) i [transport](../native/UsbTransport.c) korzystają z [dowodów P04](P04-results.md#factory-contracts--static-partial) i [P03B](P03B-results.md#usb-layout-and-binary-evidence). Statycznie sprawdzono dodatkowo w usbd.dll odczyt SETUP z wejściowego SP przy +2214, warunek braku callbacku i flagi 0x100 przy +228c oraz budowę GET_INTERFACE i odczyt dwóch argumentów stosu przy +36a4. Przesunięcia dotyczą sekcji kodu. Weryfikacja deklaracji na podstawie [usbdi.h](https://github.com/MelonameDaBlueKid/WindowsCE-BetterTools/blob/3e9c58f8e79fb12511a79c519f46cb52e3fd2e8e/ce6-ddk/INC/usbdi.h) i [usbtypes.h](https://github.com/MelonameDaBlueKid/WindowsCE-BetterTools/blob/3e9c58f8e79fb12511a79c519f46cb52e3fd2e8e/ce6-ddk/INC/usbtypes.h). Bez kopiowania nagłówków lub uruchamiania OEM. Sprawdzenia kompilatora obejmują rozmiar tablicy 172 B, SETUP 8 B, urządzenie 32 B, konfigurację 32 B, interfejs 28 B i położenie używanych slotów.

| Offset USB_FUNCS w bajtach | Użycie |
|---|---|
| 52, 68 | GetDeviceInfo i GET_DESCRIPTOR przez EP0. Sprawdzenie VID, EP0, liczby konfiguracji i aktywnej wartości. Dwa odczyty konfiguracji według indeksu, najpierw 9 B, potem ograniczone wTotalLength. |
| 60, 64, 56 | GET_INTERFACE, SET_INTERFACE i wyłącznie żądania klasowe NTB. Bez wysyłania 0x52, SET_CONFIGURATION lub ogólnego przekazywania SETUP z aplikacji. |
| 92, 104, 116 | OpenPipe i ClosePipe, osobne pary bulk OUT/IN, rozmiar i kierunek z deskryptora. Odmowa drugiego otwarcia zwalnia pierwszy pipe. |
| 128, 132, 140, 144 | IsTransferComplete przed GetTransferStatus, weryfikacja błędu USB i liczby bajtów, AbortTransfer z NO_WAIT, CloseTransfer po zakończeniu. |

[Parser](../native/UsbProfile.h) rozróżnia indeks i bConfigurationValue. Wybiera najwyższą wartość zgodną z profilem jako informację. Otwiera tylko aktywną. Odrzuca powtórzenia, ucięte rekordy, konflikt adresów między interfejsami i niejednoznaczne pary. Profil laboratoryjny dopuszcza do 16 konfiguracji, numery interfejsów 0–31, alt 0–7 po bazie oraz symetryczne pary 64 lub 512 B. Nie obsługuje wszystkich legalnych układów USB. Dla Apple Ethernet zapisuje tylko obserwacje.

NCM wymaga mux, kontrolera 02/0D i Union wskazującego sąsiedni interfejs 0A, pustego alt 0 i jednej pary danych na niezerowym alt. Po potwierdzeniu alt 0 sprawdza GET_NTB_PARAMETERS, obsługę NTB16, minima 2048 B i układ 4/0/4. Przy obu formatach wybiera NTB16, ustawia NTB input do 16 KiB, wybiera alt z deskryptora i ponownie sprawdza alt, profil i aktywną konfigurację. Niezgodność zatrzymuje otwieranie. Brak obsługi powiadomień o łączu, pozyskania MAC i potwierdzonej procedury przywrócenia alt na urządzeniu.

## Interfejs aplikacji i własność

- [USBDeviceAttach](../native/UsbAttach.s) nadal zeruje fAcceptControl i odmawia przejęcia. Nie rejestruje klienta. Eksport VP2Transport przyjmuje [stan i polecenie](../native/UsbTransport.h) od jednego zaufanego wykonawcy w tej samej przestrzeni adresowej. BEGIN wymaga wyzerowanego stanu, rosnącej generacji, wiarygodnej tablicy i zegara. OPEN_MUX i OPEN_NCM wymagają osobnych uprawnień dla odpowiednich interfejsów. W emulatorze to syntetyczna maska. Nie stanowi mechanizmu autoryzacji OEM.
- Jeden transfer naraz. Osobny, stabilny stan 19 540 B zawiera bufor 18 432 B. Bez alokacji sterty, bez przekazywania bufora aplikacji do USBD. Krótkie IN są dozwolone, OUT musi być pełne. Przy pakiecie 64 B odczyt do 4096 B zgodnie z NBT. Timeout 1–60 000 ms dotyczy pojedynczego transferu, wymaga działającego zegara i powrotu z wywołań USBD. Zegar obsługuje przepełnienie 32 bitów. Brak gwarancji czasu wykonania samej funkcji OEM.
- CANCEL, REMOVED lub timeout kończą sesję. Jedna próba anulowania. Wywoływać END do OK, także po błędzie. DRAINING zatrzymuje pamięć i uchwyty do potwierdzonego zakończenia. QUARANTINE po nieudanym zamknięciu zabrania ponownego użycia lub zwolnienia stanu. Po prawidłowym END pozostaje wyłącznie numer generacji. Nowy BEGIN ponownie odczytuje wszystkie deskryptory. Usunięcie i przybycie zgłasza symulator. Nie podłączano niezweryfikowanego cyklu powiadomień OEM.
- [Adapter NBT](../src/Direct/usb_ce_nbt.h) dostarcza usb_xfer, usb_gone, ncm_send_fn i przekazanie do ncm_input. [Program ARM](../tools/p05b_nbt.c) używa oryginalnych mux_send, mux_frame, link_output, block_in i ncm_input. Po obu stronach USB działa pętla pamięciowa. Jednowątkowy model, bez pełnego lwIP, procesu aplikacji CE i mapowania buforów IOCTL. Timeout zamyka sesję, podczas gdy QNX może pozostawić odczyt do następnego wywołania. Nowa sesja wymaga świeżego stanu NBT.

## Kompilacja i wyniki

[Budowa](../tools/p05b.py) rozszerza [linker P04](../tools/p04_driver.py). GNU devkitARM GCC, ARMv4T Thumb z interworking i soft float, kod testowy NBT w ARM. GNU WinCE as/ld z P02. Jak w P04 korygowany Machine 0x1c0 → 0x1c2, zerowana stara suma PE i dla powtarzalności dwa znaczniki czasu. Brak bezwzględnych relokacji ELF w osadzonym kodzie Thumb.

| Artefakt prywatny | Wynik |
|---|---|
| local/p05b/UsbInspect.dll | PE32 ARM/Thumb 0x1c2, CE subsystem 9 v6.0, **9 838 B**, obraz 28 672 B, 3 HIGHLOW, 0 importów, eksporty USBDeviceAttach, VP2LastObservation, VP2Transport |
| SHA-256 DLL | `153aa9202051e2a8ba52b77d7b7f346a8282f72f045861b706362a793b538fa2` identyczny w dwóch kolejnych kompilacjach |
| transport.bin, nbt.bin | 3 876 B kodu transportu w DLL oraz osobno 3 140 B obrazu testowego ARM bez BSS |

[Unicorn ARM926](../tools/p05b_emulate.py) **PASS** przy 0x10000000 i po relokacji do 0x31000000.

- Wywołania ARM i Thumb, powrót do właściwego stanu, r4–r11 i SP, argumenty w rejestrach i na stosie, wejście DLL, odmowa przejęcia, błędny rozmiar tablicy, brak slotu, obcy VID.
- P05A, konfiguracja 2 bez mux, brak zgody na interfejs, konflikt EP, wadliwe długości, błędny Union, NTB32-only, inny alt lub zmiana adresu po SET_INTERFACE. Pierwsza wadliwa próbka miała niespójną długość już w symulatorze. Poprawiono próbkę, aby sprawdzała odrzucenie uszkodzonego rekordu przez kod ARM.
- Control IN/OUT, dynamiczne pipe, odczyty częściowe, limit pełnej prędkości, pełny zapis, odrzucenie zbyt długiego wyniku przed kopiowaniem, błędy otwarcia, zgłoszenia i statusu. Ramka mux 500 B i NTB16 512 B z jednym bajtem dopełnienia wróciły fragmentami do parserów NBT. Sprawdzono treść 484 B.
- Timeout EP0 i bulk przez zawinięcie zegara, anulowanie, odłączenie podczas IN z odmową anulowania, opóźnione zakończenie, zakaz starej generacji, ponowny skan, odmowa zwolnienia po błędzie zamknięcia, kontrola granic pamięci i bilansu uchwytów. Bez testów innych podsystemów.

## Blokady na VP2

**NOT TESTED ON HARDWARE.** Brak potwierdzenia loadera CE6, wartości struktur w działającym systemie, dozwolonego wiązania klienta, dostępu do EP0, własności interfejsów i ważności uchwytów podczas odłączenia. IPDHID, USBHID oraz potencjalny klient MTP pozostają nietknięte. [Jacinto wybiera indeks konfiguracji](P03B-results.md#factory-selection-and-coexistence). Po ponownej enumeracji host może znów wybrać wartość 2. Brak potwierdzonego kontraktu zmiany konfiguracji całego urządzenia z odbudową powiązań OEM. Bez bezpośrednich wywołań HCD, instalatora, rejestru, czytnika PC i żądań do fizycznego USB.

## Odtworzenie i autorstwo

Windows, [lokalny zestaw GNU WinCE i Unicorn z P04](P04-results.md#reproduction), czyste [źródła NBT z P02C](P02C-results.md#reproduction). Budowa i emulacja nie wymagają firmware. W katalogu repozytorium wykonać

```powershell
$env:VP2_ARM = 'C:/devkitPro/devkitARM'
.\local\py\python.exe -B tools/p05b.py
```

- [NBT](https://github.com/valinet/nbt-aacp/blob/6a31987b6458e061ff2603c204d737553919c083/NOTICE.md), Copyright (C) 2026 Valentin Radu. Required Notice: Copyright (c) 2026 the NBT Android Auto contributors. Przypięty kod CarPlay `6a31987b6458e061ff2603c204d737553919c083`, sprawdzony HEAD `8335a3a701dc3208a65b350b2723714e38d8bf9a`. [GPL-3.0-only](../src/Direct/COPYING). Bez kodu DSP i uprawnień BMW dla VP2.
- [RealVNC CEUSBKWrapper](https://github.com/RealVNC/CEUSBKWrapper/blob/36d347bc2ecb702a265231483ff9bdce3ac212ca/drv/UsbDevice.cpp) HEAD `36d347bc2ecb702a265231483ff9bdce3ac212ca`, Copyright (C) 2012–2013 RealVNC Ltd., Simon Haggett i Toby Gray. Adaptacja pobierania surowych konfiguracji, otwierania par i obsługi transferów do C z ograniczonym buforem i odpytywaniem.
- [libusb v1.0.23](https://github.com/libusb/libusb/blob/e782eeb2514266f6738e242cdcb18e3ae1ed06fa/libusb/os/wince_usb.c) `e782eeb2514266f6738e242cdcb18e3ae1ed06fa`, HEAD `949e64a5d4b5a660d723b8db88cdb618d18128ef`. Copyright © 2011–2013 RealVNC Ltd., © 2009–2010 Pete Batard. Michael Plante, Orin Eman i inni, wcześniejsze fragmenty Stephan Meyer, testy Xiaofan Chen. Adaptacja rozdziału SETUP i danych oraz kierunku transferu z wince_submit_control_or_bulk_transfer. UKW IN ma wartość 1, CE USBD IN używa 0x80. Bez linkowania bibliotek użytkownika Ukw, libusb i ich kodu aktywacji.
- Oba źródła RealVNC są dostępne na [LGPL-2.1-or-later](../native/COPYING.LESSER). Zmodyfikowane fragmenty w UsbTransport.c objęto GPLv3 zgodnie z §3 LGPL 2.1. Zachowano autorstwo. Bez gwarancji. Wyłącznie własne źródła i dokumentacja w Git, bez OEM i artefaktów kompilacji.
