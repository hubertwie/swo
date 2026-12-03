#!/usr/bin/env python3
"""cyfry_lab4.py: sieć od cyfr na IceBreakerze, rozmowa przez port szeregowy (skrypt z pokazu 4 W4, wersja lab 4).

ZWYKŁY Python z numpy i pyserial (część A instalacji), nie python3 z OSS CAD Suite.
Na Windows: `python` w tym samym oknie co reszta.

  python cyfry_lab4.py port                 # który port szeregowy to IceBreaker? (wysyła jedną cyfrę na każdy)
  python cyfry_lab4.py test  [--port COM5]  # 200 cyfr: trafność, zgodność z NumPy, czasy, linia TABLICA
  python cyfry_lab4.py lista                # jakie porty widać (bez wysyłania)
  python cyfry_lab4.py pokaz [--port …]     # okno: obrazek, wyniki z układu, czas (spacja = następna cyfra)
  python cyfry_lab4.py rysuj [--port …]     # narysuj cyfrę myszką, Enter = rozpoznaj na płytce

Protokół (115 200 bodów, 8N1): 64 bajty pikseli 0..16 -> 43 bajty: cyfra, takty (16 bitów), 10 × int32.
IceBreaker ma układ FT2232H z dwoma kanałami; port szeregowy to DRUGI z nich (Linux: /dev/ttyUSB1, macOS:
/dev/cu.usbserial-…1, Windows: jeden z dwóch portów COM, numer nic nie mówi). `port` sprawdza to wprost.
Model NumPy do porównania skrypt wybiera sam po liczbie taktów: 380 = sieć z pokazu 4 (wagi 8-bitowe),
inna = Twoja siec_sek (dane/model_sek.npz, czyli wagi z ostatniego przemiatanie.py --zapisz).
"""
import argparse
import platform
import statistics
import sys
import time
from pathlib import Path

try:
    import numpy as np
except ImportError:
    raise SystemExit("Brak numpy: ten skrypt uruchamia się ZWYKŁYM Pythonem (część A instalacji), a nie python3 "
                     "z OSS CAD Suite. Linux/macOS: drugie okno terminala bez środowiska OSS (albo /usr/bin/python3); "
                     "Windows: python, nie python3.")

TU = Path(__file__).resolve().parent
DANE = TU / "dane"
F_ZEGAR = 12_000_000
BAUD = 115_200
BAJTY_W_OBIE_STRONY = 64 + 43
TAKTY_POKAZ4 = 380


# ----------------------------------------------------------------------------- model NumPy (całkowity)
class ModelInt:
    def __init__(self, plik):
        d = np.load(plik)
        self.plik = Path(plik).name
        self.w1, self.b1, self.w2, self.b2, self.K = (d["w1q"].astype(np.int64), d["b1q"].astype(np.int64),
                                                      d["w2q"].astype(np.int64), d["b2q"].astype(np.int64), int(d["K"]))
        self.B = int(d["B"]) if "B" in d.files else 8

    def __call__(self, x):
        acc1 = self.w1 @ x.astype(np.int64) + self.b1
        h = np.minimum(np.maximum(0, acc1) >> self.K, 255)
        return self.w2 @ h + self.b2


def model_dla(takty):
    if takty == TAKTY_POKAZ4:
        return ModelInt(DANE / "wagi_int8.npz")
    return ModelInt(DANE / "model_sek.npz")


def opis_ukladu(takty):
    return "8 MAC w DSP (siec_cyfry, pokaz 4)" if takty == TAKTY_POKAZ4 else "1 MAC w DSP (siec_sek, lab 4)"


def wczytaj_test():
    t = np.load(DANE / "cyfry_test.npz")
    return t["X200"].astype(np.int64), t["y200"].astype(int)


# ----------------------------------------------------------------------------- port szeregowy
def lista_portow():
    from serial.tools import list_ports
    return list(list_ports.comports())


def _klucz_naturalny(nazwa):
    import re
    return [int(c) if c.isdigit() else c for c in re.split(r"(\d+)", nazwa)]


def porty_ftdi():
    porty = lista_portow()
    ftdi = [p for p in porty if (p.vid == 0x0403) or ("FT" in (p.description or "")) or ("usbserial" in p.device)]
    return sorted(ftdi, key=lambda p: _klucz_naturalny(p.device))


def zgadnij_port():
    kand = porty_ftdi() or lista_portow()
    if not kand:
        return None
    # Kanał B układu FT2232H: Windows (sterownik FTDI): numer seryjny kończy się na "B"; Linux: interfejs 1 (":1.1").
    for p in kand:
        if (p.serial_number or "").endswith("B") or (p.location or "").endswith(":1.1"):
            return p.device
    return kand[-1].device


class FPGA:
    def __init__(self, port=None, timeout=1.0):
        import serial
        port = port or zgadnij_port()
        if port is None:
            sys.exit("Nie widzę żadnego portu szeregowego. Podłącz IceBreakera kablem z liniami danych "
                     "(kabel tylko do ładowania nie wystarczy) albo podaj --port.")
        self.ser = serial.Serial(port, BAUD, timeout=timeout, write_timeout=1.0)
        try:
            self.ser.set_low_latency_mode(True)        # tylko Linux: latency timer FTDI 1 ms zamiast 16 ms
        except Exception:
            pass
        self.port = port
        time.sleep(0.05)
        self.ser.reset_input_buffer()

    def zamknij(self):
        self.ser.close()

    def rozpoznaj(self, piksele):
        """Wysyła 64 piksele, zwraca (cyfra, takty, wyniki[10], czas_s)."""
        dane = bytes(int(min(max(v, 0), 255)) for v in piksele)
        assert len(dane) == 64
        t0 = time.perf_counter()
        self.ser.write(dane)
        odp = self.ser.read(43)
        t1 = time.perf_counter()
        if len(odp) != 43:
            raise TimeoutError(f"odebrano {len(odp)} z 43 bajtów (port {self.port}: zły port? układ nie wgrany? "
                               f"python cyfry_lab4.py port; zerowanie przyciskiem uBUTTON i jeszcze raz)")
        cyfra = odp[0]
        takty = odp[1] | (odp[2] << 8)
        wyniki = [int.from_bytes(odp[3 + 4 * m: 7 + 4 * m], "little", signed=True) for m in range(10)]
        if int(np.argmax(wyniki)) != cyfra:
            raise ValueError(f"niespójna odpowiedź: cyfra {cyfra}, argmax wyników {int(np.argmax(wyniki))} "
                             f"(przekłamanie transmisji; zeruj układ przyciskiem)")
        return cyfra, takty, wyniki, t1 - t0


def rozklad_czasu(takty, czas_s):
    liczenie = takty / F_ZEGAR
    transmisja = BAJTY_W_OBIE_STRONY * 10 / BAUD
    reszta = czas_s - transmisja - liczenie
    return liczenie, transmisja, reszta


def opis_czasu(takty, czas_s):
    liczenie, transmisja, reszta = rozklad_czasu(takty, czas_s)
    return (f"liczenie w układzie: {takty} taktów = {liczenie * 1e6:.1f} µs · "
            f"port szeregowy ({BAJTY_W_OBIE_STRONY} bajtów): {transmisja * 1e3:.2f} ms · "
            f"USB + system: {max(reszta, 0) * 1e3:.2f} ms · razem {czas_s * 1e3:.2f} ms")


# ----------------------------------------------------------------------------- tryby
def tryb_lista(_):
    for p in lista_portow():
        print(f"{p.device:24s} {p.description or '':40s} vid={p.vid} pid={p.pid} sn={p.serial_number}")
    print(f"\nzgaduję port szeregowy IceBreakera: {zgadnij_port()}  (pewnie: python cyfry_lab4.py port)")


def tryb_port(args):
    """Wysyła jedną cyfrę testową na każdy port układu FTDI i mówi, który odpowiedział. Bajty wysłane na kanał
    do wgrywania (A) niczego nie psują: w tym trybie nikt ich nie słucha, po prostu nie ma odpowiedzi."""
    import serial
    X, y = wczytaj_test()
    porty = args.porty.split(",") if args.porty else [p.device for p in (porty_ftdi() or lista_portow())]
    if not porty:
        sys.exit("Nie widzę żadnego portu szeregowego. Kabel z liniami danych? (Menedżer urządzeń / ls /dev/tty*)")
    dobre = []
    for nazwa in porty:
        try:
            f = FPGA(nazwa, timeout=0.6)
        except (serial.SerialException, OSError) as e:
            print(f"{nazwa:24s} nie da się otworzyć ({e.__class__.__name__}: zajęty przez inny program?)")
            continue
        try:
            cyfra, takty, wyniki, czas = f.rozpoznaj(X[0])
            print(f"{nazwa:24s} ODPOWIADA: cyfra {cyfra} (etykieta {y[0]}), {takty} taktów: {opis_ukladu(takty)}")
            dobre.append(nazwa)
        except (TimeoutError, ValueError):
            print(f"{nazwa:24s} cisza (to pewnie kanał do wgrywania)")
        finally:
            f.zamknij()
    if dobre:
        print(f"\nport płytki: {dobre[0]}  ->  python cyfry_lab4.py test --port {dobre[0]}")
        print("(zapisz go razem z gniazdem USB: w innym gnieździe numer może być inny)")
    else:
        print("\nżaden port nie odpowiedział: czy płytka ma wgrany układ z uprzężą (siec_*.bin)? zielona dioda miga "
              "wolno? raz wciśnij uBUTTON i spróbuj jeszcze raz")


def tryb_test(args):
    X, y = wczytaj_test()
    f = FPGA(args.port)
    print(f"port {f.port}; rozgrzewka (5 cyfr)...", flush=True)
    for k in range(5):
        _, takty0, _, _ = f.rozpoznaj(X[k])
    model = model_dla(takty0)
    print(f"układ: {opis_ukladu(takty0)}; model do porównania: {model.plik} (wagi {model.B}-bitowe)", flush=True)
    traf = zgod = 0
    czasy, takty_zb = [], set()
    t_start = time.perf_counter()
    for k, (x, lab) in enumerate(zip(X, y)):
        cyfra, takty, wyniki, czas = f.rozpoznaj(x)
        czasy.append(czas)
        takty_zb.add(takty)
        traf += cyfra == lab
        zgod += wyniki == list(map(int, model(x)))
        if args.pokaz_kazda:
            print(f"{k:3d}: etykieta {lab}, układ {cyfra}, {czas * 1e3:.2f} ms")
    razem = time.perf_counter() - t_start
    f.zamknij()
    med = statistics.median(czasy)
    takty = next(iter(takty_zb))
    liczenie, transmisja, reszta = rozklad_czasu(takty, med)
    print(f"\n200 cyfr: trafność układu {traf}/200; wyniki co do bitu zgodne z NumPy: {zgod}/200")
    print(f"taktów na cyfrę w układzie: {sorted(takty_zb)}")
    print(f"czas odpowiedzi: mediana {med * 1e3:.2f} ms, min {min(czasy) * 1e3:.2f}, max {max(czasy) * 1e3:.2f}; "
          f"przepustowość {200 / razem:.0f} cyfr/s")
    print(opis_czasu(takty, med))
    print(f"udział liczenia w czasie odpowiedzi: {liczenie / med * 100:.1f} %")
    if med > 0.013:
        print("Mediana powyżej 13 ms: najpewniej sterownik USB czeka na zapełnienie paczki (latency timer FTDI, "
              "domyślnie 16 ms na Windows); W4, slajd „Pokaz 4: co widać”. Wynik jest poprawny: to też jest pomiar.")
    if zgod < 200:
        print(f"UWAGA: {200 - zgod} odpowiedzi różni się od NumPy ({model.plik}). Czy na płytce jest ten układ, "
              "dla którego ostatnio uruchomiono przemiatanie.py --zapisz (te same bity wag)?")
    if zgod < 200:
        print("Linii TABLICA nie wypisuję: wiersz do arkusza tylko dla układu zgodnego z NumPy na 200/200 cyfr.")
        return
    przecinek = lambda v: f"{v:.1f}".replace(".", ",")      # arkusz ma polskie ustawienia: 207.8 byłoby datą
    bity = "" if model.B == 8 else f", wagi {model.B}-bitowe"
    print(f"TABLICA;FPGA;IceBreaker iCE40UP5K, {opis_ukladu(takty)}{bity}, {F_ZEGAR / 1e6:g} MHz, przez UART {BAUD}, "
          f"{platform.system()};wsad=1;opoznienie_us={med * 1e6:.0f};przepustowosc_1_s={200 / razem:.0f};"
          f"liczenie_us={przecinek(liczenie * 1e6)};transmisja_us={transmisja * 1e6:.0f};"
          f"reszta_us={max(reszta, 0) * 1e6:.0f}")


def rysuj_wyniki(ax, wyniki, cyfra, wyniki_np=None):
    ax.clear()
    kol = ["#00693C" if m == cyfra else "#9aa" for m in range(10)]
    ax.bar(range(10), wyniki, color=kol)
    if wyniki_np is not None:
        ax.plot(range(10), wyniki_np, "k.", label="NumPy")
        ax.legend(loc="lower right", fontsize=8, frameon=False)
    ax.set_xticks(range(10))
    ax.set_title(f"wyjścia sieci z układu (argmax = {cyfra})")
    ax.axhline(0, color="k", lw=0.5)


def tryb_pokaz(args):
    import matplotlib.pyplot as plt
    X, y = wczytaj_test()
    f = FPGA(args.port)
    _, takty0, _, _ = f.rozpoznaj(X[0])
    model = model_dla(takty0)
    fig, (ax0, ax1) = plt.subplots(1, 2, figsize=(11, 4.6), gridspec_kw={"width_ratios": [1, 1.6]})
    fig.canvas.manager.set_window_title(f"Sieć od cyfr na IceBreakerze ({f.port}, {opis_ukladu(takty0)})")
    stan = {"k": 0}

    def pokaz(k):
        x = X[k]
        cyfra, takty, wyniki, czas = f.rozpoznaj(x)
        ax0.clear()
        ax0.imshow(x.reshape(8, 8), cmap="gray_r", vmin=0, vmax=16)
        ax0.set_xticks([]); ax0.set_yticks([])
        ok = "zgodnie z etykietą" if cyfra == y[k] else f"etykieta: {y[k]} (sieć się myli)"
        ax0.set_title(f"cyfra testowa nr {k}\nukład mówi: {cyfra} ({ok})", color="#00693C" if cyfra == y[k] else "#A71930")
        rysuj_wyniki(ax1, wyniki, cyfra, model(x))
        fig.suptitle(opis_czasu(takty, czas), fontsize=10)
        fig.canvas.draw_idle()

    def klawisz(ev):
        if ev.key in (" ", "right", "n"):
            stan["k"] = (stan["k"] + 1) % len(X); pokaz(stan["k"])
        elif ev.key in ("left", "p"):
            stan["k"] = (stan["k"] - 1) % len(X); pokaz(stan["k"])
        elif ev.key == "q":
            plt.close(fig)

    fig.canvas.mpl_connect("key_press_event", klawisz)
    pokaz(0)
    plt.tight_layout()
    plt.show()


def tryb_rysuj(args):
    """Płótno 32×32; cyfra 8×8 = liczba zamalowanych punktów w każdym bloku 4×4 (tak powstał zbiór cyfr
    ze scikit-learn). Rysunki myszką są rozpoznawane gorzej niż zbiór testowy: to nie błąd układu."""
    import matplotlib.pyplot as plt
    f = FPGA(args.port)
    _, takty0, _, _ = f.rozpoznaj(np.zeros(64, dtype=np.int64))
    model = model_dla(takty0)
    plotno = np.zeros((32, 32), dtype=np.int64)
    fig, (ax0, ax1, ax2) = plt.subplots(1, 3, figsize=(13, 4.6), gridspec_kw={"width_ratios": [1, 1, 1.6]})
    fig.canvas.manager.set_window_title(f"Narysuj cyfrę (port {f.port})")
    im0 = ax0.imshow(plotno, cmap="gray_r", vmin=0, vmax=1, extent=(0, 32, 32, 0))
    ax0.set_title("rysuj myszką (lewy przycisk)\nEnter = rozpoznaj, c = wyczyść")
    im1 = ax1.imshow(np.zeros((8, 8)), cmap="gray_r", vmin=0, vmax=16)
    ax1.set_title("to widzi układ: 8×8, 0..16")
    for ax in (ax0, ax1):
        ax.set_xticks([]); ax.set_yticks([])
    rysuj_wyniki(ax2, [0] * 10, 0)
    stan = {"wcisniety": False}

    def maluj(ev):
        if ev.inaxes != ax0 or ev.xdata is None:
            return
        cx, cy = int(ev.xdata), int(ev.ydata)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if 0 <= cx + dx < 32 and 0 <= cy + dy < 32:
                    plotno[cy + dy, cx + dx] = 1
        im0.set_data(plotno)
        im1.set_data(plotno.reshape(8, 4, 8, 4).sum(axis=(1, 3)))
        fig.canvas.draw_idle()

    def klawisz(ev):
        if ev.key == "c":
            plotno[:] = 0
            im0.set_data(plotno); im1.set_data(np.zeros((8, 8)))
            fig.canvas.draw_idle()
        elif ev.key == "enter":
            x = plotno.reshape(8, 4, 8, 4).sum(axis=(1, 3)).reshape(64)
            cyfra, takty, wyniki, czas = f.rozpoznaj(x)
            rysuj_wyniki(ax2, wyniki, cyfra, model(x))
            ax2.set_title(f"układ mówi: {cyfra}", fontsize=16, color="#00693C")
            fig.suptitle(opis_czasu(takty, czas), fontsize=10)
            fig.canvas.draw_idle()
        elif ev.key == "q":
            plt.close(fig)

    fig.canvas.mpl_connect("button_press_event", lambda ev: (stan.update(wcisniety=True), maluj(ev)))
    fig.canvas.mpl_connect("button_release_event", lambda ev: stan.update(wcisniety=False))
    fig.canvas.mpl_connect("motion_notify_event", lambda ev: maluj(ev) if stan["wcisniety"] else None)
    fig.canvas.mpl_connect("key_press_event", klawisz)
    plt.tight_layout()
    plt.show()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("tryb", choices=["lista", "port", "test", "pokaz", "rysuj"])
    ap.add_argument("--port", help="np. COM5, /dev/ttyUSB1, /dev/cu.usbserial-XXXX1")
    ap.add_argument("--porty", help="port: lista portów do sprawdzenia, po przecinku (domyślnie wszystkie FTDI)")
    ap.add_argument("--pokaz-kazda", action="store_true", help="test: wypisz każdą cyfrę")
    ap.add_argument("--zegar", type=float, default=12.0, help="zegar układu w MHz (IceBreaker: 12)")
    args = ap.parse_args()
    F_ZEGAR = int(args.zegar * 1e6)
    {"lista": tryb_lista, "port": tryb_port, "test": tryb_test, "pokaz": tryb_pokaz, "rysuj": tryb_rysuj}[args.tryb](args)
