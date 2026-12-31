# P05C · Fabryczna obsługa Apple i uwierzytelnianie

31.12.2026 · Citroën Jumper 2017 · Continental Uconnect VP2 z TomTom · tylko **13.00.80.01** · baza `029005aae05ce9dfc71a75acfee64b36f48d09aa`

**Wybór warunkowy B.** Zachować obsługę iPoda i tor audio OEM. Dla projekcji przewidzieć autoryzowaną usługę fabrycznego kontrolera oraz istniejący transport P05B z modułami NBT. Obie wymagane zgody techniczne pozostają niepotwierdzone. **Nie uruchamiać programu na radiu.** P05C kończy się na analizie i kompilacji. P05D nie rozpoczęto.

## Sprzęt właściciela

**Radio fabryczne.** Citroën Jumper 2017, Continental Uconnect VP2 z TomTom, **13.00.80.01**, iPhone 15 Pro Max USB-C, iOS **27.2.1**. Właściciel potwierdził rozpoznanie jako iPod przez oryginalny port USB, muzykę, okładkę, wykonawcę, tytuł, czas odtwarzania, zmianę utworów z kierownicy, sterowanie z radia i słyszalne komunikaty Google Maps. Analogiczne funkcje działają przez Bluetooth. Obserwacje nie identyfikują protokołu iAP, aktywnej konfiguracji VP2, CDC-NCM ani uwierzytelniania CarPlay.

**PC, uzupełnienie [P05A](P05A-results.md).** Windows, iPhone 15 Pro Max USB-C z iOS 27.2.1. Właściciel potwierdził wykrycie `05AC:12A8`, cztery konfiguracje, aktywną 4, WinUSB na MI_01, GUID `664be590-54bd-4964-8a8c-6cd1314f6dc2`, Apple Ethernet na Netaapl, Composite na usbccgp i INF Apple `oem16.inf`. `CreateFileW` zwróciło Win32 **50** zarówno wyłącznie (0), jak i ze współdzieleniem (3). Właściciel lokalnie zmienił 0 → 3 w `tools/P05A.cs` i zachował `tools/P05A.cs.bak`. Nie potwierdzono aktywnych filtrów Apple ani przyczyny błędu. **MODE4 nie wysłano**. Brak wyniku po zmianie trybu. Linux Live odłożony. Nie powtarzano diagnostyki. [Deskryptory P04/P05A](../docs/P04-USB.md) pokazują Audio + HID w 2, mux w 3 i 4 oraz Apple Ethernet FF/FD/01 w 4. Brak standardowego CDC-NCM w tym stanie. Konfiguracja 4 nie ustala trybu 4. Nie zmierzono reakcji telefonu na zmianę trybu.

## Co wynika z kodu

**Wykazano implementację klasycznego iAP (iAP1) przez raporty HID.** Dowodem jest wybór poleceń lingo 4, budowa pól, sumy kontrolnej i przekazanie do nadajnika. Brak potwierdzonej implementacji iAP2 w badanej ścieżce. Nie da się przesądzić, że w całym systemie występuje wyłącznie iAP1 ani wskazać wersji użytej podczas pomiaru właściciela. Oznaczenie v2 przy uwierzytelnianiu dotyczy odrębnej warstwy.

[Analizator](../tools/p05c_factory.py) korzysta z [P01](P01-results.md), [P02B](P02B-results.md) i [P03](P03-results.md). SHA-256 lokalnego ZIP `d9bd83950b88b70c20271f49d9db2e8eb23eda1305ffa4f4789eee0440606ea8`. Bez wykonania OEM. Adresy kodu i plików podano szesnastkowo. Dla XIP w 4010102.FRG, obraz 0019, liczymy od początku sekcji kodu. Dla PE w 4010107.FRG od MZ biblioteki. Dopasowano instrukcje ARM BL do stubów importów przez adres IAT, ordynały do eksportów XIP. Dla wybranych ścieżek sprawdzono instrukcje, argumenty, skoki warunkowe, tablice i odwołania PC-relative. Skan wyrównanych słów może objąć dane. Lista BL nie obejmuje wszystkich skoków pośrednich ani warunkowych. To statyczne miejsca wywołań, bez pomiaru ich częstości czy wyniku.

### Od włożenia kabla do sesji iPoda

1. [Wiązania Apple](P02C-results.md#factory-evidence) wybierają VID 1452, czyli 05AC. Klasa 1 trafia do IPDHID, klasa 3 do USBHID, a klient iPod w gałęzi HID wskazuje IPDHID z prefiksem IHD. [P03B](P03B-results.md#factory-selection-and-coexistence) ustalił fabryczne żądanie wartości 2 i zwrot indeksu przez USBD do Jacinto. Oddzielny IPDHID USBCheckConfiguration +40e4 szuka pary Audio/HID. Żadna z tych reguł nie identyfikuje konkretnego modelu iPhone’a. PID 12A8 pochodzi z Windows.
2. **IPDHID.dll jest w XIP.** USBDeviceAttach +6004 zeruje zgodę, pomija osobne zgłoszenie podklasy 2 i na innej gałęzi wywołuje +3cbc przy +619c. Helper składa wskaźnik ze slotu USB_FUNCS +52 i wywołuje go przy +3d04. Z wyniku pobiera aktywną konfigurację z pola +28 dziesiętnie. Sprawdza klasę/podklasę 1/1 (+3d7c) oraz 1/2 z jednym endpointem (+3e68). Po sprawdzeniu wyników zapisuje tablicę funkcji (+61cc). Przy +6320 wywołuje slot 64 z numerem interfejsu i alt, przy +6494 slot 92 z deskryptorem endpointu. Numery slotów w bajtach dziesiętnie według [P05B](P05B-results.md#sterownik-i-granice-abi), odpowiednio GetDeviceInfo, SET_INTERFACE i OpenPipe. To operacje wewnętrzne klienta audio.
3. USBHID wywołuje LoadDriver +24dc oraz ActivateDeviceEx +1588/+2738. IPDHID ma HIDDeviceAttach +34dc i ActivateDeviceEx +38bc. IPDSvc pyta IHDGetAttachedDeviceByName +2df58/+2dfcc. Z +37f88 lub +38038 trafia do +4a1a8, gdzie są IHDOpenDevice +4a288, IHDGetDeviceCaps +4a2b4 i IHDGetReportDescriptors +4a344. Błędy prowadzą do +4a7b8. To deskryptory raportów HID. Nie odkryto tu aplikacyjnego odczytu konfiguracji całego USB.
4. Po inicjalizacji kontrolera ścieżka +4a754 tworzy wątek z adresem odpowiadającym +425f0, +4a77c go wznawia. Wątek buduje wiadomość, wywołuje +3f040 przy +4268c i IHDReceiveReport przy +426b8. W IPDSvc znaleziono cztery bezpośrednie wywołania IHDSendReport i 43 IHDReceiveReport. Dla zwykłej gałęzi IHDAPI wybiera odpowiednio operacje 21 i 25 (dziesiętnie), +1440 → +844 → DeviceIoControl +968 oraz +1600 → +99c → +af0. IPDHID IHD_IOControl +2a1c rozdziela je przy +2bcc i +2bdc, prowadząc przez +2db0 → +17a0 i +2ce8 → +1850 do pośrednich wywołań +1838 i +191c. Istnieją też inne warianty selektorów. Nie przypisano wszystkich celów dynamicznych.

### Metadane, okładka i sterowanie

MediaCore korzysta z IPSOpenDevice +cf434, IPSGetDeviceInfo +cf480 i IPSRegisterForNotifications +c7500. IPDApi +190–228 buduje kolejne nazwy IPD1…IPD9 z szablonu i próbuje CreateFileW +1e4. Zgodnie z fabrycznym wpisem IPD1 obsługuje IPDSvc. Poniższe dopasowania po obu stronach DeviceIoControl wynikają ze zgodnych wartości selektorów i rozgałęzień. Nie wykonywano tych operacji.

| Funkcja | MediaCore → IPDApi (XIP) | IPDSvc |
|---|---|---|
| Sterowanie | IPSPlayControl np. +cc55c, +ccb48, +cd710 → +34f8 → +3568 woła +bc0 → DeviceIoControl +c44 | Dopasowanie +17e0c, jedna ścieżka +17eb4 → +27fec. Widać oczekiwanie +28148, zdarzenia i osobne gałęzie stanu odtwarzacza. |
| Dane utworu | IPSGetPlayingTrackInformationEx +c63e0/+c6430 → +39cc → +3728 → +3928 woła +df8 → +ff4 | +1964c → +199ec, rozpakowanie parametrów, +19bfc → +2e19c. Osobny IPSGetPlaybackStatus w MediaCore +cc94c. |
| Okładka | IPSGetSupportedArtworkFormats +cf55c/+cf598, IPSGetPlayingTrackArtworkTimes +ce334, IPSGetPlayingTrackArtwork +c9c3c/+c9cc0 → +48d4. Zależnie od gałęzi +4918 → +46dc → +1acc → +1d84 lub +49d4 → +1db8 → +1ef0 | Rozdział +18bd8 i +18c40, jedna gałąź +194fc → +19614 woła +2ae00. Parser +21414 porównuje numer fragmentu z oczekiwanym, +21498 wymaga 19 B nagłówka pierwszej części w badanym wariancie, +215ec–21638 sprawdza miejsce i aktualizuje liczniki. |

**Drugi koniec ścieżki w IPDSvc.** Wywołania +36e80/+36f9c prowadzą do +3f5f4. Dyspozytor +3f64c–664 indeksuje tablicę półsłów. Adres bazowy z +40afc mapuje się na offset pliku +4cee0. Dla gałęzi poniżej kod odczytuje szablon, bezpośrednio lub po uzupełnieniu pól przekazuje go do +41a38 i przez BL +41a40 do +3f040. Widać odrębne traktowanie lingo 4 (+3f1c8), pominięcie początkowego bajtu przy kopiowaniu do krótkiego raportu (+3f390–398), IHDSendReport +3f3b4 i dalszą gałąź fragmentacji +3f4c4/+3f598. Początek szablonu w pamięci nie jest zrzutem USB.

| Lingo 4, polecenie hex | Gałąź → szablon | Znaczenie |
|---|---|---|
| 001c, 001e | 3fd9c → 4cf9e, 3fe50 → 4cfb1 | Stan odtwarzania i indeks utworu |
| 0020, 0022, 0024 | 3fb90 → 4d24a, 3fc10 → 4d25d, 3fc20 → 4d270 | Tytuł, wykonawca, album. Zapis indeksu w kolejności big-endian i ujemnej sumy bajtów +3fbb8–3fc00. |
| 0010 | 40990 → 4d471 | Dane okładki. Kopia, wstawienie pól i obliczenie sumy +408c0–4098c. |
| 0029 | 3fc58 → m.in. 4cf06, 4cf19, 4cf2c | PlayControl. Wybór różnych wariantów o długości ośmiu bajtów zależnie od argumentu. |

Znaczenia zgodne z [Rockbox iap-lingo4.c](https://github.com/Rockbox/rockbox/blob/5ea96e8307058cf2e2def311042bda4e81e84b4c/apps/iap/iap-lingo4.c). Kombinacja FF55, długości, lingo, identyfikatorów i sum oraz wywołań nadajnika przemawia za klasycznym iAP. W samym IPDSvc brak ciągłego znacznika detekcji i nagłówka FF5A używanych przez [NBT iAP2](https://github.com/valinet/nbt-aacp/blob/8da180c426e383d4a0ab25f7e6a0019d1bb31ff2/src/carplay/cp_iap2.c#L2156). Kod może składać bajty oddzielnie. Nie wykazano pełnego przejścia przez wszystkie kolejki i wywołania wirtualne od przycisku kierownicy do konkretnego pakietu ani od odpowiedzi do pikseli HMI.

CVTOPCFIAP rzeczywiście otwiera sesję A2A (+52a0) i wysyła dane (+503c/+5408). EntMediaApp używa m.in. IPSOpenFeatureFile +8a89c i IPSWriteFileData +8a8d8. Żadna z tych ścieżek nie daje zweryfikowanego dostępu do usbmux, lockdown lub par bulk. Diagnostyka ich nie używa.

## Kontroler Apple

**Nie ustalono modelu zamontowanego układu.** Oprogramowanie rozpoznaje m.in. wartości zgodne z 2.0B i 2.0C. Nie odczytano ani jednego bajtu z fizycznego kontrolera. Nie potwierdzono uprawnień do CarPlay.

- **Własność.** IPDSvc tworzy nazwany mutex uwierzytelniania +2fca8 i zachowuje uchwyt w polu 1756 dziesiętnie. +2dd0c woła +1ef14. Tam ICIPower +1ef2c poprzedza WaitForSingleObject +1ef3c z limitem 6000 ms. Wynik ustawia flagę. +1ef5c występuje na gałęzi niepowodzenia, +1ef94 poprzedza ReleaseMutex +1ef9c. To synchronizacja usługi. Nie daje zgody na dołączenie własnego klienta.
- **Cztery eksporty IPDACPAPI.** ICIRead +4b0 i ICIWrite +54c ustawiają rozróżniający argument 1/0, używają wspólnego pakowania +284 i DeviceIoControl +3c8. ICIReset +218 kieruje do +258, ICIPower +5e8 przez +3fc do +478. Wspólna inicjalizacja +178 sprawdza zapamiętany uchwyt, wchodzi w sekcję krytyczną i otwiera ICI1: +1c4. Adres argumentu załadowany przy +19c wskazuje na tekst +3c. Po otwarciu jest jeszcze wywołanie +1f0 → +b0 → DeviceIoControl +f8. Brak eksportu wyłącznie do odczytu wersji z pamięci usługi.
- **Rozróżnienie resetu i inicjalizacji.** EntIPodDRM jest powiązany z ICI1 w default.hv. ICI_Read +1e08 i ICI_Write +1e10 zwracają zero. Istotny jest ICI_IOControl +1f8c. Żądanie wspólne dla odczytu i zapisu trafia do +2080. Kod odpowiadający ICIReset wybiera +2074, wypisuje diagnostykę i przechodzi do sprzątania +21d0. Nie widać tu fizycznego resetu. Kod ICIPower w tym dyspozytorze wpada w gałąź błędu 50 przy +2060–2070. To niezależne od błędu Windows. Natomiast ICI_Init +1f28 przez +1f38 → +1e40 i +1e8c oraz po sukcesie +1f6c wywołuje +1d5c. Tam dwie operacje +19dc z przeciwnymi stanami przez DeviceIoControl +1a34 rozdzielają opóźnienia 100 ms. Nie zidentyfikowano fizycznej linii. Wywołanie funkcji o nazwie Reset nie dowodzi skutku na pinie.
- **I²C.** Inicjalizacja +1e94/+1ebc przekazuje do +2b14 logiczne identyfikatory 27 i 28. Nie ustalają numeru magistrali ani adresu układu. Sterownik rozpakowuje bufor +20f0, rozdziela kierunki i maskuje najwyższy bit pola rejestru. Gałąź odczytu +2170 → +1b80 → +1bd0 → +3230 przygotowuje wysłanie indeksu i odbiór danych. Zapis +219c → +1a78 → +1b28 → +3040 składa indeks i dane. Odpowiednio +33a8/+3164 wywołują DeviceIoControl, inne gałęzie prowadzą przez +3424/+318c do +2470 z oczekiwaniem, KernelIoControl i zwolnieniem semafora. Pętle błędów odczytu i zapisu zawierają Sleep i granicę 40 prób. Nie wiadomo, który wariant wykonuje dany egzemplarz. Nawet odczyt może generować ruch i blokować usługę.
- **Wersja.** Po ICIReset +4a3b8 i Sleep(500) IPDSvc podaje kolejne indeksy 0, 1, 2, 3 do ICIRead +4a3dc/+4a42c/+4a444/+4a47c. Pierwszy odebrany bajt jest porównywany z 1, 2, 3, 5 i warunkowo zapisywany. Trzeci rozróżnia 1 i 2 i zmienia dalszy wybór odczytu. Interpretacja według [NBT ACP](https://github.com/valinet/nbt-aacp/blob/8da180c426e383d4a0ab25f7e6a0019d1bb31ff2/src/carplay/cp_acp.c#L85-L91) to rewizja urządzenia, firmware, protokół major i minor. Brak porównania z 7 w tej gałęzi nie wyklucza innego sprzętu. Nie ma tutaj potwierdzonego mechanizmu raportowania świeżości i sukcesu wszystkich czterech odczytów.
- **Status operacji.** Po stronie usługi są dwie ścieżki zapisu w sekwencji +444c8/+44504. Kontrola odpowiedzi +32114 → +31de0 → +31df4 → +3ef74 korzysta z ICIRead +3efb0 i sprawdza górny półbajt wyniku. Zależnie od wyniku zwraca 21 lub przechodzi do kolejnego odczytu +3f008. Kod wyżej obsługuje czas i stan. Nie jest to ogólny status połączenia telefonu ani potwierdzenie akceptacji przez iOS. Brak dowodu, że te gałęzie wykonano razem w samochodzie. Nie udostępniamy surowego interfejsu ICI ani danych uwierzytelniania.

### Porównanie BMW

[NBT, pomiar na BMW](https://github.com/valinet/nbt-aacp/blob/8da180c426e383d4a0ab25f7e6a0019d1bb31ff2/docs/CARPLAY.md#L397) opisuje 2.0B, protokół 2.0. [iAP2](https://github.com/valinet/nbt-aacp/blob/8da180c426e383d4a0ab25f7e6a0019d1bb31ff2/src/carplay/cp_iap2.c#L2005-L2020) i [AirPlay](https://github.com/valinet/nbt-aacp/blob/8da180c426e383d4a0ab25f7e6a0019d1bb31ff2/src/carplay/cp_airplay.c#L1166-L1189) korzystają z usługi tożsamości, AirPlay rozróżnia generacje. W CIC [klient iAP2](https://github.com/wdijahah/bmw-cic-mmi/blob/bc395d9ae39124113efd65e2b0f1524db728eba4/cpl/src/iap2/iap2_client.c#L267-L320) oddziela dostawcę, ale [AirPlay odrzuca protocol_major inny niż 3](https://github.com/wdijahah/bmw-cic-mmi/blob/bc395d9ae39124113efd65e2b0f1524db728eba4/cpl/src/airplay/ap_pairing.c#L461-L467). To ograniczenie tego kodu CIC. Nie stanowi ogólnego wymogu Apple. NBT daje podstawę do sprawdzenia zgodności starszej generacji. Nawet zgodny numer nie rozstrzygnie autoryzacji odbiornika, uprawnień obu sesji ani zgodności z iOS właściciela. Wymagamy [autoryzowanego mechanizmu OEM](../docs/P04-session.md#authorized-service-contract--blocked) i potwierdzenia w ramach [programu Apple dla producentów](https://developer.apple.com/carplay/). Bez dostawcy plikowego CIC, zewnętrznych tożsamości, emulacji i dostępu aplikacji do magistrali.

## Audio i sterowanie

**Zachować istniejące wyjście, głośność i priorytety OEM.** Nie tworzono nowego systemu audio. Nie potwierdzono jeszcze zachowania żadnej funkcji w aktywnej sesji CarPlay.

| Obszar | Dowód | Co jest potrzebne do projekcji |
|---|---|---|
| Muzyka | Fabryczne USB działa. IPDSvc wywołuje IADSetSamplingRate +1ee50, IADStartStreamingAudio +1de24 i IADStopStreamingAudio +1de9c. Start przez IHDAPI +18d4 → +b24 → DeviceIoControl +ba0, IPDHID +3278 → +336c → +33a0 → +1a64 → +1ae8 → +74f8. Widać waveOutOpen +766c, przygotowanie nagłówka +4614, waveOutWrite +740c i reset/zamknięcie +7184/+72ec. | Kandydat do wykorzystania to wyjście i mikser za wejściem OEM. Źródło AudioStreaming konfiguracji 2 może zniknąć po zmianie konfiguracji. Potrzebny dopuszczony klient PCM, formaty, buforowanie i synchronizacja strumieni AirPlay. Nie otwierać drugiego wyjścia w ciemno. |
| Głośność i źródła | EntAudioSDK_API NativeSetEntertainmentSource +3280 → +6bfc → wywołanie wirtualne +32b0. NativeSetVolume i NativeCurrentVolume_Get przez +a414 → +3610/+3658. HS_VP2HMI pobiera instancję AudioMaster +2323ac. EntProdAudioApp rejestruje AMA +27aa8 i woła entAudioCore setVolume m.in. +49270. EntAudioRouter ma osobny ARO_IOControl +317c. | Zostawić głośność, mute i arbitraż HMI. Uzyskać kontrakt aktywacji, utraty i zwrotu źródła. Brak dowodu bezpośredniej krawędzi SDK → ARO, bezpiecznego publicznego ABI lub pomiaru głośności właściciela. |
| Kierownica i radio | Działają dla iPoda. W MediaCore jest 12 bezpośrednich wywołań IPSPlayControl. | Zachować przyciski. Potrzebne dozwolone powiadomienia OEM oraz mapowanie do sterowania sesją z obsługą fokusu i bez podwójnego zdarzenia. Bez bezpośredniego CAN. |
| Nawigacja | Słychać Google Maps. Nie ustalono, czy miksował telefon, radio czy inny kanał. [P04](../docs/P04-session.md) sprawdził ściszanie na syntetycznym PCM. | Sprawdzić osobny kanał komunikatów, priorytety rozmów i przywracanie głośności. Zachować OEM, uzupełnić tylko brakujące zachowanie. |
| Mikrofon, rozmowy, Siri | HFPSvc +19784 wywołuje waveOutSetProperty. Nie potwierdza to dostępu do wejścia. Brak pomiaru mikrofonu i AEC. | Wymagane zatwierdzone wejście, wyłączność względem HFP, AEC, przełączanie rozmów, format i wysyłanie głosu. Nie aktywować mikrofonu diagnostyką. |

## Wybór drogi

| Wariant | Ocena |
|---|---|
| A. Sam transport fabryczny | Najmniej kodu, jeśli OEM udostępnia pełną sesję albo wymagane kanały. Znaleziono iAP przez HID, audio i A2A. Brak wykazanego mux + NCM, obsługi CarKit i bezpiecznego rozszerzenia. Wariant wymaga potwierdzenia szerszego API. |
| **B. Fabryczna autoryzacja i transport P05B** | **Wybrany warunkowo.** Ponowne użycie [P05B](P05B-results.md) i granic NBT z [P02C](P02C-results.md), [P03B](P03B-results.md) i [P04](P04-results.md). P05B działał z symulowanym USBD w ARM926, odmawia przejęcia i wymaga już aktywnej konfiguracji. Nie realizuje MODE4, ponownego wyboru całego urządzenia ani przyznania praw. Bez zgody OEM pozostaje w laboratorium. |
| C. Nowy transport CIC/NBT | Dubluje już przygotowaną adaptację. Kod QNX nie rozwiązuje wiązania CE, decyzji Jacinto ani uprawnień Apple. CIC, NBT i [xcertplay](https://github.com/shilapi/xcertplay/blob/1298fb35e29ee30e7bd849cb0e751b52aa22a13f/shared/src/main/java/com/shilapi/xcertplay/transport/IphoneUsbHost.kt) pozostają odniesieniami do sekwencji USB. Nie rozpoczęto drugiego portu. |

Dalszy przepływ B po uzyskaniu uprawnień obejmowałby USB Host → mux → lockdown i zaufanie → CarKit i iAP2 oraz CDC-NCM → IPv6 → AirPlay. Zachowano wcześniejsze wyniki dekodera Santa Fe, konwersji NBT, CEUSBKWrapper, dotyku i sesji offline. Nie włączono ich do diagnostyki. Nie wznowiono adapterów, nie wyciągnięto wniosku o niemożliwości celu.

## Warunki przejścia

1. Uzyskać od OEM identyfikację płyty i pozycji BOM, wersję urządzenia, firmware i protokołu ACP, bezpieczny odczyt z pamięci usługi z wynikiem i świeżością oraz pisemne zasady autoryzacji i współdzielenia z IPDSvc dla iAP2 i AirPlay. Bez tego wersja i uprawnienia pozostają nieznane.
2. Uzyskać dozwolony odczyt aktywnej konfiguracji, alt i właścicieli USB, zasady EP0, ponownej enumeracji, wyboru konfiguracji i odtworzenia powiązań OEM bez przejęcia lub instalacji. Zweryfikować Union, endpointy, obsługę odłączenia i powrotu. Jeśli OEM udostępni całość jako usługę, ponownie ocenić A.
3. Potwierdzić dostęp do obsługi źródła audio, zdarzeń przycisków, mikrofonu i priorytetów. Dla jakiejkolwiek próby w aucie wymagane są dodatkowo zatwierdzony jednorazowy start, niezależne odzyskiwanie, próba na izolowanym odpowiedniku i osobna zgoda właściciela. Nie ustalono bezpiecznej sekwencji AutoLaunch ani możliwości zwolnienia jedynego portu. [Instrukcja i blokady](../docs/P05C-diagnostic.md).

**W samochodzie teraz niczego nie uruchamiać.** Następnym krokiem jest pozyskanie powyższej dokumentacji i ocena gotowości stanowiska. Bez zmian firmware, rejestru, bootloadera, usług, certyfikatów i zabezpieczeń.

## Odtworzenie

Windows x64, prywatny zestaw [P01](P01-results.md), [P02](P02-results.md), [P02B](P02B-results.md#reproduction) i [P03](P03-results.md#reproduction-and-notices). Użyto Python 3.12, csc 8.00.50727.9149, devkitARM, autoryzowanego ZIP, lokalnego inwentarza P01 i przypiętych źródeł. Z katalogu repozytorium, bez uruchamiania wynikowych EXE

```powershell
$env:VP2_ARM = 'C:/devkitPro/devkitARM'
.\local\py\python.exe -B tools/p05c_factory.py
.\local\py\python.exe -B tools/p05c.py
& "$env:VP2_ARM/bin/arm-none-eabi-readelf.exe" -A local/p05c/replay.elf
& "$env:VP2_ARM/bin/arm-none-eabi-objdump.exe" -d local/p05c/replay.elf | Select-String 'from_thumb|from_arm'
.\local\py\python.exe -B -c "import hashlib,pathlib;print([(p.name,hashlib.sha256(p.read_bytes()).hexdigest()) for p in pathlib.Path('local/p05c/HOLD').glob('*.exe')])"
New-Item -ItemType Directory -Force -Path local/p05c/blank | Out-Null
[IO.File]::WriteAllBytes("$PWD\local\p05c\blank\REPORT.TXT",[Text.Encoding]::ASCII.GetBytes("VP2 P05C SLOT 13.00.80.01`r`n"))
```

Opcjonalna inspekcja wybranych fragmentów tylko lokalnie poleceniem `.\local\py\python.exe -B tools/p05c_factory.py --disassemble`. Nie publikować wyjścia. [Budowa](../tools/p05c.py) kompiluje tylko diagnostykę. Nie uruchamia testów. [AppleSnapshot](../src/Diagnostic/AppleSnapshot.c) i [AppleWindow](../src/Diagnostic/AppleWindow.c) przenoszą pasywny profil [Probes](../src/Diagnostic/Probes.cs) oraz cykl życia okna na ARM. Odczyt dotyczy widoczności bibliotek, wpisów [Device Manager](https://learn.microsoft.com/en-us/previous-versions/windows/embedded/aa447798%28v%3Dmsdn.10%29), RAM, przestrzeni wirtualnej i CPU. Bez otwierania usług, prywatnych IOCTL i odpytywania fizycznego USB. Tylko ARM może dopisać raport do przygotowanego pliku po potwierdzeniu. Nazwa woluminu wymaga niezależnej weryfikacji.

| Wynik lokalny w local/p05c/HOLD | Rozmiar | SHA-256 tej kompilacji |
|---|---:|---|
| VP2Apple.exe | 14 336 B | `3a8674265e5603b6248328cf24c83a097e99b8154dce2b2b505d926283d8ba14` |
| VP2ServicesP05C.exe | 15 360 B | `14f6072b560a1b604f7d62454d3790c422feeec5e0db31e4c29785cfdd0386d7` |

Natywny PE32 0x1c2, podsystem 9 v6.0, obraz 24 576 B, stała baza 0x10000, 30 importów CoreDLL zgodnych z eksportami inwentarza P01. GNU ARMv4T z interworking, Thumb-1, soft float, WCHAR 2 B. Pierwszy ELF zawierał bezpośrednie BL z Thumb do ARM w punktach importu. Oznaczono funkcje ARM w asemblerze i po ponownej kompilacji potwierdzono statycznie przejścia przez stuby. To kandydat dla ARMV4I, bez walidacji SDK i loadera CE. CF 3.5 pozostaje IL, metadane zmieniają skrót przy kolejnych kompilacjach. **Nie wykonywano** programów P05C, testów hosta, emulacji, ponownej diagnostyki Windows, regresji dekodera ani protokołów. Nie ma wyniku zapisu na pendrive ani pomiaru RAM radia.

### Źródła i warunki

Sprawdzono HEAD przez `git -C upstream/<katalog> ls-remote origin HEAD`. Dla nbt-p02c i bmw-cic-mmi pobrano referencję przez `git -C upstream/<katalog> fetch --no-tags origin HEAD`, porównano z lokalnym HEAD bez zmiany checkoutów. Analizowano kod i notices. Bez nowego importu implementacji BMW.

- [NBT NOTICE](https://github.com/valinet/nbt-aacp/blob/8da180c426e383d4a0ab25f7e6a0019d1bb31ff2/NOTICE.md) `8da180c426e383d4a0ab25f7e6a0019d1bb31ff2`, Valentin Radu i współtwórcy. Required Notice: Copyright (c) 2026 the NBT Android Auto contributors. CarPlay GPL-3.0-only. Względem pozostawionego pinu 6a31987 zmiany m.in. iAP2, AirPlay i audio, bez zmiany cp_acp.c i cp_usb.c.
- [CIC NOTICE](https://github.com/wdijahah/bmw-cic-mmi/blob/bc395d9ae39124113efd65e2b0f1524db728eba4/NOTICE) `bc395d9ae39124113efd65e2b0f1524db728eba4`, CPL GPLv3 z wyjątkami. Bez DSP. xcertplay `1298fb35e29ee30e7bd849cb0e751b52aa22a13f`, GPLv3. Rockbox `5ea96e8307058cf2e2def311042bda4e81e84b4c`, GNU GPL, wyłącznie porównanie nazw i numerów poleceń.
- [Enhance](https://github.com/moppeeer/enhance-uconnect-5/tree/71313886697011e7e798bfbb3edc43f553097cda) `71313886697011e7e798bfbb3edc43f553097cda` AGPL-3.0-only, lokalny parser i wzorzec UI. [Santa Fe i Grandeur](../NOTICE-P02B.md) MIT, odpowiednio `6f0e70cb85fe35aa6162fbc992d2629c2f98cfee` i `fd9702c9453d69aafa13ae3b087ea8d6b9f07f53`, deklaracje CE i istniejący generator PE. Zachowano notices. Bez dystrybucji firmware, bibliotek, plików wykonywalnych, danych parowania, kluczy i prywatnych logów.
