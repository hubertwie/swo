"""Generuje firmware/main/wagi.h (wagi float32 i int8, 200 cyfr testowych) oraz dane/wzorzec_lab5.txt.

Uruchom z katalogu lab5 (tam, gdzie cyfry_lab5.py):  python3 gen_wagi.py
"""
import numpy as np
from model_lab5 import Model, K, ZAOKR

m = Model()


def tab(nazwa, typ, a, pad=0, fmt='%d', na_wiersz=16):
    a = np.asarray(a).ravel()
    s = 'static const %s %s[%d] __attribute__((aligned(16))) = {\n' % (typ, nazwa, a.size + pad)
    for i in range(0, a.size, na_wiersz):
        s += '    ' + ', '.join(fmt % v for v in a[i:i + na_wiersz]) + ',\n'
    if pad:
        s += '    ' + ', '.join(['0'] * pad) + '  /* zapas: jadro ESP-NN czyta do 31 B za koncem */\n'
    return s + '};\n\n'


h = '/* Plik generowany przez host/gen_wagi.py z dane/wagi_cyfry.npz (wagi z lab 1). NIE EDYTOWAC RECZNIE. */\n'
h += '#pragma once\n#include <stdint.h>\n\n'
h += '#define N_WE 64\n#define N_UKR 32\n#define N_WY 10\n#define N_TEST %d\n' % m.X_test.shape[0]
h += '#define K_PRZES %d        /* przesuniecie aktywacji warstwy 1 (lab 4: K = 6) */\n' % K
h += '#define ZAOKR %d          /* +32 przed >> 6: zaokraglenie zamiast obciecia (jak ESP-NN) */\n' % ZAOKR
h += '#define PAD_WAG 32        /* bajty zapasu za tablicami wag dla jadra ESP-NN */\n\n'
h += '/* --- float32 (wariant f): siec uczona na x/16 --- */\n'
h += tab('W1f', 'float', m.W1, fmt='%.9ef', na_wiersz=8)
h += tab('b1f', 'float', m.b1, fmt='%.9ef', na_wiersz=8)
h += tab('W2f', 'float', m.W2, fmt='%.9ef', na_wiersz=8)
h += tab('b2f', 'float', m.b2, fmt='%.9ef', na_wiersz=8)
h += '/* --- int8 (warianty i, a, n): symetrycznie, skala na warstwe: s1 = %.4f, s2 = %.4f --- */\n' % (m.s1, m.s2)
h += tab('W1q', 'int8_t', m.W1q, pad=32)
h += tab('b1q', 'int32_t', m.b1q)
h += tab('W2q', 'int8_t', m.W2q, pad=32)
h += tab('b2q', 'int32_t', m.b2q)
h += '/* --- 200 cyfr testowych z lab 1 (piksele 0..16) i ich etykiety --- */\n'
h += tab('cyfry_test', 'uint8_t', m.X_test, na_wiersz=32)
h += tab('y_test', 'uint8_t', m.y_test, na_wiersz=40)

with open('firmware/main/wagi.h', 'w') as f:
    f.write(h)

# wzorzec: dla kazdej cyfry testowej 10 wynikow int8 i cyfra (do testu na hoscie i w QEMU)
out, hh = m.int8(m.X_test)
with open('dane/wzorzec_lab5.txt', 'w') as f:
    f.write('# nr cyfra_int8 wyniki_int8[10] | cyfra_float wyniki_float[10]\n')
    of = m.float32(m.X_test)
    for i in range(len(out)):
        f.write('%d %d %s | %d %s\n' % (i, out[i].argmax(), ' '.join(str(v) for v in out[i]),
                                        of[i].argmax(), ' '.join('%.4f' % v for v in of[i])))
np.savez('dane/wagi_int8_lab5.npz', W1q=m.W1q.astype(np.int8), b1q=m.b1q.astype(np.int32),
         W2q=m.W2q.astype(np.int8), b2q=m.b2q.astype(np.int32), K=K, ZAOKR=ZAOKR, s1=m.s1, s2=m.s2)
print('wagi.h: %d bajtow; int8 trafne %d/200' % (len(h), (out.argmax(1) == m.y_test).sum()))
