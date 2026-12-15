## Część C: ESP-IDF v5.5.6 (mini-projekty D i temat własny na ESP32-S3; zadanie dodatkowe lab 5)

**Na lab 5 nie trzeba niczego instalować:** płytki mają gotowe oprogramowanie, a laptop rozmawia z nimi zwykłym Pythonem z części A (`numpy`, `pyserial`). Ta część jest dla zespołów, które budują własne oprogramowanie na ESP32-S3 (mini-projekty D4 i temat własny DN+NL) oraz dla chętnych do zadania dodatkowego z lab 5.

**Wersja: ESP-IDF v5.5.6** (gałąź v5.5, wydanie z listopada 2026; tą wersją zbudowano oprogramowanie lab 5). Nie instaluj „najnowszej” (v6.x) ani starszej: paczka lab 5 ma w `components/esp-nn` bibliotekę ESP-NN 1.6.0 i konfigurację sprawdzoną z v5.5.6; inne wydania potrafią zmienić domyślne ustawienia i wyniki pomiarów.

### C1. Instalacja

Miejsce: ok. 3 GB (ESP-IDF z narzędziami dla samego ESP32-S3), do godziny z pobieraniem. Ścieżki krótkie, bez spacji i polskich znaków (Windows: `C:\esp`).

- **Windows:** instalator ze strony Espressif: *ESP-IDF Windows Installer* (`esp-idf-tools-setup-online-…exe`, docs.espressif.com → ESP-IDF → Get Started → Windows Installer). W instalatorze wybierz wersję **v5.5.6** (jeśli instalator pokazuje tylko v5.5.x nowsze o numer, weź najbliższą v5.5), cel **ESP32-S3** (można „all”, ale to więcej miejsca), katalog `C:\esp\v5.5.6`. Instalator tworzy skrót **„ESP-IDF 5.5 PowerShell”**: w tym oknie działają `idf.py` i reszta.
- **Linux (Ubuntu/Debian):**
  ```
  sudo apt install git wget flex bison gperf python3 python3-pip python3-venv cmake ninja-build ccache libffi-dev libssl-dev dfu-util libusb-1.0-0
  mkdir -p ~/esp && cd ~/esp
  git clone -b v5.5.6 --recursive --shallow-submodules --depth 1 https://github.com/espressif/esp-idf.git
  cd esp-idf && ./install.sh esp32s3
  ```
  W każdym nowym oknie terminala: `. ~/esp/esp-idf/export.sh` (kropka, spacja, ścieżka). Dostęp do portu: grupa `dialout` (`sudo usermod -aG dialout $USER`, wyloguj się i zaloguj).
- **macOS:** `brew install cmake ninja dfu-util python3`, potem te same polecenia `git clone` / `install.sh` / `export.sh` co na Linuksie.
- **Alternatywa (wszystkie systemy):** rozszerzenie *ESP-IDF* do VS Code (Espressif): kreator „Express” z wyborem wersji v5.5.6 robi to samo i daje przyciski Build / Flash / Monitor.

### C2. Test: zbudowanie oprogramowania z lab 5

Rozpakuj paczkę lab 5 i w oknie z aktywnym ESP-IDF:

```
cd …/lab5/firmware
idf.py set-target esp32s3
idf.py build
```

Pierwsze budowanie trwa 2–5 min (kompiluje się cały ESP-IDF), kolejne kilkanaście sekund. Oczekiwany koniec: `lab5_cyfry.bin binary size 0x4…` i podpowiedź z poleceniem `flash`. Komponent ESP-NN jest w `components/esp-nn` (kopia z github.com/espressif/esp-nn, wersja 1.6.0), więc menedżer komponentów niczego nie pobiera.

### C3. Wgranie na własną (wypożyczoną) płytkę i rozmowa

Płytka kablem USB-C (z liniami danych) do komputera, gniazdo **USB** (natywne) albo **UART**; oba działają z `idf.py flash` (płytka wchodzi w tryb programowania sama; gdyby nie: przytrzymaj BOOT, wciśnij RESET, puść BOOT).

```
idf.py -p COM7 flash          # Linux: -p /dev/ttyACM0 albo /dev/ttyUSB0
python cyfry_lab5.py info --port COM7     # zwykły Python z części A, z katalogu lab5
```

`idf.py monitor` pokazuje konsolę płytki (wyjście: `Ctrl+]`); nasze oprogramowanie rozmawia liniami tekstu, więc w monitorze można wpisać `?` albo `t 0` ręcznie. **Monitor i `cyfry_lab5.py` nie mogą trzymać portu jednocześnie.**

### C4. Co zmieniać w projekcie (dla mini-projektów)

- `main/siec.c`: cztery warianty sieci; `main/wagi.h` generuje `host/gen_wagi.py` z `dane/wagi_cyfry.npz` (nie edytować ręcznie).
- `main/main.c`: konsola (komendy w komentarzu na górze pliku), pomiar taktów (`esp_cpu_get_cycle_count`), zegar (`esp_pm_configure`), pętla ciągła, bezczynność, light sleep (`s`), znacznik GPIO4.
- `idf.py menuconfig` → **ESP-NN** → *Optimization for nn functions*: ANSI C / Optimized (wersja ANSI całej biblioteki; w oprogramowaniu lab 5 obie są dostępne jednocześnie jako warianty `a` i `n`, bo wariant `a` woła funkcję `_ansi` wprost).
- `sdkconfig.defaults`: zegar domyślny 240 MHz, flash 2 MB (działa na każdym module; przy własnym module N16R8 można ustawić 16 MB), PM włączone, watchdog zadań wyłączony (pętla `b` trwa dziesiątki sekund), bez PSRAM.
- Pomiar energii w uśpieniu: na gnieździe natywnym USB połączenie zrywa się w light sleep; mierz z zasilaniem z miernika i komendą wysłaną przez gniazdo UART albo zbieraj wyniki w pamięci i wypisuj po przebudzeniu (lista projektów, D1).

### C5. Najczęstsze problemy

| Objaw | Co zrobić |
|---|---|
| `idf.py: command not found` | okno bez aktywnego ESP-IDF: Windows → skrót „ESP-IDF 5.5 PowerShell”; Linux/macOS → `. ~/esp/esp-idf/export.sh` |
| `install.sh` zatrzymuje się na `dl.espressif.com` | ustaw `IDF_PYTHON_CHECK_CONSTRAINTS=no` w środowisku i uruchom ponownie (pomija tylko plik z zalecanymi wersjami pakietów Pythona) |
| `A fatal error occurred: Could not open COM7` | port trzyma inny program (monitor, `cyfry_lab5.py`, Arduino IDE); zamknij go |
| `Failed to connect to ESP32-S3: Wrong boot mode` | przytrzymaj BOOT, wciśnij RESET, puść BOOT, powtórz `flash`; po wgraniu wciśnij RESET |
| płytka milczy po wgraniu na gnieździe USB, a działa na UART | na niektórych klonach natywny port USB nie jest wyprowadzony; zostań przy UART |
| `esp_pm_configure` zwraca błąd | `CONFIG_PM_ENABLE` wyłączone w `sdkconfig` (usuń `sdkconfig` i zbuduj ponownie, żeby wrócić do `sdkconfig.defaults`) |
