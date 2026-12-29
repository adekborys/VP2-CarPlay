# P01 — Apple CarPlay na Continental VP2

29.12.2026 · Citroën Jumper 2017 · wyłącznie pakiet 13.00.80.01 · analiza statyczna i testy na Windows

**Decyzja. Przejść do P02.** Udało się skompilować kod widżetu Enhance z bibliotekami docelowego pakietu. Najpierw trzeba potwierdzić obsługę aplikacji przez konkretny egzemplarz i zmierzyć dekodowanie. Jako pierwszy transport do sprawdzenia na stole proponuję odbiornik USB klasy CPC200-CCPA z własnym klientem. Jego zaletą jest przeniesienie sesji z iPhone’em na adapter. VP2 nadal musi odebrać dane bulk, zdekodować H.264, wyświetlić obraz i obsłużyć dźwięk oraz dotyk.

**Granice wyniku.** Nie zestawiono sesji CarPlay. Żadnego kodu nie uruchomiono na VP2. Nie było adaptera, iPhone’a ani pomiarów na samochodzie. Nie przygotowano instalatora, nie modyfikowano aktualizacji, rozruchu ani zabezpieczeń. Docelowe kryterium to projekcja CarPlay z działającymi Maps/Waze przy wygaszonym ekranie telefonu, sterowaniem, komunikatami nawigacji, rozmowami i powrotem do fabrycznego interfejsu.

## 1. Materiał źródłowy

Pobrano domyślne gałęzie `main` do ignorowanego `upstream/`. Sprawdzono zgodność lokalnego HEAD z `git ls-remote --symref origin HEAD`. Daty to czas committera. Linki przypinają analizowane drzewa. Liczby dotyczą wpisów `git ls-files`, łącznie z odsyłaczami do podmodułów. Nie pobierano paczek wydań ani zawartości podmodułów.

| Projekt | SHA | Data | Wpisy |
|---|---|---|---:|
| [Enhance](https://github.com/moppeeer/enhance-uconnect-5/tree/71313886697011e7e798bfbb3edc43f553097cda) | `71313886697011e7e798bfbb3edc43f553097cda` | 2026-10-19 10:28:13 +02 | 691 |
| [CIC](https://github.com/wdijahah/bmw-cic-mmi/tree/0c9c3b160d7c8b5ddc32083ad2b8d2b08844048f) | `0c9c3b160d7c8b5ddc32083ad2b8d2b08844048f` | 2026-12-20 19:07:55 −05 | 554 |
| [NBT](https://github.com/valinet/nbt-aacp/tree/f623ed305e539487b89e45d9303f68cb08422cdd) | `f623ed305e539487b89e45d9303f68cb08422cdd` | 2026-12-29 18:59:35 +02 | 605 |

Sprawdzenie rozszerzeń i początkowych czterech bajtów zwykłych plików w tych drzewach nie wykazało samodzielnych ELF ani typowego `4D 5A 90 00`. To ograniczona kontrola, bez analizy każdej tablicy bajtów czy archiwum. Projekty zawierają również dane, grafiki, narzędzia i zależności. Nie dołączamy ich do repozytorium.

## 2. Enhance jako wzorzec integracji VP2

### Uruchamianie i środowisko

Według `README.md` wiersze 5–37 autor sprawdzał MiTo z 13.00.78.01. To informacja o zakresie jego testów. Badanie lokalne obejmuje wyłącznie 13.00.80.01. Nie przyjęto deklarowanych dla MiTo 600 MHz za pomiar Jumpera.

1. `README.md` 331–362 i `usb-autolaunch/README.md` opisują fabryczną usługę reagującą na dołączenie woluminu. Odczytuje `AutoLaunch\Autolaunch.txt`, sprawdza plik wykonywalny i interpretuje parametry startu oraz oczekiwania. To inny mechanizm niż aktualizacja SWL. W docelowym obrazie są odpowiadające mu napisy, eksporty i importy (§3). Nie weryfikowano wykonania polecenia, aktywacji usługi ani akceptacji własnego programu.
2. `apps/headunit-wince/install-phone-mirror.cmd` 4–21 kopiuje bibliotekę, opis i ikony do `\Applications\UConnectApp\PROG\PLUG_PhoneMirrorApp`. Według autora ładowanie następuje po pełnym restarcie. To trwały zapis. Nie używać tej ścieżki jako próby diagnostycznej P02. Dostępność UConnect LIVE i zestaw zainstalowanych aplikacji w Jumperze pozostają nieznane.
3. `apps/headunit-wince/build.ps1` 69–99, 130–152 używa kompilatora C# 2.0, `/nostdlib+`, `/noconfig`, `/target:library`, dziesięciu bibliotek GAC i `UConnect.Utility`. Osobno generuje opis z polami o długości kodowanej varint, identyfikatorem 400100, typem APP i klasą `PhoneMirrorApp.PhoneMirrorPlugin`. Samo skopiowanie DLL nie odtwarza tej konfiguracji. W teście wywołano wyłącznie kompilator.
4. `apps/headunit-wince/src/PhoneMirrorApp.cs` 24–119 implementuje `PlugIn`. `Init` nie tworzy kontrolek. `Start` przygotowuje `MirrorWidget`, przekazuje fokus przez `CommunicationCode.Forward` i przejmuje HardBack. Zamknięcie zatrzymuje odbiornik i zwraca sterowanie menu. `Stop`, `ApplicationExit` i `Dispose` także obsługują sprzątanie. Przy własnym kodzie trzeba uwzględnić utratę fokusu, wsteczny, rozmowę i odłączenie urządzenia.

### Obraz, wejście i transport

- W `PhoneMirrorApp.cs` 120–249 widżet 400×240 uruchamia wątek `PhoneMirrorRFB`, łączy się z `192.168.1.1:5900`, po błędzie ponawia próbę, przy zamknięciu zamyka połączenie i czeka do 500 ms na wątek. To logiczne wymiary widżetu. Fizyczna matryca, stride i format pikseli wymagają pomiaru.
- Wiersze 249–429 realizują RFB z trybem None wewnątrz połączenia PCF. Pierwsze żądanie pełne, następne przyrostowe. Sprawdzenie granic prostokąta, kodowanie Tight 7, podtyp JPEG 9. `Bitmap` z pamięci, `Invoke` do wątku UI, wymiana pełnej klatki albo `Graphics.DrawImage` do bufora pod blokadą, zwolnienie poprzednich bitmap, `InvalidateWidget(true)` i `GraphicsContext.DrawImage` w `OnWidgetPaint`. Brak dekodowania AVC na radiu w tej ścieżce. Dla wideo warto unikać alokacji bitmapy na każdą klatkę i blokowania UI operacjami USB.
- Wiersze 444–514 obsługują lewy przycisk jako pojedynczy kontakt, pomijają obszar Close i powtórzenia, ograniczają ruch do jednego zdarzenia na 30 ms. Osie są skalowane całkowitoliczbowo przez `(zdalny−1)/(lokalny−1)` z ograniczeniem zakresu. Zdarzenie RFB ma sześć bajtów, typ 5, maskę 1/0 i dwie współrzędne big-endian. W CarPlay trzeba odwrócić też skalę i przesunięcie widocznego obrazu, poprawnie wysłać zwolnienie po utracie fokusu. Pakiet RFB nie pasuje do adaptera.
- `docs/ARCHITECTURE.md` 12–36, 70–103 i `apps/android-bridge/app/src/main/java/dev/uconnect/bridge/protocol/` (`PcfSession.kt`, `SlipCodec.kt`, `TcpEngine.kt`, `RfbServer.kt`) dokumentują Bluetooth Classic RFCOMM → PCF/SLIP → wirtualny IPv4/TCP → RFB 3.8. Port 80 służy m.in. telemetrii. `VehicleTelemetry.cs` używa również `SDKVehicleAccess.dll`. W P02 pominąć CAN, telemetrię i sieć.
- `apps/headunit-revived/app/src/main/java/com/andrerinas/headunitrevived/companion/` (`FrameBridgeService.kt`, `OffscreenProjectionHost.kt`) i `IFrameBridge.aidl` łączą odbiornik Android Auto z mostem na telefonie. Oddzielna sesja AA działa na wirtualnym ekranie, domyślnie 800×480, po przeskalowaniu wysyła JPEG i odbiera dotyk przez Binder. Zwykły tryb przechwytywania ekranu jest tylko do oglądania. Żaden z tych trybów nie obsługuje CarPlay.
- USB w integracji VP2 służy w Enhance do dostarczenia plików. `apps/headunit-revived/app/src/main/cpp/usbhelper.c` 1–33 i `connection/LibusbAccessoryConnection.kt` w drzewie Javy to JNI, Android i libusb z deskryptorem systemowym telefonu. Brak klienta USB bulk dla WinCE w aplikacji VP2.

## 3. Pakiet lokalny i dowody binarne

`firmware/VP2_CO_13.00.80.01.zip` ma 377 340 665 bajtów. SHA-256 przed i po analizie jest identyczny.

```text
d9bd83950b88b70c20271f49d9db2e8eb23eda1305ffa4f4789eee0440606ea8
```

`SWL_Medium_Full_with_Apps/Version.txt` i `version.p.txt` podają CD 13.00.80.01, 2021-03-04, VP2-FGA, full, TreeBuilder 04.06.00.00. Pozostałe istotne pliki to `Dir.inf`, `AUTO/EcuOrder.txt`, `INFO/scripts_MID.xml` i `INFO/userCfg_MID.xml`. 693 wpisy ZIP obejmują 221 katalogów i 472 pliki, w tym 50 FRG, 121 TXT, 119 CRC.16, 175 sig/SIG, 3 DER, 2 XML, 1 INF i 1 MSA. Kontrola CRC ZIP nie sprawdza autentyczności podpisów producenta.

**Pełna lista lokalna** w `local/p01/inventory.json` zawiera nazwy i rozmiary ZIP, fragmenty, offsety i rozmiary rekordów, PE, importy, eksporty, znaczniki tekstowe i XIP. Raport można odtworzyć poleceniami z §7. Nie zapisano kopii firmware w Git. W dalszej części numer N oznacza `SWL_Medium_Full_with_Apps/AUTO/N/MMP_MID/VP2/PROG/N.FRG`. Wszystkie offsety są liczone od początku rozpakowanego FRG, chyba że podano inaczej.

- Nagłówek FRG v2, little-endian. `+0x00` = `0x5A5A5A5A`, `+0x08` = 0x24, `+0x10` = 0x13008001 w badanych nagłówkach, `+0x14` długość treści, `+0x18` ID, TOC od 0x24. `INFO/scripts_MID.xml` wskazuje brak kompresji fragmentu. Parser `firmware/tools/frg_extract.py` z przypiętego Enhance sprawdził długości i układ sekcji. Otrzymano 7 922 rekordy, w tym 7 880 plików, 25 tabel katalogów i 17 obrazów surowych. Różne warianty sprzętowe lub regionalne mogą zawierać te same nazwy.
- 4010102, `image_0019` od 0x190, 20 644 192 bajty. `BuildInfo_MMP.txt` od 0x7E12B0 potwierdza wersję 13.00.80.01 i FGA_330, `_version.txt` od 0xC192E4 potwierdza numer. UTF-16LE od 0x64BC wskazuje `ARM926EJS`, 0x6540 `Jacinto EVM`, 0x40360 jądro Windows CE dla ARM z Thumb, zbudowane 04.03.2021 o 11:06:34. BSP i nazwy sterowników przemawiają za rodziną TI Jacinto. Dokładny model układu, taktowanie, pamięć i konfiguracja DSP nie są ustalone.
- XIP rozpoznano po `ECEC` pod adresem start + 0x40, następnie adresie i względnym offsecie ROMHDR. `usCPUType` pod ROMHDR+0x44 ma wszędzie 0x01C2. Odczytano tablice modułów i plików, nagłówki e32 oraz mapowanie sekcji o32 według `third_party/eimgfs/eimgfs.cpp` 1663–1760 i 4209–4235. Wszystkie 221 modułów mają docelową wersję 6.0. Nagłówki e32 `nk.exe` 0x3C264, `kernel.dll` 0x21A258 i `coredll.dll` 0x1DEFD0 wskazują Windows CE. Dla 220 modułów przeanalizowano tablice symboli, poza `notify.dll` (niezmapowany RVA 0x5A60, pomijane sekcje skompresowane).

| Początek XIP w FRG | ROMHDR | Baza wirtualna | Moduły | Pliki |
|---|---|---|---:|---:|
| 0x2F0 | 0x234D6C | 0x80640000 | 26 | 3 |
| 0x4202F0 | 0x6755CC | 0x80A60000 | 99 | 4 |
| 0xA902F0 | 0xF77548 | 0x810D0000 | 96 | 12 |

**ABI.** Windows Embedded CE 6.0, ARM 32-bit little-endian, Thumb/interworking. Najbardziej uzasadniony cel natywny to WinCE ARMV4I dla ARM926EJ-S (ARMv5TEJ), bez założenia NEON, ARMv7 ani sprzętowego ABI zmiennoprzecinkowego. W 4010107 występują ścieżki kompilacji ARMV4I, m.in. od 0x526A0D i 0xBBC0D3. Numeru QFE, pełnego BSP/SDK i ABI prywatnych wywołań C++ nie rozstrzygnięto. Dla nowej DLL wybrać narzędzia CE i mały interfejs C z rozmiarami typów ustalonymi jawnie. Kompilator bare-metal ARM nie dostarcza ABI systemu CE.

W rekordach zaczynających się od MZ znaleziono 364 PE32 (350 w 4010107). Zgodnie z [formatem PE Microsoft](https://learn.microsoft.com/en-us/windows/win32/debug/pe-format) odczytano `e_lfanew` pod +0x3C, `PE\0\0`, Machine pod PE+4, magic 0x10B pod PE+24, wersję podsystemu pod PE+72 i Subsystem pod PE+92. 321 ma Machine 0x1C2 (Thumb), w tym 318 z podsystemem 9 (CE GUI) w wersjach 6.0 × 309, 5.0 × 6, 4.10 × 3. Pozostałe trzy to komponenty nawigacji z 4010108. 43 mają 0x14C i katalog CLI, typowy kontener kodu zarządzanego. Nie świadczą o procesorze x86 w radiu. Liczby nie obejmują PE wewnątrz archiwów ani modułów ROM.

### Biblioteki i uruchamianie

W 4010107 ścieżki w tabeli zaczynają się od `NAND Flash/WINDOWS/`. Nazwa GAC ma postać `GAC_<NAZWA>_V<wersja z podkreśleniami>_CNEUTRAL_1.DLL`. Wersje zestawów odczytano przez `AssemblyName.GetAssemblyName`, wersje plików przez `VersionInfo`. Osobne pole `version_candidate` w inwentarzu to heurystyka wyszukiwania VS_FIXEDFILEINFO, bez walidacji drzewa zasobów.

| Zestaw | Początek MZ | AssemblyVersion | FileVersion |
|---|---|---|---|
| mscorlib | 0xF2F26C | 3.5.0.0 | 3.5.10010.00 |
| System | 0x1347F9C | 3.5.0.0 | 3.5.11125.00 |
| System.Core | 0x101A31C | 3.5.0.0 | 3.5.7283.00 |
| System.Drawing | 0x10E5B8C | 3.5.0.0 | 3.5.7283.00 |
| System.Windows.Forms | 0x11EF09C | 3.5.0.0 | 3.5.7283.00 |
| Microsoft.WindowsCE.Forms | 0xEF95F4 | 3.5.0.0 | 3.5.7283.00 |
| Continental.GUI | 0xBFA164 | 1.0.0.0 | 1.0.0.0 |
| Continental.Configuration | 0xBE1D64 | 1.0.0.0 | 1.0.0.0 |
| Continental.ConfigurationLibrary | 0xBDE164 | 1.0.0.0 | 1.0.0.0 |
| Continental.VehicleBus | 0xE43F64 | 1.0.0.0 | 1.0.0.0 |
| UConnect.Utility | CAB, poniżej | 5.21.0.24663 | 5.21.0.24663 |

40101a1 od 0x178 zawiera `SWL/PreloadedApps.zip` → `UConnectApp.CAB` → `UCONNE~4.007`. SHA-256 tego członu to `e90412bf3f89223a2e3d9c2812e47125c4bd2cc5da742793a57b341c108dd3c5`. Odczyt metadanych CAB wykazał również UConnectApp 5.21.0.24677, UConnect.Controls 5.21.0.24667, UConnect.AudioService 5.21.0.24666 i UConnect.UpdateSvc 5.21.0.24667. Obecność pakietu preinstalacji nie potwierdza aktywacji w aucie.

- `MSCOREE.DLL` 0x2BB7EBF i `MSCOREE3_5.DLL` 0x2BC00BF wskazują 3.5.14209.0, zgodnie z rodziną .NET Compact Framework 3.5. Pierwszy eksportuje m.in. `_CorDllMain`, drugi importuje COREDLL, WS2, ole32, OLEAUT32. `SDKVEHICLEACCESS.DLL` 0x30F8877 eksportuje `NativeReadDirectCanSignal`. W 4010108 `NAND Flash/windows/QtCore4.dll` 0x137275 i `QtGui4.dll` 0x33B075 wskazują 4.7.3.0. Nie są wymagane w teście kompilacji.
- `SSW_AUTOLAUNCHER.DLL` MZ 0x31C2686, PE +0xD8, rozmiar 20 480, `SSW_AUTOLAUNCHER.EXE` 0x31C7686, PE +0xE0, `CMD.EXE` 0x5421A5, PE +0xD8. Wszystkie trzy mają Machine 0x1C2 i podsystem 9/6.0. DLL eksportuje `ALA_Init`, `ALA_Open`, `ALA_IOControl`, `ALA_Read`, `ALA_Write`, `ALA_Close`, `ALA_Deinit`. Importy z COREDLL powiązano po ordinalach z eksportami XIP, m.in. 1504 → `RequestDeviceNotifications`, 1530 → `ReadMsgQueue`, 493 → `CreateProcessW`, 497 → `WaitForSingleObject`. Drugą zależnością jest `ssw_TraceClient.dll`. EXE importuje m.in. `LoadDriver`, `GetProcAddressW` i `RegOpenKeyExW`.
- Wewnątrz DLL znaleziono UTF-16LE `COUNT` 0x31C2B8A, `%COUNT%` 0x31C2BB6, `AutoLaunch` 0x31C2D32, `Autolaunch.txt` 0x31C2D4E, `Storage Card` 0x31C2D92 i `Hard Disk` 0x31C2DAE. Zbieżność z opisem Enhance jest silna. Nie ustalono na tej podstawie szczegółów walidacji ani polityki producenta dla danego pojazdu.

### USB, obraz i dźwięk

W tabeli X oznacza offset nazwy modułu w 4010102, P początek PE (MZ) w 4010107. Symbol wskazuje interfejs obecny w obrazie. Eksport nie gwarantuje dostępu aplikacji, aktywnego sterownika ani połączenia z danym gniazdem.

| Dowód | Funkcja i znaczenie |
|---|---|
| X 0xDB02D4 `usbh_jacinto.dll`, X 0xAE12D4 `usbd.dll` | Host `HCD_Init/Open/IOControl`, import CEDDK. USBD eksportuje `HcdAttach`, `HcdDeviceAttached`, `GetUSBDVersion`, `RegisterClientDriverID`, `RegisterClientSettings`. Wersji działającego stosu nie odczytano. |
| X 0xDCC2DC `autousbmsc.dll`, X 0xBC92AC `autousbdisk6.dll` | `USBDeviceAttach`, `USBInstallDriver`, `UsbsDataTransfer` oraz `DSK_*`. Ścieżka pamięci masowej używana przez nośniki. |
| X 0xC162B4 `MtpHostUsbCdd.dll`, X 0xCC32CC `MtpUsbTransport.dll` | `USBDeviceAttach`, `MHU_Read/Write`, `CreateUsbTransport`. Obsługa MTP. |
| P 0x3578049 `USBHID.DLL`, P 0x36C0BA `AUTOUSBSER.DLL`, P 0x357CC49 `USBSER.DLL` | HID importuje funkcje rejestracji USBD, AUTOUSBSER eksportuje `USBDeviceAttach` i `COM_*`, USBSER wskazuje wersję 1.0.1.100. P 0x3185286 `SMSC9500.DLL` również importuje rejestrację USBD, co nie potwierdza obsługi CDC-NCM. |
| X 0x12232C4 `IPDHID.dll`, X 0xCC42C0 `IPDApi.dll`, P 0x9019A5 `CVTOPCFIAP.DLL` | HID i iPod, m.in. `IPSOpenDevice`, `IPSPlayControl`, warstwa PCF importuje IPDAPI. |
| P 0x2758E42 `IPDSVC.DLL`, X 0xDCE2E0 `IPDACPAPI.dll`, P 0xA68764 `ENTIPODDRM.DLL` | IPDSVC importuje `ICIRead`, `ICIWrite`, `ICIReset`, `ICIPower` z IPDACPAPI. ENTIPODDRM eksportuje `ICI_*`. `ENTMEDIAAPP.DLL` zawiera komunikat błędu uwierzytelniania iPoda pod 0xA86E83. To ślad obsługi akcesoriów Apple. Generacja, obecność układu w aucie i uprawnienia CarPlay są nieznane. |
| X 0x12832C4 `ddi_jacinto_conti.dll`, X 0x11F22C8 `gwes.dll`, X 0x609288 `ssw_TouchScreenDriver.dll` | `DisplayInit`, `DrvEnableDriver`, `HALInit` i `TSD_*`. Ponadto `ssw_InputDevicesService.dll` i `ssw_InputDevicesGwes.dll`. Preferować zdarzenia UI nad otwieraniem sterownika dotyku. |
| X 0x2362E0 `coredll.dll`, X 0xE2F2B0 `waveapi.dll` | `BitBlt`, `StretchDIBits`, `QueryPerformanceCounter/Frequency`, `waveOutOpen/Write`, `waveInOpen/Start` w COREDLL. WAVEAPI eksportuje `WAM_*`. `entAudioCore.dll` i `entAudioRouter.dll` importują `dsplinkapi.dll`. Nie ustalono polityki źródeł, miksowania, przejęcia mikrofonu ani AEC. |

**Warunek dla USB.** Nie zidentyfikowano gotowego klienta WinCE dla interfejsu adaptera ani jednoznacznego sterownika CDC-NCM. Potrzebne są opis konfiguracji, dostęp do endpointów, obsługa transferów asynchronicznych, anulowania i odłączenia. Model CE sugeruje natywny sterownik klienta przyłączany przez USBD i osobny interfejs IPC do UI. Jest to hipoteza. Jeżeli jedyna dostępna droga wymaga niedozwolonych zmian systemu, zatrzymać wariant bezpośredni. Pamięć masowa i HID nie zapewniają dowolnej aplikacji dostępu bulk.

**H.264.** W surowych 50 FRG wyszukano ASCII oraz UTF-16LE bez rozróżniania wielkości liter ASCII. W 4010107 znaleziono 14 trafień `H264` i 15 `AVC1`. Pierwsze leżą w `ADEAACDECODER.DLL` pod 0x29BCF6 i 0x29BCD6, wśród identyfikatorów formatów. Kolejne występują m.in. w `ADESBCDMO.DLL`, `BTAVSVC.DLL`, `ENTBACKENDIPSP.DLL`, `k.ADESBCDMO.DLL`, `MP4PARSER.DLL` (MZ 0x2B8DABF) i `SBCDMO.DLL`. Parser MP4 i `quartz.dll` (X 0xC3C2CC, `DllGetClassObject`) uzasadniają sprawdzenie filtrów DirectShow. Nie znaleziono jednoznacznego dekodera AVC do wywołania. W `4010439_403/404/406.FRG` po dwa trafienia `H.264` od 0x253282 dotyczą danych DAB, m.in. `SWL/dab_403.fli` i komunikatu MPEG-2 TS. Nie przesądzają o funkcji dostępnej w procesie WinCE.

`entVideoSink.dll` (X 0xAA02DC, `VSK_*`) i `entVideoAppCE.dll` (X 0x11AF2D8, `VCE_*`) importują `dsplinkapi.dll` (X 0xA6D2E0, m.in. `CHNL_issue/reclaim`). Obecne `dspbioslink.dll` i `dspload_jacinto.dll`. Nie ustalono publicznego API dekodowania, formatu wejścia ani wolnego budżetu DSP. Brak trafień `CarPlay` i `iAP2` w tym samym skanie nie wyklucza kodu bez tych napisów. Skan nie dekompresuje sekcji XIP, rejestru i wszystkich archiwów wewnętrznych.

## 4. Kod CarPlay z BMW

### CIC HIGH

- `cpl/README.md` 3–36 i `cpl/src/plugin/CPPlugin.cpp` 1–6, 192–204 potwierdzają **dostępność źródła CPPlugin**. Wtyczka HmiMain ładuje `libcicplay.so` przez `dlopen/dlsym`, szuka `cicplay_hmi_bind` i symboli C++ BMW. `cpl/src/cic/cicplay.c` zawiera kod integracji. CPPlugin.so, libcicplay.so i auxsrc to produkty budowania. Docelowe QNX 6.3.2 SH4, Momentics 6.3.0 SP3 i ABI HmiMain nie pasują do PE/ARM WinCE.
- `cpl/src/cic/usb_qnx.c` i `usb_iphone_qnx.c` używają io-usb/libusbdi. Poza QNX implementacja otwarcia zwraca błąd. `cpl/src/wired/` zawiera `iphone_wired.c`, `usbmux.c`, `lockdown.c`, `tls_stream.c`. Telefon udostępnia usbmux i CDC-NCM, po parowaniu działa usługa CarKit. `cpl/src/net/cp_net.c` i lwIP obsługują sieć IPv6. `cpl/src/iap2/` zawiera warstwy link, client, messages i wire. `cpl/src/mfi/mfi_local.c` wymaga odrębnej tożsamości MFi. Kod projektu nie zapewnia VP2 takich uprawnień.
- `cpl/src/airplay/` ma sesję, RTSP, dźwięk i `ap_screen.c`. `ap_info.c` 26–107 zawiera także deskryptor dotykowy i raport HID. Warto porównać negocjację funkcji z obsługą pojedynczego wskaźnika VP2. `cpl/src/cic/video_dsp.c` konwertuje konfigurację i jednostki NAL dla kolejki `cpl_live`, po utracie klatki czeka na IDR. To użyteczny wzorzec wznowienia strumienia.
- `com/c64avc/src/` to rzeczywisty dekoder C z kodem asemblerowym w `src/c64x/`. `shim/` i `scripts/dsp_build.sh` tworzą obraz dla TI DM642, C64x, PCI i konkretnego układu pamięci BMW (TI CGT 7.4.24). `c64avc.h` ogranicza ścieżkę do 8-bitowego progresywnego 4:2:0, CABAC, I/P, maks. 1280×1088 i czterech referencji. Minimalne bufory API to 6 MiB + 15 872 + 62 464 B. Część C działa na hoście (§7). Nie przenosić mechanizmu ładowania DSP, adresów ani obrazu BMW.
- `cpl/src/cic/audio_dra300.c` obsługuje buforowanie i dryf dla DRA300. `voice_qnx.c` rozdziela LPCM/Opus, Siri i rozmowy, FABNavi oraz wejście FACBMIC. Konieczny osobny backend dla VP2. Bezprzewodowa ścieżka CIC dodatkowo zależy od RTL8821CU. W `com/wireless/realtek/` są gotowe `rtl8821c_config.bin`, `rtl8821c_fw.bin`, `rtw8821c_fw.bin`.
- `NOTICE`, `cpl/LICENSE`, `com/c64avc/LICENSE` wskazują GPLv3 dla CPL i c64avc z wyjątkami. `aa/` i `cpl/src/dsp/` (m.in. cicaalive, dspload) mają PolyForm Noncommercial 1.0.0, Realtek własne warunki. Zależności według NOTICE obejmują mbed TLS 3.6.7, lwIP 2.2.1, Monocypher 4.0.2, FAAD2 2.11.4 z poprawkami i Opus 1.5.2. Gitlinki mbedtls, lwip, monocypher i faad2 mają odpowiednio skróty `068ff08`, `77dcd25`, `0d85f98`, `e8e76f0`.

### NBT

- `scripts/build_qnx.py` 1–35 wybiera SDP 6.5.0, gcc_ntox86 4.4.2. `src/carplay/nbt_carplay.c` i pozostałe pliki `src/carplay/` to kod odbiornika. `nbt_carplay` i `nbt_decoder` są budowane. Nie znaleziono w drzewie samodzielnych wykonywalnych ELF. Biblioteki systemowe i urządzenia BMW są zewnętrznymi zależnościami. `modules/ChairPlay` i `modules/BMW-NBT-Emulator` to odsyłacze do commitów `47f857d` i `ef67ede`.
- `docs/CARPLAY.md` 53–69 i `cp_usb.c` opisują pracę portu NBT jako hosta z usbdi, ponowną enumerację iPhone’a, usbmux i funkcję NCM. `cp_lockdown.c`, `cp_iap2.c`, `cp_ncm.c`, `cp_net_lwip.c`, `cp_airplay.c` realizują parowanie, sesję akcesorium, transport IP i AirPlay. `cp_acp.c` zależy od rzeczywistego układu Apple ACP 2.0B na I²C NBT. Nie ma podstaw do przypisania tego modelu VP2. NBT pokazuje wariant bez zmiany roli portu auta, więc sam brak potwierdzonego OTG nie zamyka badań.
- `cp_screen.c` przekazuje konfigurację avcC, SPS/PPS i obraz po konwersji NAL do Annex B przez FIFO. `cp_annexb.h` jest samodzielnym kandydatem do prób. Komunikat podtrzymujący zapobiega wygaszeniu statycznej mapy. `src/android_auto/decoder/nbt_decoder.c`, `nbt_hwdec.h`, `docs/DECODER.md` opisują FFmpeg 2.8.22 oraz sprzętową ścieżkę NVVA/VDPAU. Dokument zawiera starszy opis domyślnego CPU i późniejszą zmianę na HW. Żadnej z optymalizacji x86/SIMD ani urządzeń NBT nie zakładamy na VP2.
- `cp_audio.c`, `cp_codec.c` i `cp_mic.c` obsługują osobne kolejki mediów, komunikatów i mowy, LPCM po kablu, AAC/Opus w trybie bezprzewodowym, resampling i mikrofon A2I. `cp_input.c` mapuje iDrive i przyciski z FIFO na HID. Dla VP2 trzeba zaprojektować raporty dotyku, zarządzanie fokusem i wyciszanie muzyki przy komunikatach.
- `LICENSE` to PolyForm Noncommercial 1.0.0, ale `NOTICE.md` 283–319 wyraźnie obejmuje GPLv3 całe `src/carplay/`, wymienione części dekodera i skrypty. `NOTICE.md` 28–113 i `scripts/carplay_deps.py` rozdzielają kod lokalny i pobierane w trakcie budowania źródła, m.in. FFmpeg 2.8.22 (LGPL 2.1+ w tej konfiguracji), mbed TLS 3.6.7, lwIP 2.2.1, Monocypher, Opus 1.5.2 i FAAD2 2.11.2. Nie włączono tych zależności do projektu.

**Granice ponownego użycia.** W Enhance `LICENSE` i `THIRD_PARTY_NOTICES.md` wskazują AGPL-3.0-only dla własnego kodu, osobne warunki dla importów. Źródła nie nadają praw do redystrybucji SDK, firmware ani komponentów Apple. Zachować wykaz pochodzenia każdego przenoszonego pliku, rozpatrzyć licencje i wymagane notices przed integracją. Na tym etapie użyto zewnętrznych źródeł lokalnie do analizy i kompilacji. Nie włączono ich do drzewa VP2. [Apple kieruje producentów odbiorników do MFi](https://developer.apple.com/carplay/).

## 5. Porównanie transportów

| Warunek | iPhone bezpośrednio | Adapter odbiorczy z protokołem hosta |
|---|---|---|
| Rola VP2 | Odbiornik, stos iAP2, IP, AirPlay, HID, legalnie dostępne uwierzytelnianie | Host USB i klient urządzenia, sesję z telefonem obsługuje adapter |
| USB | Konfiguracje złożone iPhone’a, kontrola interfejsów, możliwa kolizja z fabrycznym iPod/MTP. Zależnie od wariantu zmiana roli lub model hosta BMW | Dedykowany interfejs vendor-specific, odczyt i zapis bulk, odpowiednie zasilanie i stabilne ponowne przyłączenie |
| Wideo | H.264 z sesji, negocjacja geometrii i obsługa utraty danych | Nadal H.264, możliwa konieczność skalowania w VP2 |
| Audio i sterowanie | Własne kanały audio, mikrofon, HID | Ramki audio i komendy adaptera, nadal konieczne mikser i mikrofon VP2 |
| Decyzja | Wstrzymać do potwierdzenia stosu USB i uprawnień | Pierwszy kandydat do próby na PC, zakup i zgodność z VP2 nierozstrzygnięte |

[Carlinkit CPC200-CCPA](https://www.carlinkit.com/ccpa) jest oferowany dla radia Android z aplikacją. Nie ma deklaracji producenta dotyczącej WinCE. Zwykły konwerter przewodowego CarPlay na bezprzewodowe wymaga już działającego odbiornika po stronie samochodu. Dla CCPA istnieją [opis protokołu USB](https://github.com/lvalen91/CPC200-CCPA_resources/blob/main/documentation/02_Protocol_Reference/usb_protocol.md), [obserwacje sesji](https://github.com/lvalen91/CPC200-CCPA_resources/blob/main/documentation/04_Implementation/session_examples.md) oraz [przykład własnej aplikacji](https://github.com/lvalen91/carlink_flutter). To dokumentacja społeczności, odczyt 29.12.2026. Nie jest gwarancją dla każdej rewizji.

W opisanej konfiguracji interfejs 0 klasy 0xFF, bulk IN 0x83, OUT 0x02, pakiet maks. 512 B przy high-speed. Odczytać deskryptory własnego urządzenia. Jawna ramka ma 16 B nagłówka LE, magic `0x55AA55AA`, długość payloadu, typ i jego dopełnienie bitowe. Walidować długość do 1 MiB i obsłużyć fragmentację odczytów. Dokument wskazuje m.in. Open `0x01`, Plugged `0x02`, Unplugged `0x04`, Touch `0x05`, VideoData `0x06`, AudioData `0x07`, HeartBeat `0xAA` co 2 s. Nie zakładać identycznej inicjalizacji każdej wersji.

[Wideo](https://github.com/lvalen91/CPC200-CCPA_resources/blob/main/documentation/02_Protocol_Reference/video_protocol.md) ma dodatkowe 20 B metadanych w opisanej wersji. Odczytać SPS, profil, rozdzielczość i rodzaje klatek przed wyborem dekodera. [Audio](https://github.com/lvalen91/CPC200-CCPA_resources/blob/main/documentation/02_Protocol_Reference/audio_protocol.md) obejmuje PCM i komendy. Pierwszy test na PC powinien potwierdzić rzeczywistą sesję iOS CarPlay, odróżnić tryb Mirror, sprawdzić wygaszenie telefonu, mapę, gesty, komunikat podczas muzyki, mikrofon i ponowne połączenie. Osobno zmierzyć pobór prądu adaptera z telefonem oraz budżet portu radia.

## 6. Rekomendacja P02–P05

1. **P02.** Utrwalić środowisko .NET CF i lokalne referencje. Własny minimalny program diagnostyczny działający w RAM, bez odczytów CAN, instalacji, zapisu do rejestru i przejmowania USB. Odczytać wersję CE, architekturę, pamięć, ekran i dostępne API. Oddzielić UI od natywnych modułów. Rozpoznać legalnie dostępny SDK ARMV4I. Sam katalog DLL nie dostarcza nagłówków ani bibliotek importowych.
2. **P03.** Dopiero po zgodzie właściciela i ustaleniu bezpiecznego wyjścia, na postoju sprawdzić uruchomienie, dotyk narożników i przeciąganie, HardBack, powrót do fabrycznej aplikacji, pierwszeństwo kamery i rozmów. Jeśli nie ma zatwierdzonej drogi startu, pozostać na hoście.
3. **P04.** Najpierw ustalić dostępność filtrów i negocjację typu H.264. Równolegle mierzyć wariant programowy na kontrolowanych strumieniach I/P i materiale z adaptera. Dla 800×480 NV12 jedna klatka zajmuje 576 000 B, dla 400×240 RGB565 192 000 B. Przy 30 fps sam zapis tych buforów to 17,28 i 5,76 MB/s, bez odczytów, referencji i kopiowania. Budżet przy 30 fps wynosi 33,3 ms na klatkę. Rejestrować p50/p95 czasu dekodowania i prezentacji, opóźnienie dotyku, kolejki, RAM, utraty i desynchronizację audio. Test jednej klatki nie wystarcza. Odrzucać przestarzałe obrazy po dekodowaniu, nie gubić dowolnie referencji P, po utracie synchronizacji czekać na IDR.
4. **P05.** Najpierw potwierdzić protokół egzemplarza adaptera na PC. Następnie sprawdzić dostęp do USB bulk na VP2 bez naruszania systemu i współistnienie z fabrycznymi funkcjami. Przy niewystarczającym AVC rozważyć zewnętrzny odbiornik CarPlay z własnym dekodowaniem i skalowaniem, z mierzalnym transportem do VP2. Taki wariant wymaga osobnego dowodu wydajności i zachowania prawdziwej sesji CarPlay.

## 7. Reprodukcja i testy hosta

Windows x64, PowerShell 5.1, Python 3.12.10 embeddable amd64, Visual C# 8.00.50727.9149, Zig 0.13.0 i FFmpeg 7.1 essentials z libx264. Wszystkie polecenia z katalogu głównego. Pierwszy blok dotyczy pustego `upstream/`. Dla późniejszego powtórzenia użyć przypiętych SHA.

```powershell
$repos = @{
  'moppeeer/enhance-uconnect-5' = '71313886697011e7e798bfbb3edc43f553097cda'
  'wdijahah/bmw-cic-mmi' = '0c9c3b160d7c8b5ddc32083ad2b8d2b08844048f'
  'valinet/nbt-aacp' = 'f623ed305e539487b89e45d9303f68cb08422cdd'
}
foreach ($repo in $repos.Keys) {
  $dir = "upstream/$($repo.Split('/')[1])"
  git clone --depth 1 "https://github.com/$repo.git" $dir
  git -C $dir ls-remote --symref origin HEAD
  git -C $dir fetch --depth 1 origin $repos[$repo]
  git -C $dir checkout --detach $repos[$repo]
  git -C $dir log -1 --format='%H %cI'
  git -C $dir ls-tree -r HEAD | Select-String '^160000'
}
```

`tools/p01.py` odmawia analizy innego SHA ZIP oraz zmienionego parsera FRG (po normalizacji CRLF). Bez `--refs` zapisuje tylko metadane. Z `--refs` zapisuje też lokalne wejścia do kompilacji. `p01_host.py` sprawdza siedem warunków, używa systemowego expand.exe do odczytu jednego członu CAB i kompiluje obie klasy C# bez wywoływania skryptu instalacji. Pracować w czystym `local/p01/` i ze sprawdzonym checkoutem Enhance.

```powershell
$py = '.\local\py\python.exe'
& $py tools/p01.py --refs
& $py tools/p01_host.py
Get-ChildItem local/p01/GAC*.DLL,local/p01/cab/UCONNE~4.007 | ForEach-Object {
  $a = [Reflection.AssemblyName]::GetAssemblyName($_.FullName)
  "$($a.Name) $($a.Version) $($_.VersionInfo.FileVersion)"
}
& $py -c "import json; j=json.load(open('local/p01/inventory.json')); print(*j['zip'],sep='\n')"
```

Lokalnie użyto [Python embed](https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip) rozpakowanego do `local/py/`. Można podstawić własny Python ≥3.11. Pozostałe narzędzia pochodzą z kół win_amd64 [ziglang 0.13.0](https://pypi.org/project/ziglang/0.13.0/#files) rozpakowanego do `local/zig/` i [imageio-ffmpeg 0.6.0](https://pypi.org/project/imageio-ffmpeg/0.6.0/#files) z programem FFmpeg skopiowanym do `local/ffmpeg.exe`. SHA-256 kół zweryfikowano z metadanymi PyPI, odpowiednio `b64b2aa936ebbfeecfbb2611df331a5474edebe1246b98c2f56d6ae4d58b71fc` i `02fa47c83703c37df6bfe4896aab339013f62bf02c5ebf2dce6da56af04ffc0a`.

```powershell
$env:ZIG_GLOBAL_CACHE_DIR="$PWD\local\zig-cache"
$zig=".\local\zig\ziglang\zig.exe"
$cp="upstream/nbt-aacp/src/carplay"
& $zig cc -O2 "$cp/test_annexb_host.c" -o local/annexb.exe
if ($LASTEXITCODE -eq 0) { .\local\annexb.exe; "annexb exit $LASTEXITCODE" }
& $zig cc -O2 "$cp/test_bplist_host.c" "$cp/cp_bplist.c" -o local/bplist.exe
if ($LASTEXITCODE -eq 0) { .\local\bplist.exe; "bplist exit $LASTEXITCODE" }
$avc="upstream/bmw-cic-mmi/com/c64avc/src"
$files=(Get-ChildItem "$avc/*.c").FullName
.\local\ffmpeg.exe -version |Select-Object -First 1
.\local\ffmpeg.exe -loglevel error -y -f lavfi -i testsrc2=size=800x480:rate=30 -frames:v 1 -c:v libx264 -profile:v high -bf 0 -refs 1 -threads 1 -f h264 local/pattern.h264
.\local\ffmpeg.exe -loglevel error -y -i local/pattern.h264 -pix_fmt nv12 -f rawvideo local/pattern.nv12
.\local\zig\ziglang\zig.exe cc -O2 "-I$avc" tools/p01_avc.c $files -o local/avc.exe
if ($LASTEXITCODE -eq 0) { .\local\avc.exe; "exit $LASTEXITCODE" }
```

| ID | Wynik rzeczywisty | Ograniczenie |
|---|---|---|
| P01-H1 | PASS, SHA i CRC ZIP, 50 FRG, 7 922 rekordy, 364 PE, 221 modułów, siedem kontroli OK | Symbole `notify.dll` nierozstrzygnięte. Brak walidacji podpisów. |
| P01-H2 | PASS, 11 referencji, `Probe.dll` 40 960 B, csc exit 0 | Kompilacja na Windows. Nie sprawdza ładowania, P/Invoke ani uruchomienia. |
| P01-H3 | PASS, NBT `test_annexb_host.c`, 20 000/20 000 zgodnych wyników, kontrole długości i miejsca w buforze OK, exit 0 | Konwersja opakowania NAL, bez dekodowania. |
| P01-H4 | PASS, NBT `test_bplist_host.c`, 10 sprawdzeń, w tym Unicode i ograniczenia danych, exit 0 | Bez iPhone’a i sieci. |
| P01-H5 | PASS, CIC `c64avc_decode_annexb` w C, wynik 0, valid 1, 800×480, 576 000/576 000 bajtów NV12 identycznych z FFmpeg, exit 0 | Jedna wygenerowana klatka IDR. Bez P/B, strumienia CarPlay, kodu DSP i pomiaru fps. |
| P01-HW | BLOCKED, brak prób sprzętowych | Brak zatwierdzonej sesji testowej na radiu i pomiaru adaptera. |

SHA-256 lokalnego wzorca NV12 to `b1f56ae93ccd3ff8c079335379a36c3d1d329f1786a395051fbee04a0b94002a`. Pierwsze wywołanie csc ze względnymi ścieżkami rozdzielanymi przez `/` zakończyło się CS1504. Narzędzie używa ścieżek absolutnych. Host blokował skrypty PowerShell, dlatego kompilację i kontrolę uruchomiono z Pythona bez zmian polityki systemu.
