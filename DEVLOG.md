# Dziennik prac
## 2026-12-29 — P02
Repozytorium jest publiczne. Przygotowano angielskie README, zasady współpracy, [opis architektury](docs/architecture.md) i [procedurę diagnostyczną](docs/diagnostic.md). Porównano HEAD i licencje Enhance, CIC i NBT. Brak wybranej licencji całego projektu. Kod P02 jest własny, zależności i pliki wynikowe zostają lokalnie.

Zbudowano samodzielny program CF 3.5 i osobny przykład natywny. Wzorzec Enhance wykorzystano przy izolowaniu referencji, geometrii, dotyku i zamykaniu. Analiza statyczna wskazuje na obsługę układu iPod przez I²C. Brakuje dowodu uprawnień CarPlay i działającego dekodera AVC. [P02 — dowody, ograniczenia i polecenia](research/P02-results.md). Bez wykonania na VP2.

## 2026-12-29 — P01
Pobrano trzy drzewa main i zweryfikowano SHA. Przeanalizowano wyłącznie lokalny ZIP 13.00.80.01. Wykryto CE 6.0, ARM926EJ-S/Jacinto, .NET CF 3.5, AutoLauncher i sterowniki hosta USB. Skompilowano bibliotekę Enhance z referencjami tego pakietu. Źródła CPPlugin CIC i odbiornika NBT są dostępne, ale warstwy platformowe wymagają zastąpienia. Próby hosta objęły też konwersję NAL, bplist i dekodowanie IDR. [Raport i polecenia](research/P01-results.md).

Decyzja o P02 dotyczy diagnostyki. Priorytet próby transportu na PC ma adapter z udokumentowanym protokołem hosta. Nie potwierdzono jeszcze sesji CarPlay, dostępu USB bulk ani wydajności na radiu. Firmware pozostawiono bez zmian.

## 2026-12-29 — inicjalizacja
Utworzono prywatne repozytorium projektu. Ustalono cel: CarPlay z wygaszonym ekranem iPhone, Google Maps/Waze, dotyk, zachowanie fabrycznych funkcji. Firmware docelowy 13.00.80.01 według właściciela. Priorytet analizy: Enhance Uconnect 5, następnie CIC/NBT. Wcześniejsze obserwacje binarne wymagają reprodukcji. Brak prototypu i testów sprzętowych.
