# Otwarte problemy
- AutoLauncher i pakiet UConnectApp są w 13.00.80.01. Aktywacja LIVE, zgoda systemu na start i zachowanie HMI w Jumperze wymagają potwierdzenia.
- ARM926EJ-S, CE 6.0 i wskazania ARMV4I ustalono statycznie. Brakuje potwierdzonego natywnego SDK, pomiaru CPU/RAM oraz dostępu do mikrofonu i miksowania audio.
- Sterowniki USBD/HCD są obecne. Nie potwierdzono klienta bulk, NCM, roli portu, zasilania adaptera i współpracy ze sterownikami iPoda.
- Brak udowodnionego dekodera H.264 dostępnego w WinCE i pomiaru wydajności. Wynik CIC dotyczy jednej klatki na PC. Parser pomija skompresowane sekcje XIP, nie rozwiązał symboli notify.dll.
- Dostępne źródła BMW mają zależności QNX i różne licencje. Obsługa iPoda nie dowodzi uprawnień CarPlay/MFi. CPC200-CCPA ma opis społecznościowy, brak testu konkretnej rewizji.
- Brak testów sprzętowych i procedury bezpiecznego odzyskiwania.
