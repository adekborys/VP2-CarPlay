# P05A · Negocjacja trybu USB iPhone’a

30.12.2026 · baza `da0ff4623fa4a93e2fb54eb03cc9e5c22b580771` · Citroën Jumper 2017, Continental Uconnect VP2 **13.00.80.01**, fabryczne USB, bez adaptera.

**Windows · próba zakończona przed dostępem do EP0.** Wynik nie rozstrzyga uprawnień ani wyboru konfiguracji na VP2.

## Wynik właściciela · 31.12.2026 · BLOKADA przy otwieraniu

Windows, iPhone 15 Pro Max USB-C z iOS 27.2.1. Właściciel potwierdził wykrycie `05AC:12A8`, cztery konfiguracje, aktywną 4, WinUSB na MI_01, GUID `664be590-54bd-4964-8a8c-6cd1314f6dc2`, Apple Ethernet na Netaapl, Composite na usbccgp i INF Apple `oem16.inf`. `CreateFileW` zwróciło Win32 **50** zarówno wyłącznie (0), jak i ze współdzieleniem (3). Właściciel lokalnie zmienił 0 → 3 w `tools/P05A.cs` i zachował `tools/P05A.cs.bak`. Nie potwierdzono aktywnych filtrów Apple ani przyczyny błędu. **MODE4 nie wysłano**. Brak wyniku po zmianie trybu. Linux Live odłożony.

**Próba zamknięta. Nie powtarzać.** Poniższe polecenia i pierwotna ocena z 30.12 opisują stan sprzed pomiaru. Obecność wpisu w INF nie potwierdza działania filtra. Konfiguracja 4 nie wskazuje trybu 4.

## Archiwalna procedura właściciela

1. Przeczytaj poniższe ryzyko i procedurę powrotu. Użyj lokalnej konsoli Windows PowerShell 5.1 z .NET Framework 4.8, zwykłego konta, sprawdzonej kopii repozytorium i istniejącego sterownika Apple. Wymagane są dozwolone lokalne skrypty, Add-Type i odczyt PnP. Nie obniżaj zabezpieczeń.
2. Podłącz bezpośrednio przewodem danych tylko [zmierzony iPhone 15 Pro Max USB-C](../docs/P04-USB.md). Zakończ zwykłe transfery. Bez synchronizacji, importu zdjęć, kopii zapasowej, udostępniania sieci i konkurencyjnego klienta USB. Jeśli nie możesz potwierdzić bezczynności, pojawia się prośba o zaufanie lub wymagana jest ingerencja w usługę albo sterownik, przerwij. Nie odłączaj telefonu w trakcie pomiaru.
3. W katalogu głównym repozytorium uruchom raz

```powershell
powershell.exe -NoProfile -File .\tools\P05A.ps1 -Mode4
```

4. Sprawdź `BEFORE count=4 active=4`, konfiguracje 1–4, mux w 3 i 4 i brak NCM. **Enter anuluje**. Tylko po świadomej zgodzie wpisz ręcznie `MODE4` i naciśnij Enter. To wywoła jedno żądanie zmieniające tryb całego telefonu. Nie uruchamiaj drugi raz, również po błędzie.

## Jak odczytać wynik

| Obserwacja | Znaczenie |
|---|---|
| BLOCKED lub STOP przed potwierdzeniem | Nie wysłano 0x52. Brak właściwego urządzenia, sterownika, kompletnej bazy lub dostępu. Przy otwarciu kod Win32 5 oznacza odmowę dostępu, 32 konflikt współdzielenia. |
| EP0 bytes lub EP0 Win32 | Sam wynik transferu nie rozstrzyga. Rozłączenie może przerwać odpowiedź. Zaczekaj na odczyt portu. |
| AFTER, new=True oraz NCM-control=True | W konfiguracji o nowej wartości bConfigurationValue wykryto kontroler 02/0D. Sprawdź też ostatnią linię. |
| New mux + CDC-NCM candidate: True | Nowa konfiguracja zawiera FF/FE/02 i kontroler 02/0D z Union do sąsiedniego 0A oraz odrębnymi parami bulk. Zapisz wartość konfiguracji, numery interfejsów, alt i EP. Brak potwierdzenia aktywacji sieci lub CarPlay. |
| AFTER i oba wyniki False | W nowych wartościach konfiguracji nie wykryto profilu. Sprawdź także wiersze 1–4 pod kątem zmiany istniejących funkcji. Sam FF/FD/01 lub liczba 5/6 nie wystarcza. |
| Brak AFTER, błąd odczytu lub nietypowe deskryptory | Wynik nierozstrzygnięty. Przy szybkim powrocie z tym samym adresem można przeoczyć rozłączenie. Nie powtarzaj. |

## Ryzyko i powrót

Żądanie IN może przerwać USB, sesję zdjęć lub sieć, spowodować ponowną instalację urządzenia przez sam Windows, brak powrotu albo zawieszenie telefonu. Wyłączne otwarcie MI_01 nie zapewnia wyłączności PTP i Ethernetu. Narzędzie nie zapisuje logu, nie zmienia sterowników, konfiguracji USB, alt, parowania ani usług. Nie publikuj ścieżek PnP, numerów seryjnych, danych parowania lub zrzutów.

Po zakończeniu programu odłącz kabel, odczekaj i podłącz normalnie. Sprawdź zwykłą pracę telefonu i [pasywnym odczytem P04](../docs/P04-owner.md) porównaj cztery konfiguracje, aktywną 4 i brak standardowego NCM. Powrót po odłączeniu nie został potwierdzony dla tego egzemplarza. Przy braku powrotu odłącz telefon, uruchom go ponownie, a w razie zawieszenia zastosuj [instrukcję Apple](https://support.apple.com/pl-pl/guide/iphone/iph8903c3ee6/ios). Przy utrzymującym się problemie zakończ próby i skorzystaj ze wsparcia Apple. Bez kasowania ustawień, wymuszania innego trybu i resetu portu.

## Dowody i ograniczenia

- **Pomiar właściciela.** [Pełne dane EP i BOS](../docs/P04-USB.md). Cztery konfiguracje, aktywna na PC 4, brak standardowego CDC-NCM. Numer trybu pozostaje nieznany.
- **Inwentaryzacja Windows 10.0.19045, tylko odczyt.** CIM zwrócił zero bieżących urządzeń Apple. Zapisane powiązania 05AC:12A8 to usbccgp, MI_00 WUDFWpdMtp, MI_01 WINUSB i MI_02 Netaapl. Lokalny INF Apple 552.0.0.0 dla MI_01 wskazuje WinUSB, GUID `{664be590-54bd-4964-8a8c-6cd1314f6dc2}` oraz filtry Apple. Nie kopiowano INF ani bibliotek. [IOCTL koncentratora](https://learn.microsoft.com/en-us/windows-hardware/drivers/ddi/usbioctl/ns-usbioctl-_usb_descriptor_request) wymusza 80/06. [WinUsb_ControlTransfer](https://learn.microsoft.com/en-us/windows/win32/api/winusb/nf-winusb-winusb_controltransfer) dopuszcza adresata device przez uchwyt z WinUsb_Initialize.
- **Implementacja.** [PowerShell](../tools/P05A.ps1) wymaga aktywnego przypisania, [kod C#](../tools/P05A.cs) wybiera bieżącą ścieżkę MI_01 i jeden telefon Apple, sprawdza profil urządzenia i odczytuje konfiguracje. Otwiera MI_01 bez współdzielenia, weryfikuje FF/FE/02. Adaptacja [NBT carplay_request](https://github.com/valinet/nbt-aacp/blob/8335a3a701dc3208a65b350b2723714e38d8bf9a/src/carplay/cp_usb.c#L292-L319) wysyła `C0 52 00 00 04 00 01 00` (vendor/device IN, wValue 0, wIndex 4, 1 B). Pozostawia [domyślny timeout kontrolny WinUSB](https://learn.microsoft.com/en-us/windows-hardware/drivers/usbcon/winusb-functions-for-pipe-policy-modification) 5 s zamiast 1 s QNX. Zwalnia uchwyty telefonu, przez maksymalnie 15 s odpytuje ten sam port co 50 ms. Wymaga zaniku lub zmiany adresu USB i ponownego odczytu stabilnego profilu. Zmiana PID lub rewizji zatrzymuje analizę. Korzysta tylko ze wspólnego parsera UsbSnapshot. Bez UsbModePlan, symulowanej zgody, UsbInspect.dll, kodu zatrzymywania usług i wyboru konfiguracji.
- **Źródła.** Sprawdzono HEAD. NBT `8335a3a701dc3208a65b350b2723714e38d8bf9a`, cp_usb.c i NOTICE bez zmian względem lokalnego P02C. Copyright (C) 2026 Valentin Radu. Required Notice: Copyright (c) 2026 the NBT Android Auto contributors. [Warunki NBT](https://github.com/valinet/nbt-aacp/blob/8335a3a701dc3208a65b350b2723714e38d8bf9a/NOTICE.md), [GPL-3.0-only](../src/Direct/COPYING). [CIC](https://github.com/wdijahah/bmw-cic-mmi/blob/bc395d9ae39124113efd65e2b0f1524db728eba4/cpl/src/cic/usb_qnx.c) i [xcertplay](https://github.com/shilapi/xcertplay/blob/1298fb35e29ee30e7bd849cb0e751b52aa22a13f/shared/src/main/java/com/shilapi/xcertplay/transport/IphoneUsbHost.kt) pozostają na rewizjach porównanych w P04, GPLv3, bez importu.
- **W razie blokady Windows.** Najprostsza alternatywa to osobna sesja Linux Live USB na PC z uprawnionym dostępem usbfs i [libusb_control_transfer](https://libusb.sourceforge.io/api-1.0/group__libusb__syncio.html). Wybrać środowisko bez automatycznego usbmuxd, importu i obsługi sieci telefonu. Wymaga osobnego narzędzia i zgody. Przy zajętym interfejsie przerwać bez odpinania sterowników i zatrzymywania usług. Nie potwierdzono działania na Linux.

Odtworzenie kontroli lokalnej bez wysyłania żądania, w Windows PowerShell 5.1 na tym PC

```powershell
Get-CimInstance -ClassName Win32_PnPEntity -Filter "DeviceID LIKE 'USB%VID_05AC%'" | Measure-Object
Get-ChildItem 'HKLM:\SYSTEM\CurrentControlSet\Enum\USB\VID_05AC&PID_12A8*' | ForEach-Object {
    $kind = $_.PSChildName
    Get-ChildItem -LiteralPath $_.PSPath | ForEach-Object {
        Get-ItemProperty -LiteralPath $_.PSPath | Select-Object @{n='Type';e={$kind}},Service,Driver
    }
}
Get-Content "$env:windir\INF\oem16.inf" | Select-String '12a8&MI_01|DeviceInterfaceGUIDs|WINUSB.NT|UpperFilters'
Add-Type -LiteralPath @("$PWD\src\Diagnostic\UsbSnapshot.cs","$PWD\tools\P05A.cs")
```

Numer INF zależy od instalacji. Kompilacja w pamięci zakończona poprawnie. Skryptu P05A i metod USB nie uruchamiano. Bez regresji offline, emulacji, próby na radiu i zmian w firmware.
