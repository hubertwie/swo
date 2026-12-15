/* Sieć od cyfr 64 → 32 → 10 (lab 1) w czterech wariantach. Plik przenośny: kompiluje się też na
 * komputerze (host/test_host.c), bez ESP-IDF. Wariant `n` (ESP-NN zoptymalizowany) tylko na ESP32-S3. */
#pragma once
#include <stdint.h>

#define SIEC_N_WE 64
#define SIEC_N_UKR 32
#define SIEC_N_WY 10

/* Wskaźniki na wagi: tablice z wagi.h (flash) albo ich kopia w RAM (komenda `m 1`). */
typedef struct {
    const float   *W1f, *b1f, *W2f, *b2f;
    const int8_t  *W1q, *W2q;      /* każda tablica ma PAD_WAG bajtów zapasu na końcu */
    const int32_t *b1q, *b2q;
} siec_wagi_t;

typedef enum {
    WAR_FLOAT = 'f',   /* float32, zwykłe pętle w C, jednostka zmiennoprzecinkowa rdzenia */
    WAR_INT8_C = 'i',  /* int8, zwykłe pętle w C (ta sama arytmetyka co FPGA z lab 4, z zaokrągleniem) */
    WAR_NN_ANSI = 'a', /* warstwa 1: ESP-NN w wersji ANSI C (kod referencyjny biblioteki); warstwa 2 w C */
    WAR_NN_OPT = 'n',  /* warstwa 1: ESP-NN zoptymalizowany (asembler z instrukcjami PIE); warstwa 2 w C */
} siec_wariant_t;

/* px: 64 pikseli 0..16. out: 10 wyników (int32 dla wariantów całkowitych; float przez rzutowanie
 * dla WAR_FLOAT, patrz siec_float). h_out (opcjonalnie, może być NULL): 32 aktywacje 0..255.
 * Zwraca cyfrę (argmax, przy remisie mniejsza). */
int siec_int8_c(const uint8_t *px, int32_t *out, uint8_t *h_out, const siec_wagi_t *w);
int siec_float(const uint8_t *px, float *out, const siec_wagi_t *w);
/* Warstwa 1 przez ESP-NN (ansi = 1: wersja ANSI C; 0: zoptymalizowana), warstwa 2 w C.
 * bufor_we: 64 (+32 zapasu) bajtów wyrównanych do 16 B, wymagane przez jądro ESP-NN. */
int siec_int8_nn(const uint8_t *px, int32_t *out, uint8_t *h_out, const siec_wagi_t *w, int ansi,
                 int8_t *bufor_we);
int siec_argmax_i32(const int32_t *v, int n);
int siec_argmax_f(const float *v, int n);
