# Dziennik prac
## 2026-12-31 — P05D-B
Zestawiono dokumentację Citroëna, FCA, warsztatów i relacje użytkowników. [Analiza 13.00.80.01](research/P05D-B-results.md) wskazuje wspólną klasę powiadomień AutoLauncher i SWL oraz funkcje watchdoga bez dowodu nadzoru nad VP2Diag. Pełny profil pobierał dane przed utworzeniem okna. Dodano wariant kompilacji bez tej ścieżki i przygotowano prywatny pakiet HOLD na podstawie P05D-A. [Plan dla właściciela i warsztatu](docs/VP2-recovery.md).

## 2026-12-31 — P05D-A
Porównano rekordy AutoLaunch z bieżącym Enhance. Zgodna DLL, inny host i detektor SWL. Ustalono warunek aktualizacji licznika i wpływ oczekiwania na obsługę nośnika. Połączono funkcje VP2Apple i VP2ServicesP05C w jednym natywnym oknie z EXIT, limitem 60 s i zapisem po potwierdzeniu. [Wyniki i prywatny pakiet HOLD](research/P05D-A-results.md). Brak autoryzowanej procedury startu i przywrócenia HMI.

## 2026-12-31 — P05C
Zapisano wyniki właściciela z VP2 i blokadę Win32 50. [Prześledzono klasyczny iAP, HID, odczyt wersji i statusu ICI oraz tor audio](research/P05C-results.md). Rozszerzono podgląd CF i przygotowano natywny wariant ARM z ręcznym zapisem. Wybrano warunkowo B, z pierwszeństwem dla fabrycznego audio i autoryzowanej usługi Apple. Brak pozwolenia na start aplikacji w samochodzie. P05D nie rozpoczęto.

## 2026-12-31 — P05B
Rozbudowano [UsbInspect](research/P05B-results.md) o obsługę EP0 i bulk, analizę konfiguracji, wybór alt NCM, anulowanie i ponowny skan. Połączono z kodem NBT w emulatorze ARM926. USBDeviceAttach nadal odmawia przejęcia. Bez instalacji, zmian OEM i aktywnej próby P05A.

## 2026-12-30 — P05A
Uzupełniono [pomiary właściciela](docs/P04-USB.md). Powiązanie WinUSB na MI_01 umożliwia warunkową próbę. Przygotowano [instrukcję i narzędzie Windows](research/P05A-results.md) z jednorazowym żądaniem NBT i ponownym odczytem na tym samym porcie. Bez uruchamiania próby.

## 2026-12-30 — P04
Zapisano [pomiar telefonu i Bluetooth właściciela](docs/P04-USB.md). Rozdzielono Apple Ethernet od CDC-NCM. Odwzorowano negocjację bez wysyłania żądań i rozszerzono odczyt PC. Prześledzono buforowanie i anulowanie USBD oraz oczekiwanie launchera. Zbudowano minimalny klient odmawiający przejęcia urządzenia. Połączono [testy sesji](docs/P04-session.md) z drugim połączeniem TCP dla obrazu, HID i kolejkami audio. [Raport P04](research/P04-results.md). Bez instalacji i aktywnego testu telefonu.

## 2026-12-30 — P03B
W default.hv znaleziono żądanie konfiguracji 2 dla VID Apple. Prześledzono wybór w Jacinto i USBD oraz sprawdzono tablicę funkcji USB. Rozszerzono diagnostykę o konflikty endpointów i alternatywne ustawienia. Połączono transport NBT z TLS oraz oddzielnie NCM z TCP i RTSP. Przygotowano prywatny pakiet z [kartą próby](docs/P03B-proba.md). [Raport P03B](research/P03B-results.md) opisuje ograniczenia BetterTools i materiałów FCC.

## 2026-12-30 — P03, natywne USB i uwierzytelnianie Apple
Ustalono kryterium wyboru konfiguracji IPDHID i powiązanie USBHID z klientem iPod. W IPDSvc zidentyfikowano gałąź rozpoznawania wersji obejmującą reset. Oddzielono pasywny podgląd usług od laboratoryjnego odczytu USB. Połączono części NBT, lwIP, Mbed TLS i dekoder Hyundai w obrazie ARM/Thumb. [Raport i warunki pierwszej próby](research/P03-results.md). Bez uruchamiania na radiu.

## 2026-12-30 — P02C, fabryczne USB
Priorytetem jest natywny przewodowy CarPlay bez dodatkowego sprzętu. Wstrzymano Carlinkit. Ustalono fabryczne przypisania Apple i ICI1. Skompilowano osobne obiekty NBT dla ARMv4T, wyłączając zatrzymywanie procesów BMW i zastępując kopiowanie SSE. Połączono konwersję NBT z dekoderem Hyundai i lokalnym raportem dotyku xcertplay w odtwarzaczu offline. Przygotowano diagnostyczne źródła RealVNC bez automatycznej aktywacji. [Dowody, licencje, ograniczenia i polecenia](research/P02C-results.md).

## 2026-12-30 — P02B, fabryczna konfiguracja USB
Zweryfikowano w pamięci dwa pliki konfiguracyjne obrazu 13.00.80.01. W gałęzi USB znaleziono ogólne przypisanie do MTP i brak jawnego przypisania obu identyfikatorów Carlinkit. Dodano tryb odczytu deskryptorów na PC bez zajmowania interfejsu i wysyłania poleceń AutoKit. [Analiza i reprodukcja](research/P02B-results.md#factory-usb-bindings-checked-on-30-december-2026). Bez montowania rejestru i uruchamiania kodu producenta.

## 2026-12-29 — P02B
Priorytetem jest najszybsza droga do prawdziwego CarPlay. Wybrano CPC200-CCPA do próby na PC. AutoKit ARM z 2019 r. ma zgodne importy głównej aplikacji, lecz dostarczona konfiguracja USB wymaga rejestracji. Nie uruchamiano pakietu. Autorzy Santa Fe udostępnili protokół i dekoder, bez natywnego klienta Jungo. Wykorzystano ich przenośny kod C oraz wzorzec PE z Grandeur do kompilacji samodzielnego odtwarzacza syntetycznego. Dodano osobną próbę USB na PC. [Wyniki i polecenia](research/P02B-results.md) · [Pochodzenie](NOTICE-P02B.md).

## 2026-12-29 — P02
Repozytorium jest publiczne. Przygotowano angielskie README, zasady współpracy, [opis architektury](docs/architecture.md) i [procedurę diagnostyczną](docs/diagnostic.md). Porównano HEAD i licencje Enhance, CIC i NBT. Brak wybranej licencji całego projektu. Kod P02 jest własny, zależności i pliki wynikowe zostają lokalnie.

Zbudowano samodzielny program CF 3.5 i osobny przykład natywny. Wzorzec Enhance wykorzystano przy izolowaniu referencji, geometrii, dotyku i zamykaniu. Analiza statyczna wskazuje na obsługę układu iPod przez I²C. Brakuje dowodu uprawnień CarPlay i działającego dekodera AVC. [P02 — dowody, ograniczenia i polecenia](research/P02-results.md). Bez wykonania na VP2.

## 2026-12-29 — P01
Pobrano trzy drzewa main i zweryfikowano SHA. Przeanalizowano wyłącznie lokalny ZIP 13.00.80.01. Wykryto CE 6.0, ARM926EJ-S/Jacinto, .NET CF 3.5, AutoLauncher i sterowniki hosta USB. Skompilowano bibliotekę Enhance z referencjami tego pakietu. Źródła CPPlugin CIC i odbiornika NBT są dostępne, ale warstwy platformowe wymagają zastąpienia. Próby hosta objęły też konwersję NAL, bplist i dekodowanie IDR. [Raport i polecenia](research/P01-results.md).

Decyzja o P02 dotyczy diagnostyki. Priorytet próby transportu na PC ma adapter z udokumentowanym protokołem hosta. Nie potwierdzono jeszcze sesji CarPlay, dostępu USB bulk ani wydajności na radiu. Firmware pozostawiono bez zmian.

## 2026-12-29 — inicjalizacja
Utworzono prywatne repozytorium projektu. Ustalono cel: CarPlay z wygaszonym ekranem iPhone, Google Maps/Waze, dotyk, zachowanie fabrycznych funkcji. Firmware docelowy 13.00.80.01 według właściciela. Priorytet analizy: Enhance Uconnect 5, następnie CIC/NBT. Wcześniejsze obserwacje binarne wymagają reprodukcji. Brak prototypu i testów sprzętowych.
