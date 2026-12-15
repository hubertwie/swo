#!/usr/bin/env python3
"""Lab 5: rozmowa z płytką ESP32-S3 (sieć od cyfr) przez port szeregowy, pomiar czasu i energii.

Tryby (zwykły Python z numpy i pyserial; Windows: `python`, Linux/macOS: `python3`):

  python cyfry_lab5.py port                         który port odpowiada?
  python cyfry_lab5.py info     [--port COM7]       informacje o układzie
  python cyfry_lab5.py test     [--wariant i] [--mhz 240] [--wagi flash] [--cyfr 200]
                                                    200 cyfr: trafność, zgodność z NumPy, takty, czas, linia TABLICA
  python cyfry_lab5.py zegary   [--wariant n]       ta sama sieć przy 80, 160 i 240 MHz
  python cyfry_lab5.py moc      [--wariant n] [--mhz 240] [--sek 20]
                                                    pętla ciągła do odczytu miernika USB, potem bezczynność;
                                                    energia na jedną cyfrę i linia TABLICA z mocą zmierzoną (Z)
  python cyfry_lab5.py warianty [--mhz 240]         f, i, a, n po kolei (50 cyfr każdy), jedna tabela

Wspólne opcje: --port (domyślnie: pierwszy port, który odpowiada), --wariant f|i|a|n, --mhz 80|160|240,
--wagi flash|ram, --przerwania 0|1 (1 = wyłączone w czasie liczenia).

Wariant: f = float32 (pętle w C), i = int8 (pętle w C, arytmetyka z lab 4 z zaokrągleniem),
a = ESP-NN w wersji ANSI C, n = ESP-NN zoptymalizowany (asembler z instrukcjami wektorowymi PIE).
"""
import argparse
import re
import sys
import time
import statistics

try:
    import numpy as np
except ImportError:
    sys.exit('Brak numpy: zły Python (Linux/macOS: okno „OSS”; Windows: python3 zamiast python) albo brak pakietu.')
try:
    import serial
    import serial.tools.list_ports
except ImportError:
    sys.exit('Brak pyserial: python -m pip install pyserial')

from model_lab5 import Model

N_MAC = 64 * 32 + 32 * 10   # 2368
OPIS_WARIANTU = {
    'f': 'float32, pętle w C',
    'i': 'int8, pętle w C',
    'a': 'int8, ESP-NN ANSI C (warstwa 1) + C',
    'n': 'int8, ESP-NN zoptymalizowany PIE (warstwa 1) + C',
}

# Log systemowy ESP-IDF ma postać „I (20) boot: …”, „W (212) rtcinit: …”: to nie są odpowiedzi na komendy.
LOG_IDF = re.compile(r'^[EWIDV] \(\d+\) ')
# Jaką linią zaczyna się odpowiedź na daną komendę (pierwsza litera komendy → początek odpowiedzi).
# Linia „E …” (błąd komendy) jest odpowiedzią na każdą komendę.
ODPOWIEDZ = {'?': 'I lab5', 'w': 'W ', 'c': 'C ', 'm': 'M ', 'x': 'X ', 'g': 'G ', 'd': 'R ', 't': 'R ',
             'b': 'B ', 'i': 'I bezczynnosc', 'j': 'I bezczynnosc', 's': 'S '}


def to_odpowiedz(cmd, txt):
    """Czy linia `txt` jest odpowiedzią płytki na komendę `cmd` (a nie logiem startowym albo powitaniem)?"""
    if LOG_IDF.match(txt):
        return False
    if txt.startswith('E '):
        return True
    pocz = ODPOWIEDZ.get(cmd[:1])
    if pocz is None:
        return False
    if cmd[:1] == '?':
        return txt.startswith(pocz) and ' idf=' in txt   # powitanie „I lab5 1.0 gotowy” to nie odpowiedź na ?
    return txt.startswith(pocz)


# ----------------------------------------------------------------------------- port
def natywne_usb(port):
    """Czy port to natywne USB układu ESP32-S3 (USB Serial/JTAG, VID 0x303A firmy Espressif)?"""
    try:
        from serial.tools import list_ports
        for p in list_ports.comports():
            if p.device == port:
                return p.vid == 0x303A
    except Exception:
        pass
    return False


class Plytka:
    def __init__(self, port, baud=115200, timeout=3.0, czekaj=True):
        # Natywne USB ESP32-S3 (USB Serial/JTAG, VID 303A): DTR i RTS sterują resetem i trybem programowania układu,
        # więc wyłączamy je PRZED otwarciem. Gniazdo z mostkiem (CH343, CP2102): zostają domyślne (oba włączone),
        # bo przy dwóch tranzystorach stan „oba tak samo” nie resetuje płytki, a zmiana jednej linii naraz mogłaby.
        self.s = serial.Serial()
        self.s.port, self.s.baudrate, self.s.timeout = port, baud, timeout
        if natywne_usb(port):
            self.s.dtr = False
            self.s.rts = False
        self.s.open()
        self.port = port
        time.sleep(0.3)
        self.s.reset_input_buffer()
        if czekaj:   # płytka mogła się zrestartować przy otwarciu portu (Linux): czekamy, aż odpowie (do ok. 3 s)
            for _ in range(3):
                r, _ = self.pytaj('?', timeout=1.0)
                if r and r.startswith('I lab5'):
                    break

    def zamknij(self):
        self.s.close()

    def pytaj(self, cmd, timeout=None, co_ile=None):
        """Wysyła jedną komendę, zwraca pierwszą linię, która jest odpowiedzią na nią (logi startowe ESP-IDF
        i powitanie po restarcie płytki pomija). `co_ile` (s): przy długich komendach wypisuje, ile minęło."""
        tmax = self.s.timeout if timeout is None else timeout
        stary = self.s.timeout
        self.s.timeout = min(1.0, tmax)   # readline wraca od razu po '\n'; to tylko górna granica jednego czekania
        self.s.reset_input_buffer()
        t0 = time.perf_counter()
        nast = co_ile
        self.s.write((cmd + '\n').encode('ascii'))
        self.s.flush()
        try:
            while True:
                linia = self.s.readline()
                teraz = time.perf_counter() - t0
                if linia:
                    txt = linia.decode('ascii', errors='replace').strip()
                    if txt and to_odpowiedz(cmd, txt):
                        return txt, teraz
                    # pusta linia, log systemowy, powitanie: pomijamy
                if teraz >= tmax:
                    return None, teraz
                if co_ile and teraz >= nast:
                    print('  … %.0f s' % teraz, flush=True)
                    nast += co_ile
        finally:
            self.s.timeout = stary

    def ustaw(self, wariant=None, mhz=None, wagi=None, przerwania=None):
        if wariant:
            r, _ = self.pytaj('w %s' % wariant)
            if not r or not r.startswith('W'):
                sys.exit('Płytka nie przyjęła wariantu %s: %s' % (wariant, r))
        if mhz:
            r, _ = self.pytaj('c %d' % mhz)
            if not r or not r.startswith('C'):
                sys.exit('Płytka nie przyjęła zegara %d MHz: %s' % (mhz, r))
        if wagi:
            r, _ = self.pytaj('m %d' % (1 if wagi == 'ram' else 0))
        if przerwania is not None:
            r, _ = self.pytaj('x %d' % przerwania)

    def info(self):
        for _ in range(3):   # po restarcie płytka przez ok. 0,5 s się uruchamia i nie słucha
            r, _ = self.pytaj('?')
            if r and r.startswith('I lab5'):
                break
        else:
            sys.exit('Płytka nie odpowiada na „?” (port %s). Odłącz i podłącz kabel, odczekaj 3 s.' % self.port)
        d = {}
        for czesc in r.split()[1:]:
            if '=' in czesc:
                k, v = czesc.split('=', 1)
                d[k] = v
        d['_linia'] = r
        d['_gniazdo'] = 'gniazdo USB (natywne)' if natywne_usb(self.port) else 'gniazdo COM (mostek USB-UART)'
        return d


def kandydaci():
    porty = [p.device for p in serial.tools.list_ports.comports()]
    # natywny USB ESP32-S3 zgłasza się na Linuksie jako ttyACM, mostek UART jako ttyUSB; na Windows oba to COMx
    return sorted(porty, key=lambda p: (0 if 'ACM' in p else 1, p))


def znajdz_port(podany=None, cicho=False):
    if podany:
        return podany
    for p in kandydaci():
        try:
            pl = Plytka(p, timeout=0.8, czekaj=False)
            r, _ = pl.pytaj('?')
            if not r:
                r, _ = pl.pytaj('?')   # druga próba: płytka mogła się właśnie zrestartować przy otwarciu portu
            pl.zamknij()
            if r and 'lab5' in r:
                if not cicho:
                    print('Płytka odpowiada na porcie %s' % p)
                return p
        except (serial.SerialException, OSError):
            continue
    sys.exit('Nie widzę płytki na żadnym porcie (%s). Kabel z liniami danych? Drugie gniazdo USB płytki?'
             % (', '.join(kandydaci()) or 'brak portów'))


# ----------------------------------------------------------------------------- pomiary
def parsuj_R(r):
    cz = r.split()
    # R <wariant> <takty> <takty_w1> <us> <cyfra> <10 wyników>
    return {'wariant': cz[1], 'takty': int(cz[2]), 'takty_w1': int(cz[3]), 'us': int(cz[4]),
            'cyfra': int(cz[5]), 'wyn': np.array([int(v) for v in cz[6:16]], dtype=np.int64)}


def hex_cyfry(px):
    return ''.join('%02x' % int(v) for v in px)


def zmierz_cyfry(pl, model, n_cyfr, wariant, pokazuj=True):
    X, y = model.X_test[:n_cyfr], model.y_test[:n_cyfr]
    wz_int, _ = model.int8(X)
    wz_f = model.float32(X)
    wyniki = []
    rt = []
    zle = []
    for k in range(n_cyfr):
        r, dt = pl.pytaj('d ' + hex_cyfry(X[k]))
        if not r or not r.startswith('R '):
            sys.exit('Brak odpowiedzi dla cyfry %d: %s' % (k, r))
        w = parsuj_R(r)
        rt.append(dt)
        if wariant == 'f':
            ok = (w['cyfra'] == int(wz_f[k].argmax())) and np.max(np.abs(w['wyn'] / 1000.0 - wz_f[k])) < 0.05
        else:
            ok = (w['cyfra'] == int(wz_int[k].argmax())) and np.array_equal(w['wyn'], wz_int[k])
        if not ok:
            zle.append(k)
        w['ok'] = ok
        w['trafna'] = (w['cyfra'] == int(y[k]))
        wyniki.append(w)
        if pokazuj and (k + 1) % 50 == 0:
            print('  %d/%d cyfr…' % (k + 1, n_cyfr))
    return wyniki, rt, zle


def podsumuj(wyniki, rt, zle, wariant, mhz, n_cyfr, info, wagi='flash'):
    takty = [w['takty'] for w in wyniki]
    us = [w['us'] for w in wyniki]
    traf = sum(w['trafna'] for w in wyniki)
    zg = n_cyfr - len(zle)
    med_t = statistics.median(takty)
    med_us = statistics.median(us)
    med_rt = statistics.median(rt) * 1e6
    print('\nWariant %s (%s), zegar %d MHz, wagi w %s, %d cyfr' % (wariant, OPIS_WARIANTU[wariant], mhz, wagi, n_cyfr))
    print('  trafnych: %d/%d   zgodnych z NumPy %s: %d/%d%s' % (
        traf, n_cyfr, 'co do bitu' if wariant != 'f' else '(ta sama cyfra, wyniki ±0,05)', zg, n_cyfr,
        '' if not zle else '   RÓŻNIĄ SIĘ: ' + ', '.join(str(k) for k in zle[:10])))
    print('  takty na cyfrę: min %d, mediana %d, max %d   (%.2f taktu na MAC, %d MAC)' % (
        min(takty), med_t, max(takty), med_t / N_MAC, N_MAC))
    if wariant in ('a', 'n'):
        w1 = statistics.median(w['takty_w1'] for w in wyniki)
        print('  w tym warstwa 1 (ESP-NN, 2048 MAC): mediana %d taktów = %.2f taktu na MAC; warstwa 2 w C: ok. %d taktów' % (
            w1, w1 / 2048, med_t - w1))
    print('  czas liczenia (esp_timer): mediana %.1f µs, czyli %.0f cyfr/s, gdyby piksele były już w pamięci' % (
        med_us, 1e6 / med_us if med_us else 0))
    print('  odpowiedź przez USB (laptop → płytka → laptop): min %.2f ms, mediana %.2f ms, max %.2f ms' % (
        min(rt) * 1e3, med_rt / 1e3, max(rt) * 1e3))
    print('  z tego liczenie: %.1f %%' % (100.0 * med_us / med_rt))
    return {'traf': traf, 'zg': zg, 'med_t': med_t, 'med_us': med_us, 'med_rt_us': med_rt,
            'min_t': min(takty), 'max_t': max(takty)}


def linia_tablicy(info, wariant, mhz, p, moc=None, moc_skad='?', przep=None, jak='', n_cyfr=200):
    """TABLICA;platforma;sprzęt;wsad;opóźnienie µs;przepustowość cyfr/s;moc W;moc skąd;jak zmierzono"""
    def pl(v, prec=1):
        return ('%.*f' % (prec, v)).replace('.', ',')
    sprzet = 'ESP32-S3 %d MHz, %s, wagi w %s, %s' % (mhz, OPIS_WARIANTU[wariant], info.get('wagi', '?'),
                                                   info.get('_gniazdo', 'port USB'))
    if przep is None:
        przep = 1e6 / p['med_rt_us']
        jak_p = 'przepustowość = 1/opóźnienie przez USB'
    else:
        jak_p = 'przepustowość z pętli ciągłej na płytce (cyfry z pamięci)'
    s = 'TABLICA;ESP32-S3;%s;1;%s;%s;%s;%s;cyfry_lab5.py, %d cyfr, mediana; liczenie %s µs (esp_timer), %d taktów (licznik taktów); %s%s' % (
        sprzet, pl(p['med_rt_us'], 0), pl(przep, 0), pl(moc, 3) if moc is not None else '?', moc_skad,
        n_cyfr, pl(p['med_us'], 1), p['med_t'], jak_p, ('; ' + jak) if jak else '')
    return s


# ----------------------------------------------------------------------------- tryby
def tryb_port(a):
    for p in kandydaci():
        try:
            pl = Plytka(p, timeout=0.8, czekaj=False)
            r, dt = pl.pytaj('?')
            if not r:
                r, dt = pl.pytaj('?')
            pl.zamknij()
            if r and 'lab5' in r:
                print('%-14s odpowiada (%.0f ms): %s' % (p, dt * 1e3, r))
            else:
                print('%-14s cisza' % p)
        except (serial.SerialException, OSError) as e:
            print('%-14s nie da się otworzyć (%s)' % (p, e))
    if not kandydaci():
        print('Nie widzę żadnego portu szeregowego.')


def tryb_info(a):
    pl = Plytka(znajdz_port(a.port))
    d = pl.info()
    print(d['_linia'] if d else 'Brak odpowiedzi')
    pl.zamknij()


def tryb_test(a):
    model = Model(a.wagi_plik)
    pl = Plytka(znajdz_port(a.port))
    pl.ustaw(a.wariant, a.mhz, a.wagi, a.przerwania)
    info = pl.info()
    print(info['_linia'])
    wyniki, rt, zle = zmierz_cyfry(pl, model, a.cyfr, a.wariant)
    p = podsumuj(wyniki, rt, zle, a.wariant, int(info['zegar_mhz']), a.cyfr, info, a.wagi)
    if p['zg'] == a.cyfr:
        print('\n' + linia_tablicy(info, a.wariant, int(info['zegar_mhz']), p, n_cyfr=a.cyfr))
        print('(moc: „?”; zmierz ją w trybie `moc`, wtedy linia TABLICA ma moc Z)')
    else:
        print('\nLinii TABLICA nie wypisuję: wyniki niezgodne z NumPy (inny plik wag? inne oprogramowanie na płytce?)')
    pl.zamknij()


def tryb_zegary(a):
    model = Model(a.wagi_plik)
    pl = Plytka(znajdz_port(a.port))
    pl.ustaw(a.wariant, None, a.wagi, a.przerwania)
    print('Wariant %s (%s), %d cyfr na zegar' % (a.wariant, OPIS_WARIANTU[a.wariant], a.cyfr))
    print('%-8s %-16s %-14s %-12s %-14s' % ('zegar', 'takty (mediana)', 'µs (mediana)', 'cyfr/s', 'przez USB (ms)'))
    wiersze = []
    for mhz in (80, 160, 240):
        pl.ustaw(mhz=mhz)
        wyniki, rt, zle = zmierz_cyfry(pl, model, a.cyfr, a.wariant, pokazuj=False)
        t = statistics.median(w['takty'] for w in wyniki)
        us = statistics.median(w['us'] for w in wyniki)
        print('%-8d %-16d %-14.1f %-12.0f %-14.2f%s' % (mhz, t, us, 1e6 / us, statistics.median(rt) * 1e3,
                                                      '' if not zle else '  NIEZGODNE: %d cyfr' % len(zle)))
        wiersze.append((mhz, t, us))
    print('\nTakty na cyfrę nie zależą od zegara (ta sama praca), czas = takty / zegar.'
          ' Moc zmierz osobno dla każdego zegara w trybie `moc --mhz …`.')
    pl.ustaw(mhz=240)
    pl.zamknij()


def wczytaj_liczbe(pytanie):
    while True:
        s = input(pytanie).strip().replace(',', '.')
        if s == '':
            return None
        try:
            return float(s)
        except ValueError:
            print('  wpisz liczbę (np. 5,08) albo Enter, jeśli nie masz miernika')


def tryb_moc(a):
    model = Model(a.wagi_plik)
    pl = Plytka(znajdz_port(a.port))
    pl.ustaw(a.wariant, a.mhz, a.wagi, a.przerwania)
    info = pl.info()
    mhz = int(info['zegar_mhz'])
    print(info['_linia'])
    print('\nWariant %s (%s), zegar %d MHz.' % (a.wariant, OPIS_WARIANTU[a.wariant], mhz))
    print('Najpierw %d cyfr przez USB (sprawdzenie zgodności, opóźnienie do linii TABLICA)…' % a.cyfr)
    wyniki, rt, zle = zmierz_cyfry(pl, model, a.cyfr, a.wariant, pokazuj=False)
    if zle:
        sys.exit('Wyniki niezgodne z NumPy dla cyfr %s; nie mierzę mocy.' % zle[:10])
    p = podsumuj(wyniki, rt, zle, a.wariant, mhz, a.cyfr, info, a.wagi)

    sek = a.sek
    print('\nW każdym z trzech stanów: poczekaj kilka sekund, aż odczyt miernika się ustali, i ZAPISZ na kartce '
          'napięcie [V] i prąd [mA]. Skrypt zapyta o nie dopiero po zakończeniu stanu (płytka w tym czasie nie słucha).')
    print('\n=== 1/3: PĘTLA CIĄGŁA przez %d s: płytka liczy cyfrę za cyfrą bez przerwy. ===' % sek)
    input('Enter, żeby wystartować pętlę… ')
    r, dt = pl.pytaj('b %d' % (sek * 1000), timeout=sek + 10, co_ile=5)
    if not r or not r.startswith('B '):
        sys.exit('Brak odpowiedzi z pętli: %s' % r)
    cz = r.split()
    n_inf, us_razem, tmin, tmax = int(cz[2]), int(cz[3]), int(cz[4]), int(cz[5])
    przep = n_inf / (us_razem / 1e6)
    print('Pętla: %d cyfr w %.2f s = %.0f cyfr/s (%.1f µs na cyfrę; takty min %d, max %d)' % (
        n_inf, us_razem / 1e6, przep, us_razem / n_inf, tmin, tmax))
    u_b = wczytaj_liczbe('  napięcie w trakcie pętli [V] (Enter = brak miernika): ')
    i_b = wczytaj_liczbe('  prąd w trakcie pętli [mA]: ') if u_b is not None else None

    print('\n=== 2/3: BEZCZYNNOŚĆ przez %d s: rdzeń śpi i czeka na przerwanie (vTaskDelay). ===' % sek)
    input('Enter… ')
    r, dt = pl.pytaj('i %d' % (sek * 1000), timeout=sek + 10, co_ile=5)
    u_i = wczytaj_liczbe('  napięcie w bezczynności [V] (Enter = pomiń): ')
    i_i = wczytaj_liczbe('  prąd w bezczynności [mA]: ') if u_i is not None else None

    print('\n=== 3/3: PĘTLA ZAJĘTOŚCI przez %d s: procesor „czeka”, ale nie śpi (kręci pustą pętlę). ===' % sek)
    input('Enter… ')
    r, dt = pl.pytaj('j %d' % (sek * 1000), timeout=sek + 10, co_ile=5)
    u_j = wczytaj_liczbe('  napięcie w pętli zajętości [V] (Enter = pomiń): ')
    i_j = wczytaj_liczbe('  prąd w pętli zajętości [mA]: ') if u_j is not None else None

    print('\n--- Wynik ---')
    moc = None
    if u_b is not None and i_b is not None:
        p_b = u_b * i_b / 1000.0
        moc = p_b
        print('Moc płytki w pętli ciągłej: %.3f W   (%.2f V × %.1f mA)' % (p_b, u_b, i_b))
        if u_b > 4.0:
            print('  (miernik USB mierzy na wejściu 5 V, przed stabilizatorem 3,3 V: to moc całej płytki razem ze '
                  'stratą w stabilizatorze; prąd jest prawie ten sam co po stronie 3,3 V)')
        e_brutto = p_b / przep
        print('Energia na jedną cyfrę, cała płytka: %.3f W / %.0f cyfr/s = %.1f µJ   → %.0f cyfr na dżul' % (
            p_b, przep, e_brutto * 1e6, 1.0 / e_brutto))
        if u_i is not None and i_i is not None:
            p_i = u_i * i_i / 1000.0
            print('Moc płytki w bezczynności (rdzeń śpi): %.3f W' % p_i)
            e_netto = (p_b - p_i) / przep
            print('Energia na cyfrę ponad bezczynność: (%.3f − %.3f) W / %.0f = %.1f µJ' % (p_b, p_i, przep, e_netto * 1e6))
            print('Gdyby płytka rozpoznawała jedną cyfrę na sekundę: liczenie %.1f µJ, czekanie %.0f mJ na sekundę, '
                  'czyli liczenie to %.4f %% energii.' % (e_netto * 1e6, p_i * 1e3, 100.0 * e_netto / (p_i + e_netto)))
        if u_j is not None and i_j is not None:
            p_j = u_j * i_j / 1000.0
            print('Moc płytki w pętli zajętości (czeka, nie śpi): %.3f W' % p_j)
    else:
        print('Bez odczytu miernika: moc w linii TABLICA zostaje „?”. Poproś zespół z miernikiem o odczyt dla tego samego wariantu i zegara.')
    print('\n' + linia_tablicy(info, a.wariant, mhz, p, moc=moc, moc_skad='Z' if moc else '?', przep=przep,
                               jak='moc z miernika USB w pętli ciągłej %d s' % sek if moc else '', n_cyfr=a.cyfr))
    pl.zamknij()


def tryb_warianty(a):
    model = Model(a.wagi_plik)
    pl = Plytka(znajdz_port(a.port))
    pl.ustaw(None, a.mhz, a.wagi, a.przerwania)
    info = pl.info()
    mhz = int(info['zegar_mhz'])
    print('Zegar %d MHz, wagi w %s, %d cyfr na wariant' % (mhz, a.wagi, a.cyfr))
    print('%-3s %-50s %-9s %-12s %-10s %-9s %-10s' % ('w', 'opis', 'trafne', 'zgodne', 'takty', 'takt/MAC', 'µs'))
    for wariant in 'fian':
        pl.ustaw(wariant=wariant)
        wyniki, rt, zle = zmierz_cyfry(pl, model, a.cyfr, wariant, pokazuj=False)
        t = statistics.median(w['takty'] for w in wyniki)
        us = statistics.median(w['us'] for w in wyniki)
        print('%-3s %-50s %-9s %-12s %-10d %-9.2f %-10.1f' % (
            wariant, OPIS_WARIANTU[wariant], '%d/%d' % (sum(w['trafna'] for w in wyniki), a.cyfr),
            '%d/%d' % (a.cyfr - len(zle), a.cyfr), t, t / N_MAC, us))
    pl.zamknij()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('tryb', choices=['port', 'info', 'test', 'zegary', 'moc', 'warianty'])
    ap.add_argument('--port')
    ap.add_argument('--wariant', default='i', choices=list('fian'))
    ap.add_argument('--mhz', type=int, default=None, choices=[80, 160, 240])
    ap.add_argument('--wagi', default='flash', choices=['flash', 'ram'])
    ap.add_argument('--przerwania', type=int, default=None, choices=[0, 1], help='1 = wyłączone w czasie liczenia')
    ap.add_argument('--cyfr', type=int, default=200)
    ap.add_argument('--sek', type=int, default=20)
    ap.add_argument('--wagi-plik', default='dane/wagi_cyfry.npz')
    a = ap.parse_args()
    if a.tryb in ('zegary', 'warianty') and a.cyfr == 200:
        a.cyfr = 50
    if a.tryb == 'test' and a.mhz is None:
        a.mhz = 240
    {'port': tryb_port, 'info': tryb_info, 'test': tryb_test, 'zegary': tryb_zegary,
     'moc': tryb_moc, 'warianty': tryb_warianty}[a.tryb](a)


if __name__ == '__main__':
    main()
