/* Sieć od cyfr w czterech wariantach. Kod celowo prosty: to są te same pętle, które pisaliście
 * na lab 1 w Pythonie i C++. Kompilator (GCC dla Xtensa, -O2) nie używa tu instrukcji wektorowych;
 * robi to dopiero biblioteka ESP-NN w wariancie `n`. */
#include "siec.h"
#include "wagi.h"   /* K_PRZES, ZAOKR, PAD_WAG */

#ifndef HOST
/* sdkconfig.h MUSI być przed esp_nn.h: bez niego nagłówek nie widzi CONFIG_NN_OPTIMIZED i po cichu zamienia
 * esp_nn_fully_connected_s8 na wersję ANSI C (błąd wersji 1.0–1.2: wariant `n` liczył tym samym kodem co `a`). */
#include "sdkconfig.h"
#include "esp_nn.h"
#if defined(CONFIG_NN_OPTIMIZED) && !defined(ARCH_ESP32_S3)
#error "ESP-NN: brak ścieżki zoptymalizowanej dla ESP32-S3 (sprawdź sdkconfig)"
#endif
#endif
#include "esp_nn_ansi_headers.h"

int siec_argmax_i32(const int32_t *v, int n)
{
    int k = 0;
    for (int i = 1; i < n; i++) if (v[i] > v[k]) k = i;   /* remis: mniejsza cyfra, jak w NumPy */
    return k;
}

int siec_argmax_f(const float *v, int n)
{
    int k = 0;
    for (int i = 1; i < n; i++) if (v[i] > v[k]) k = i;
    return k;
}

/* ---- wariant i: int8 w C -------------------------------------------------------------------
 * Warstwa 1: acc = Σ w·x (int32), h = min(max((acc + b + 32) >> 6, 0), 255)   (jak lab 4, z zaokrągleniem)
 * Warstwa 2: out = Σ w·h + b (int32), cyfra = argmax.                                           */
int siec_int8_c(const uint8_t *px, int32_t *out, uint8_t *h_out, const siec_wagi_t *w)
{
    uint8_t h[SIEC_N_UKR];
    for (int n = 0; n < SIEC_N_UKR; n++) {
        const int8_t *wr = w->W1q + n * SIEC_N_WE;
        int32_t acc = 0;
        for (int i = 0; i < SIEC_N_WE; i++) {
            acc += (int32_t)wr[i] * (int32_t)px[i];           /* <- MAC */
        }
        int32_t s = (acc + w->b1q[n] + ZAOKR) >> K_PRZES;      /* przesunięcie arytmetyczne (ze znakiem) */
        if (s < 0) s = 0;                                      /* ReLU */
        if (s > 255) s = 255;                                  /* nasycenie zamiast zawinięcia */
        h[n] = (uint8_t)s;
    }
    for (int n = 0; n < SIEC_N_WY; n++) {
        const int8_t *wr = w->W2q + n * SIEC_N_UKR;
        int32_t acc = 0;
        for (int i = 0; i < SIEC_N_UKR; i++) {
            acc += (int32_t)wr[i] * (int32_t)h[i];
        }
        out[n] = acc + w->b2q[n];
    }
    if (h_out) for (int n = 0; n < SIEC_N_UKR; n++) h_out[n] = h[n];
    return siec_argmax_i32(out, SIEC_N_WY);
}

/* ---- wariant f: float32 w C (sieć uczona na x/16) ---------------------------------------- */
int siec_float(const uint8_t *px, float *out, const siec_wagi_t *w)
{
    float x[SIEC_N_WE], h[SIEC_N_UKR];
    for (int i = 0; i < SIEC_N_WE; i++) x[i] = (float)px[i] * (1.0f / 16.0f);
    for (int n = 0; n < SIEC_N_UKR; n++) {
        const float *wr = w->W1f + n * SIEC_N_WE;
        float acc = w->b1f[n];
        for (int i = 0; i < SIEC_N_WE; i++) acc += wr[i] * x[i];
        h[n] = acc > 0.0f ? acc : 0.0f;
    }
    for (int n = 0; n < SIEC_N_WY; n++) {
        const float *wr = w->W2f + n * SIEC_N_UKR;
        float acc = w->b2f[n];
        for (int i = 0; i < SIEC_N_UKR; i++) acc += wr[i] * h[i];
        out[n] = acc;
    }
    return siec_argmax_f(out, SIEC_N_WY);
}

/* ---- warianty a i n: warstwa 1 przez ESP-NN -----------------------------------------------
 * esp_nn_fully_connected_s8 liczy: out = clamp( requant(Σ (x + in_off)·w + b) + out_off, min, max )
 * w formacie int8 jak TensorFlow Lite. Parametry dobrane tak, żeby wyszło dokładnie
 * (acc + b + 32) >> 6 z nasyceniem 0..255:
 *   in_off = 0 (piksele 0..16 są już int8), mult = 2^31 − 1 (≈ 1,0), shift = −6 (dzielenie przez 64
 *   z zaokrągleniem), out_off = −128 (wynik int8 = h − 128), min/max = −128..127 (= h w 0..255).
 * Warstwa 2 (320 z 2368 mnożeń) zostaje w C, bo potrzebujemy 10 wyników 32-bitowych do porównania
 * z NumPy co do bitu, a ESP-NN oddaje tylko int8.                                                 */
int siec_int8_nn(const uint8_t *px, int32_t *out, uint8_t *h_out, const siec_wagi_t *w, int ansi,
                 int8_t *bufor_we)
{
    int8_t h8[SIEC_N_UKR];
    for (int i = 0; i < SIEC_N_WE; i++) bufor_we[i] = (int8_t)px[i];
    if (ansi) {
        esp_nn_fully_connected_s8_ansi(bufor_we, 0, SIEC_N_WE, w->W1q, 0, w->b1q, h8, SIEC_N_UKR,
                                       -128, -K_PRZES, 0x7fffffff, -128, 127);
    } else {
#ifdef HOST
        return -1;   /* na komputerze nie ma jądra dla ESP32-S3 */
#else
        esp_nn_fully_connected_s8(bufor_we, 0, SIEC_N_WE, w->W1q, 0, w->b1q, h8, SIEC_N_UKR,
                                  -128, -K_PRZES, 0x7fffffff, -128, 127);
#endif
    }
    for (int n = 0; n < SIEC_N_WY; n++) {
        const int8_t *wr = w->W2q + n * SIEC_N_UKR;
        int32_t acc = 0;
        for (int i = 0; i < SIEC_N_UKR; i++) {
            acc += (int32_t)wr[i] * ((int32_t)h8[i] + 128);      /* h = h8 + 128 */
        }
        out[n] = acc + w->b2q[n];
    }
    if (h_out) for (int n = 0; n < SIEC_N_UKR; n++) h_out[n] = (uint8_t)(h8[n] + 128);
    return siec_argmax_i32(out, SIEC_N_WY);
}
