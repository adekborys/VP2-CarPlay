# Plan
- [x] Inicjalizacja dokumentacji.
- [x] P01: [analiza źródeł, pakietu 13.00.80.01 i testy hosta](research/P01-results.md).
- [x] P02 (host): [kompilacja CF, aplikacja diagnostyczna v0.1, kontrakty, analiza bibliotek i emulacja ARM926](research/P02-results.md).
- [ ] P02 (natywne ABI): uzyskać potwierdzenie SDK CE 6.0 ARMV4I i akceptowanego formatu PE przed użyciem natywnych modułów na urządzeniu.
- [x] P02B: [AutoKit ARM, port Santa Fe i Grandeur, porównanie dekoderów, emulacja ARM926 i symulacja USB](research/P02B-results.md).
- [x] P02B: statyczna weryfikacja fabrycznych przypisań USB w boot.hv i default.hv oraz symulacja odczytu deskryptorów bez zajmowania interfejsu.

## P02C i kolejne etapy

Celem jest przewodowy CarPlay przez fabryczne USB VP2 z 13.00.80.01, bez dodatkowego sprzętu. [Szczegóły P02C](research/P02C-results.md).

- [x] P02C. Ustalić fabryczne przypisania Apple i ICI1, skompilować moduły NBT do obiektów ARM, sprawdzić symulacje oraz odtwarzanie obrazu i dotyk w ARM926. Przygotować źródła wariantu diagnostycznego RealVNC.
- [x] P03, część offline. [Analiza IPDHID, IPDSvc i startu](research/P03-results.md), diagnostyka usług CF, odczyt USB na PC i wariant dla laboratorium CE, integracja NCM, lwIP, plist i dekodera w PE 0x1c2.
- [ ] P03, pierwsza próba. Uzyskać potwierdzoną procedurę odzyskiwania i zgodę właściciela. Zmierzyć zachowanie fabrycznego iPoda oraz porównać deskryptory na PC. Równoczesna obserwacja usług na VP2 wymaga zwolnienia portu bez wyjmowania nośnika działającego programu.
- [ ] P03a. Uzyskać dokumentację OEM dotyczącą USBCheckConfiguration, dostępu do EP0, wyboru konfiguracji i współdzielenia interfejsów. Sprawdzić usbmux i NCM w jednej konfiguracji, alternatywne ustawienie danych, rozłączenie i ponowną enumerację. Zbudować DLL w izolowanym CE 6.0 ARMV4I z DDK i zweryfikować ABI. Nie instalować na VP2.
- [x] P03B, [część offline](research/P03B-results.md). Sprawdzić BetterTools, wybór konfiguracji 2, tablicę USBD, kolizje endpointów, TLS przez mux oraz TCP z RTSP przez NCM. Przygotować pakiet diagnostyczny.
- [ ] P03B, sprzęt. Uzyskać oznaczenie płyty i potwierdzenie układu Apple od OEM, wersję protokołu oraz uprawnienia i zasady współdzielenia z IPDSvc. Przestrzegać [warunków próby](docs/P03B-proba.md).
- [x] P04, pomiar właściciela. Konfiguracja 2 zawiera Audio + HID. W dostępnych czterech konfiguracjach brak wspólnego mux i CDC-NCM. Bluetooth i zmiana utworów działają.
- [x] P04, [część offline](research/P04-results.md). Model trybu 4 i NTB16, minimalna DLL w ARM926, test TLS, mux, SYN, TCP, RTSP, obrazu, HID, miksowania i ponownego połączenia.
- [x] P04, uzupełnienie. [Właściciel podał model, iOS, BOS i endpointy](docs/P04-USB.md).
- [ ] P04, integracja. Zweryfikować klienta i anulowanie transferów w izolowanym CE6. Uzyskać uprawniony broker Apple, zaufanie iOS bez trwałego zapisu na radiu, pełny iAP2 i AirPlay, szyfrowane kanały, audio rozmów i synchronizację.

## P05 · fabryczne USB na 13.00.80.01

- [x] P05A. [Ocena Windows i narzędzie właściciela](research/P05A-results.md). Historyczny WinUSB na MI_01. Aktywna próba wyłącznie decyzją właściciela, wynik nieznany.
- [x] P05B, [prototyp laboratoryjny](research/P05B-results.md). Skompilować transport WinCE ARM, sprawdzić EP0, bulk, CDC-NCM, odłączenie i ponowną enumerację oraz wymianę ramek z NBT w ARM926.
- [ ] P05B, sprzęt. Ocenić wynik właściciela, nowe konfiguracje, Union, pary bulk i powrót do stanu bazowego. Przy blokadzie Windows ocenić izolowany Linux Live. Dla VP2 potwierdzić z OEM dostęp do EP0, właścicieli interfejsów i wybór po ponownej enumeracji mimo reguły 2.
- [ ] P05C. Potwierdzić u OEM wersję i dozwolone funkcje fabrycznego układu Apple, współdzielenie z IPDSvc i uprawnienia dla iAP2 i AirPlay. Udokumentować decyzję o możliwości integracji bez ingerencji w usługi.
- [ ] P05D. Udokumentować i przećwiczyć na izolowanym stanowisku odzyskiwanie, wyjście, zwolnienie portu i jednorazowy start z RAM. Dopiero po zgodzie właściciela i potwierdzeniu odzyskiwania sprawdzić na postoju HMI, kamerę, pamięć, opóźnienia i dekodowanie.
- [ ] P06. Zweryfikować przewodowy CarPlay z zablokowanym iPhone’em, Mapami lub Waze, dotykiem, komunikatami nawigacji, rozmowami i mikrofonem. Sprawdzić odłączenie kabla oraz powrót do OEM.

## Rezerwa wstrzymana

Zachować [P02B](research/P02B-results.md), [procedurę PC](docs/P02B-bench.md) i [notices](NOTICE-P02B.md). Wznowienie prac nad Carlinkit lub AutoKit dopiero po wykazaniu technicznej niemożliwości wariantu bezpośredniego.
