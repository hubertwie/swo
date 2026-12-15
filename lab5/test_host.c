/* Test siec.c na komputerze: 200 cyfr testowych przez warianty i (int8 C), a (ESP-NN ANSI C) i f (float),
 * porównanie z wzorcem NumPy (dane/wzorzec_lab5.txt). Kompilacja: patrz Makefile (cel `host`). */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "siec.h"
#include "wagi.h"

int main(int argc, char **argv)
{
    const char *plik = argc > 1 ? argv[1] : "dane/wzorzec_lab5.txt";
    FILE *f = fopen(plik, "r");
    if (!f) { perror(plik); return 1; }
    siec_wagi_t w = { W1f, b1f, W2f, b2f, W1q, W2q, b1q, b2q };
    static int8_t bufor[SIEC_N_WE + PAD_WAG] __attribute__((aligned(16)));
    char linia[2048];
    int n = 0, ok_i = 0, ok_a = 0, ok_f = 0, traf_i = 0, traf_f = 0, zg_if = 0;
    double max_df = 0;
    while (fgets(linia, sizeof linia, f)) {
        if (linia[0] == '#') continue;
        int nr, cyf, wz[10], cyf_f; float wzf[10];
        char *p = linia;
        int k;
        if (sscanf(p, "%d %d%n", &nr, &cyf, &k) != 2) continue;
        p += k;
        for (int i = 0; i < 10; i++) { sscanf(p, "%d%n", &wz[i], &k); p += k; }
        p = strchr(p, '|') + 1;
        sscanf(p, "%d%n", &cyf_f, &k); p += k;
        for (int i = 0; i < 10; i++) { sscanf(p, "%f%n", &wzf[i], &k); p += k; }

        int32_t oi[10], oa[10]; float of[10];
        int ci = siec_int8_c(cyfry_test + nr * 64, oi, NULL, &w);
        int ca = siec_int8_nn(cyfry_test + nr * 64, oa, NULL, &w, 1, bufor);
        int cf = siec_float(cyfry_test + nr * 64, of, &w);
        int zi = (ci == cyf) && !memcmp(oi, wz, sizeof wz);
        int za = (ca == cyf) && !memcmp(oa, wz, sizeof wz);
        int zf = (cf == cyf_f);
        for (int i = 0; i < 10; i++) { double d = of[i] - wzf[i]; if (d < 0) d = -d; if (d > max_df) max_df = d; }
        if (!zi) printf("cyfra %d: int8 C rozni sie od NumPy (cyfra %d, wzorzec %d)\n", nr, ci, cyf);
        if (!za) printf("cyfra %d: ESP-NN ANSI rozni sie od NumPy (cyfra %d, wzorzec %d; wynik0 %d vs %d)\n", nr, ca, cyf, (int)oa[0], wz[0]);
        if (!zf) printf("cyfra %d: float rozni sie od NumPy (cyfra %d, wzorzec %d)\n", nr, cf, cyf_f);
        ok_i += zi; ok_a += za; ok_f += zf; n++;
        traf_i += (ci == y_test[nr]); traf_f += (cf == y_test[nr]); zg_if += (ci == cf);
    }
    fclose(f);
    printf("cyfr: %d\n int8 C      : %d/%d co do bitu z NumPy, trafnych %d\n ESP-NN ANSI : %d/%d co do bitu z NumPy\n float32     : %d/%d ta sama cyfra co NumPy, trafnych %d, max |roznica wyniku| = %.4g\n int8 vs float: ta sama cyfra %d/%d\n",
           n, ok_i, n, traf_i, ok_a, n, ok_f, n, traf_f, max_df, zg_if, n);
    return (ok_i == n && ok_a == n && ok_f == n) ? 0 : 2;
}
