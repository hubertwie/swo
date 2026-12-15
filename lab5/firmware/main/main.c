/* Lab 5: sieć od cyfr na ESP32-S3. Konsola tekstowa na obu portach USB płytki (natywny USB i mostek UART0),
 * ta sama na każdym. Komputer (cyfry_lab5.py) wysyła komendy, układ odpowiada jedną linią.
 *
 * Komendy (każda zakończona \n):
 *   ?                informacje o układzie i ustawieniach
 *   w f|i|a|n        wariant sieci (float / int8 C / ESP-NN ANSI / ESP-NN zoptymalizowany)
 *   c 80|160|240     zegar procesora w MHz
 *   m 0|1            wagi: 0 = w pamięci flash (przez pamięć podręczną), 1 = kopia w RAM
 *   x 0|1            przerwania w czasie liczenia: 1 = wyłączone (pomiar bez rozrzutu od systemu)
 *   g <gpio>|-1      nóżka, która jest w stanie wysokim w czasie liczenia (do PPK2 / oscyloskopu)
 *   d <128 cyfr hex> rozpoznaj cyfrę (64 piksele 0..16, po 2 znaki hex na piksel)
 *   t <nr>           rozpoznaj cyfrę testową nr 0..199 z pamięci flash
 *   b <ms>           pętla ciągła: licz cyfry testowe jedna po drugiej przez <ms> milisekund (do miernika)
 *   i <ms>           bezczynność z uśpionym rdzeniem (vTaskDelay: procesor czeka na przerwanie)
 *   j <ms>           bezczynność z pętlą zajętości (procesor "czeka", ale nie śpi)
 *   s <ms> <n>       n razy: jedna inferencja + light sleep na <ms> ms (dla mini-projektu D1; na porcie
 *                    natywnym USB połączenie może się zerwać, wynik przyjdzie po przebudzeniu)
 * Odpowiedzi:
 *   R <wariant> <takty> <takty_warstwy_1> <us> <cyfra> <10 wyników>      (dla `d` i `t`; float: wyniki *1000 jako int)
 *   B <wariant> <liczba_inferencji> <us_razem> <takty_min> <takty_max>
 *   I ... / W ... / C ... / M ... / X ... / G ... / S ... / E <komunikat błędu>
 * Wersja 1.1 (14.12.2026): przy starcie gasi diodę RGB WS2812 (GPIO48 i GPIO38), poza tym bez zmian względem 1.0.
 * Wersja 1.2 (14.12.2026): natywny USB naprawdę działa (w 1.0 i 1.1 plik urządzenia nie dawał się otworzyć: patrz app_main).
 * Wersja 1.3 (14.12.2026): wariant `n` naprawdę używa jądra ESP-NN z PIE (w 1.0–1.2 siec.c nie dołączał sdkconfig.h,
 *                            więc esp_nn.h podstawiał wersję ANSI C i `n` liczył tak samo jak `a`).
 */
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <fcntl.h>
#include <unistd.h>
#include <sys/select.h>
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "esp_timer.h"
#include "esp_cpu.h"
#include "esp_pm.h"
#include "esp_sleep.h"
#include "esp_chip_info.h"
#include "esp_flash.h"
#include "esp_idf_version.h"
#include "esp_private/esp_clk.h"
#include "driver/gpio.h"
#include "driver/rmt_tx.h"
#include "esp_rom_sys.h"
#include "driver/uart.h"
#include "driver/uart_vfs.h"
#include "driver/usb_serial_jtag.h"
#include "driver/usb_serial_jtag_vfs.h"
#include "sdkconfig.h"
#include "esp_nn.h"
#include "esp_nn_ansi_headers.h"
#include "siec.h"
#include "wagi.h"

#define WERSJA "lab5 1.3"
#define GPIO_ZNACZNIK_DOMYSLNY 4

/* --- stan --- */
static siec_wariant_t wariant = WAR_INT8_C;
static int zegar_mhz = CONFIG_ESP_DEFAULT_CPU_FREQ_MHZ;
static int wagi_w_ram = 0;
static int bez_przerwan = 0;
static int gpio_znacznik = GPIO_ZNACZNIK_DOMYSLNY;
static bool usb_otwarty = false;   /* czy udało się otworzyć natywny USB (widać w odpowiedzi na `?`) */

static siec_wagi_t wagi_flash = { W1f, b1f, W2f, b2f, W1q, W2q, b1q, b2q };
static siec_wagi_t wagi_ram;
static const siec_wagi_t *wagi = &wagi_flash;
static int8_t bufor_we[SIEC_N_WE + PAD_WAG] __attribute__((aligned(16)));   /* dla jądra ESP-NN */

/* kopie wag w wewnętrznej pamięci RAM (DRAM), wyrównane do 16 B */
static float   ram_W1f[SIEC_N_UKR * SIEC_N_WE] __attribute__((aligned(16)));
static float   ram_W2f[SIEC_N_WY * SIEC_N_UKR] __attribute__((aligned(16)));
static float   ram_b1f[SIEC_N_UKR], ram_b2f[SIEC_N_WY];
static int8_t  ram_W1q[SIEC_N_UKR * SIEC_N_WE + PAD_WAG] __attribute__((aligned(16)));
static int8_t  ram_W2q[SIEC_N_WY * SIEC_N_UKR + PAD_WAG] __attribute__((aligned(16)));
static int32_t ram_b1q[SIEC_N_UKR], ram_b2q[SIEC_N_WY];

static void przygotuj_wagi_ram(void)
{
    memcpy(ram_W1f, W1f, sizeof ram_W1f); memcpy(ram_W2f, W2f, sizeof ram_W2f);
    memcpy(ram_b1f, b1f, sizeof ram_b1f); memcpy(ram_b2f, b2f, sizeof ram_b2f);
    memcpy(ram_W1q, W1q, sizeof ram_W1q); memcpy(ram_W2q, W2q, sizeof ram_W2q);
    memcpy(ram_b1q, b1q, sizeof ram_b1q); memcpy(ram_b2q, b2q, sizeof ram_b2q);
    wagi_ram = (siec_wagi_t){ ram_W1f, ram_b1f, ram_W2f, ram_b2f, ram_W1q, ram_W2q, ram_b1q, ram_b2q };
}

/* --- jedna inferencja z pomiarem taktów i czasu --- */
typedef struct {
    int cyfra;
    int32_t wyn[SIEC_N_WY];     /* float: wartości * 1000 */
    uint32_t takty, takty_w1;
    int64_t us;
} wynik_t;

/* Warstwa 1 osobno mierzymy tylko dla wariantów ESP-NN (tam jest podział na bibliotekę i C). */
static void inferencja(const uint8_t *px, wynik_t *r)
{
    uint32_t t0, t1, tw1 = 0;
    int64_t u0 = esp_timer_get_time();
    if (gpio_znacznik >= 0) gpio_set_level(gpio_znacznik, 1);
    portMUX_TYPE mux = portMUX_INITIALIZER_UNLOCKED;
    if (bez_przerwan) portENTER_CRITICAL(&mux);
    t0 = esp_cpu_get_cycle_count();
    switch (wariant) {
    case WAR_FLOAT: {
        float o[SIEC_N_WY];
        r->cyfra = siec_float(px, o, wagi);
        t1 = esp_cpu_get_cycle_count();
        for (int i = 0; i < SIEC_N_WY; i++) r->wyn[i] = (int32_t)(o[i] * 1000.0f);
        break; }
    case WAR_INT8_C:
        r->cyfra = siec_int8_c(px, r->wyn, NULL, wagi);
        t1 = esp_cpu_get_cycle_count();
        break;
    case WAR_NN_ANSI:
    case WAR_NN_OPT:
        /* całość (warstwa 1 w ESP-NN + warstwa 2 w C); udział samej warstwy 1 mierzy osobno takty_warstwy_1() */
        r->cyfra = siec_int8_nn(px, r->wyn, NULL, wagi, wariant == WAR_NN_ANSI, bufor_we);
        t1 = esp_cpu_get_cycle_count();
        break;
    default:
        r->cyfra = -1; t1 = t0;
    }
    if (bez_przerwan) portEXIT_CRITICAL(&mux);
    if (gpio_znacznik >= 0) gpio_set_level(gpio_znacznik, 0);
    r->us = esp_timer_get_time() - u0;
    r->takty = t1 - t0;
    r->takty_w1 = tw1;
}

/* Osobny pomiar samej warstwy 1 dla wariantów ESP-NN i int8 C (ta sama arytmetyka, bez warstwy 2). */
static uint32_t takty_warstwy_1(const uint8_t *px)
{
    int8_t h8[SIEC_N_UKR];
    for (int i = 0; i < SIEC_N_WE; i++) bufor_we[i] = (int8_t)px[i];
    uint32_t t0 = esp_cpu_get_cycle_count();
    if (wariant == WAR_NN_OPT) {
        esp_nn_fully_connected_s8(bufor_we, 0, SIEC_N_WE, wagi->W1q, 0, wagi->b1q, h8, SIEC_N_UKR,
                                  -128, -K_PRZES, 0x7fffffff, -128, 127);
    } else if (wariant == WAR_NN_ANSI) {
        esp_nn_fully_connected_s8_ansi(bufor_we, 0, SIEC_N_WE, wagi->W1q, 0, wagi->b1q, h8, SIEC_N_UKR,
                                       -128, -K_PRZES, 0x7fffffff, -128, 127);
    } else {
        return 0;
    }
    uint32_t t1 = esp_cpu_get_cycle_count();
    (void)h8;
    return t1 - t0;
}

/* --- obsługa komend; odpowiedź pisana do `out` (deskryptor portu, z którego przyszła komenda) --- */
static void odp(int fd, const char *s)
{
    write(fd, s, strlen(s));
}

static int ustaw_zegar(int mhz)
{
    if (mhz != 80 && mhz != 160 && mhz != 240) return -1;
    esp_pm_config_t cfg = { .max_freq_mhz = mhz, .min_freq_mhz = mhz, .light_sleep_enable = false };
    if (esp_pm_configure(&cfg) != ESP_OK) return -2;
    vTaskDelay(pdMS_TO_TICKS(20));   /* przełączenie zegara trwa chwilę */
    zegar_mhz = esp_clk_cpu_freq() / 1000000;
    return 0;
}

static int hex_nibble(char c)
{
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'a' && c <= 'f') return c - 'a' + 10;
    if (c >= 'A' && c <= 'F') return c - 'A' + 10;
    return -1;
}

static void wypisz_wynik(int fd, const wynik_t *r)
{
    char b[256];
    int n = snprintf(b, sizeof b, "R %c %lu %lu %lld %d", (char)wariant, (unsigned long)r->takty,
                     (unsigned long)r->takty_w1, (long long)r->us, r->cyfra);
    for (int i = 0; i < SIEC_N_WY; i++) n += snprintf(b + n, sizeof b - n, " %ld", (long)r->wyn[i]);
    snprintf(b + n, sizeof b - n, "\n");
    odp(fd, b);
}

static void komenda(int fd, char *linia)
{
    char b[320];
    /* obetnij końce linii i spacje */
    size_t len = strlen(linia);
    while (len && (linia[len - 1] == '\n' || linia[len - 1] == '\r' || linia[len - 1] == ' ')) linia[--len] = 0;
    while (*linia == ' ') linia++;
    if (!*linia) return;
    char k = linia[0];
    char *arg = linia + 1;
    while (*arg == ' ') arg++;

    switch (k) {
    case '?': {
        esp_chip_info_t ci; esp_chip_info(&ci);
        uint32_t flash = 0; esp_flash_get_size(NULL, &flash);
        snprintf(b, sizeof b,
                 "I %s idf=%s chip=ESP32-S3 rev=%d.%d rdzenie=%d zegar_mhz=%d wariant=%c wagi=%s przerwania=%s gpio=%d "
                 "flash_MB=%lu esp_nn=%s tick_hz=%d usb=%s\n",
                 WERSJA, esp_get_idf_version(), ci.revision / 100, ci.revision % 100, ci.cores, zegar_mhz,
                 (char)wariant, wagi_w_ram ? "ram" : "flash", bez_przerwan ? "wyl" : "wl", gpio_znacznik,
                 (unsigned long)(flash >> 20),
#ifdef CONFIG_NN_OPTIMIZED
                 "zoptymalizowany",
#else
                 "ansi",
#endif
                 CONFIG_FREERTOS_HZ, usb_otwarty ? "tak" : "nie");
        odp(fd, b);
        break; }
    case 'w':
        if (*arg == 'f' || *arg == 'i' || *arg == 'a' || *arg == 'n') {
            wariant = (siec_wariant_t)*arg;
            snprintf(b, sizeof b, "W %c\n", *arg); odp(fd, b);
        } else odp(fd, "E wariant: f i a n\n");
        break;
    case 'c': {
        int r = ustaw_zegar(atoi(arg));
        if (r == 0) { snprintf(b, sizeof b, "C %d\n", zegar_mhz); odp(fd, b); }
        else odp(fd, r == -1 ? "E zegar: 80 160 240\n" : "E esp_pm_configure\n");
        break; }
    case 'm':
        wagi_w_ram = atoi(arg) ? 1 : 0;
        wagi = wagi_w_ram ? &wagi_ram : &wagi_flash;
        snprintf(b, sizeof b, "M %d %s\n", wagi_w_ram, wagi_w_ram ? "ram" : "flash"); odp(fd, b);
        break;
    case 'x':
        bez_przerwan = atoi(arg) ? 1 : 0;
        snprintf(b, sizeof b, "X %d\n", bez_przerwan); odp(fd, b);
        break;
    case 'g': {
        int g = atoi(arg);
        if (gpio_znacznik >= 0) gpio_reset_pin(gpio_znacznik);
        gpio_znacznik = (g >= 0 && g < 49) ? g : -1;
        if (gpio_znacznik >= 0) { gpio_reset_pin(gpio_znacznik); gpio_set_direction(gpio_znacznik, GPIO_MODE_OUTPUT); gpio_set_level(gpio_znacznik, 0); }
        snprintf(b, sizeof b, "G %d\n", gpio_znacznik); odp(fd, b);
        break; }
    case 'd': {
        uint8_t px[SIEC_N_WE];
        if (strlen(arg) < 2 * SIEC_N_WE) { odp(fd, "E d: potrzeba 128 znakow hex\n"); break; }
        int zle = 0;
        for (int i = 0; i < SIEC_N_WE; i++) {
            int hi = hex_nibble(arg[2 * i]), lo = hex_nibble(arg[2 * i + 1]);
            if (hi < 0 || lo < 0) { zle = 1; break; }
            px[i] = (uint8_t)(hi * 16 + lo);
        }
        if (zle) { odp(fd, "E d: zly znak hex\n"); break; }
        wynik_t r; inferencja(px, &r);
        if (wariant == WAR_NN_ANSI || wariant == WAR_NN_OPT) r.takty_w1 = takty_warstwy_1(px);
        wypisz_wynik(fd, &r);
        break; }
    case 't': {
        int nr = atoi(arg);
        if (nr < 0 || nr >= N_TEST) { odp(fd, "E t: nr 0..199\n"); break; }
        wynik_t r; inferencja(cyfry_test + nr * SIEC_N_WE, &r);
        if (wariant == WAR_NN_ANSI || wariant == WAR_NN_OPT) r.takty_w1 = takty_warstwy_1(cyfry_test + nr * SIEC_N_WE);
        wypisz_wynik(fd, &r);
        break; }
    case 'b': {
        int ms = atoi(arg);
        if (ms <= 0 || ms > 600000) { odp(fd, "E b: ms 1..600000\n"); break; }
        int64_t start = esp_timer_get_time(), koniec = start + (int64_t)ms * 1000;
        uint32_t n = 0, tmin = 0xffffffffu, tmax = 0;
        wynik_t r;
        while (esp_timer_get_time() < koniec) {
            inferencja(cyfry_test + (n % N_TEST) * SIEC_N_WE, &r);
            if (r.takty < tmin) tmin = r.takty;
            if (r.takty > tmax) tmax = r.takty;
            n++;
            if ((n & 1023) == 0) vTaskDelay(0);   /* oddaj głos innym zadaniom o tym samym priorytecie (nie śpi) */
        }
        int64_t razem = esp_timer_get_time() - start;
        snprintf(b, sizeof b, "B %c %lu %lld %lu %lu\n", (char)wariant, (unsigned long)n, (long long)razem,
                 (unsigned long)tmin, (unsigned long)tmax);
        odp(fd, b);
        break; }
    case 'i': {
        int ms = atoi(arg);
        if (ms <= 0 || ms > 600000) { odp(fd, "E i: ms 1..600000\n"); break; }
        int64_t start = esp_timer_get_time();
        vTaskDelay(pdMS_TO_TICKS(ms));
        snprintf(b, sizeof b, "I bezczynnosc_spi %lld us\n", (long long)(esp_timer_get_time() - start)); odp(fd, b);
        break; }
    case 'j': {
        int ms = atoi(arg);
        if (ms <= 0 || ms > 600000) { odp(fd, "E j: ms 1..600000\n"); break; }
        int64_t start = esp_timer_get_time(), koniec = start + (int64_t)ms * 1000;
        volatile uint32_t licznik = 0;
        while (esp_timer_get_time() < koniec) { licznik++; if ((licznik & 0xffff) == 0) vTaskDelay(0); }
        snprintf(b, sizeof b, "I bezczynnosc_petla %lld us\n", (long long)(esp_timer_get_time() - start)); odp(fd, b);
        break; }
    case 's': {
        int ms = 0, n = 0;
        if (sscanf(arg, "%d %d", &ms, &n) != 2 || ms <= 0 || n <= 0 || n > 100000) { odp(fd, "E s: <ms> <n>\n"); break; }
        int64_t start = esp_timer_get_time();
        wynik_t r; uint32_t tsum = 0;
        for (int i = 0; i < n; i++) {
            inferencja(cyfry_test + (i % N_TEST) * SIEC_N_WE, &r);
            tsum += r.takty;
            esp_sleep_enable_timer_wakeup((uint64_t)ms * 1000);
            esp_light_sleep_start();
        }
        snprintf(b, sizeof b, "S %d %d %lld us srednio_taktow %lu\n", n, ms, (long long)(esp_timer_get_time() - start),
                 (unsigned long)(tsum / n));
        odp(fd, b);
        break; }
    default:
        odp(fd, "E nieznana komenda (? w c m x g d t b i j s)\n");
    }
}

/* --- dioda RGB (WS2812) na płytce: wygaszenie przy starcie (wersja 1.1) ---
 * Klony z dwoma gniazdami USB-C (np. YD-ESP32-S3) mają adresowalną diodę WS2812 na GPIO48 (DevKitC-1 v1.1: GPIO38).
 * Dioda pamięta ostatni odebrany kolor, a przy restarcie odbiera przypadkowe impulsy i świeci losowo (5–15 mA),
 * co psuje porównanie mocy „całej płytki” między płytkami. Wysyłamy jej jedną ramkę 24 zer (G = R = B = 0)
 * przez RMT (sprzętowy generator impulsów): bit 0 = 0,3 µs stanu wysokiego + 0,9 µs niskiego. Potem nóżka zostaje
 * wyjściem w stanie niskim. Błędy RMT ignorujemy: brak diody albo brak RMT (emulator) nie może zatrzymać startu. */
static void zgas_diode_rgb(int gpio)
{
    rmt_channel_handle_t kanal = NULL;
    rmt_tx_channel_config_t kcfg = {
        .gpio_num = gpio, .clk_src = RMT_CLK_SRC_DEFAULT, .resolution_hz = 10 * 1000 * 1000,
        .mem_block_symbols = 48, .trans_queue_depth = 1,
    };
    if (rmt_new_tx_channel(&kcfg, &kanal) == ESP_OK) {
        rmt_encoder_handle_t koder = NULL;
        rmt_bytes_encoder_config_t ecfg = {
            .bit0 = { .level0 = 1, .duration0 = 3, .level1 = 0, .duration1 = 9 },
            .bit1 = { .level0 = 1, .duration0 = 9, .level1 = 0, .duration1 = 3 },
            .flags.msb_first = 1,
        };
        if (rmt_new_bytes_encoder(&ecfg, &koder) == ESP_OK) {
            const uint8_t zera[3] = { 0, 0, 0 };
            rmt_transmit_config_t tcfg = { .loop_count = 0 };
            if (rmt_enable(kanal) == ESP_OK) {
                if (rmt_transmit(kanal, koder, zera, sizeof zera, &tcfg) == ESP_OK)
                    rmt_tx_wait_all_done(kanal, 50);
                rmt_disable(kanal);
            }
            rmt_del_encoder(koder);
        }
        rmt_del_channel(kanal);
    }
    gpio_config_t g = { .pin_bit_mask = 1ULL << gpio, .mode = GPIO_MODE_OUTPUT,
                        .pull_up_en = GPIO_PULLUP_DISABLE, .pull_down_en = GPIO_PULLDOWN_DISABLE,
                        .intr_type = GPIO_INTR_DISABLE };
    gpio_set_level(gpio, 0);
    gpio_config(&g);
    gpio_set_level(gpio, 0);
    esp_rom_delay_us(300);   /* stan niski > 280 µs: dioda zatwierdza ramkę (reset WS2812) */
}

/* --- dwa porty, jedna pętla: select() na obu deskryptorach --- */
static void czytaj_linie(int fd, char *buf, size_t rozm, size_t *n)
{
    char c;
    while (read(fd, &c, 1) == 1) {
        if (c == '\n' || c == '\r') {
            buf[*n] = 0;
            if (*n) komenda(fd, buf);
            *n = 0;
        } else if (*n < rozm - 1) {
            buf[(*n)++] = c;
        }
    }
}

void app_main(void)
{
    zgas_diode_rgb(48);   /* YD-ESP32-S3 i DevKitC-1 v1.0 */
    zgas_diode_rgb(38);   /* DevKitC-1 v1.1 */
    przygotuj_wagi_ram();
    gpio_reset_pin(gpio_znacznik);
    gpio_set_direction(gpio_znacznik, GPIO_MODE_OUTPUT);
    gpio_set_level(gpio_znacznik, 0);

    /* sterowniki obu portów: UART0 (mostek USB-UART na płytce) i natywny USB (USB Serial/JTAG) */
    uart_driver_install(UART_NUM_0, 1024, 0, 0, NULL, 0);
    uart_vfs_dev_use_driver(UART_NUM_0);
    uart_vfs_dev_port_set_rx_line_endings(UART_NUM_0, ESP_LINE_ENDINGS_LF);
    uart_vfs_dev_port_set_tx_line_endings(UART_NUM_0, ESP_LINE_ENDINGS_LF);
    usb_serial_jtag_driver_config_t ucfg = USB_SERIAL_JTAG_DRIVER_CONFIG_DEFAULT();
    usb_serial_jtag_driver_install(&ucfg);
    usb_serial_jtag_vfs_use_driver();
    usb_serial_jtag_vfs_set_rx_line_endings(ESP_LINE_ENDINGS_LF);
    usb_serial_jtag_vfs_set_tx_line_endings(ESP_LINE_ENDINGS_LF);

    int fd_uart = open("/dev/uart/0", O_RDWR | O_NONBLOCK);
    /* Natywny USB. Pułapka (błąd wersji 1.0 i 1.1): gdy USB Serial/JTAG jest konsolą POMOCNICZĄ (nasza konfiguracja:
     * główna UART0), ESP-IDF rejestruje jego plik urządzenia pod nazwą "/dev/secondary", a "/dev/usbserjtag" istnieje
     * tylko wtedy, gdy USB jest konsolą główną. open() zwracał -1 i program po cichu słuchał samego UART-u.
     * Rejestrujemy więc urządzenie sami; gdyby się nie udało, otwieramy je pod nazwą pomocniczą. */
    usb_serial_jtag_vfs_register();
    int fd_usb = open("/dev/usbserjtag", O_RDWR | O_NONBLOCK);
    if (fd_usb < 0) fd_usb = open("/dev/secondary", O_RDWR | O_NONBLOCK);
    usb_otwarty = (fd_usb >= 0);

    ustaw_zegar(CONFIG_ESP_DEFAULT_CPU_FREQ_MHZ);

    const char *hello = "I " WERSJA " gotowy (wpisz ? po informacje)\n";
    if (fd_uart >= 0) odp(fd_uart, hello);
    if (fd_usb >= 0) odp(fd_usb, hello);

    static char buf_u[400], buf_s[400];
    size_t n_u = 0, n_s = 0;
    while (1) {
        fd_set rfds; FD_ZERO(&rfds);
        int maxfd = -1;
        if (fd_uart >= 0) { FD_SET(fd_uart, &rfds); if (fd_uart > maxfd) maxfd = fd_uart; }
        if (fd_usb >= 0) { FD_SET(fd_usb, &rfds); if (fd_usb > maxfd) maxfd = fd_usb; }
        struct timeval tv = { .tv_sec = 1, .tv_usec = 0 };
        int r = select(maxfd + 1, &rfds, NULL, NULL, &tv);
        if (r <= 0) continue;
        if (fd_uart >= 0 && FD_ISSET(fd_uart, &rfds)) czytaj_linie(fd_uart, buf_u, sizeof buf_u, &n_u);
        if (fd_usb >= 0 && FD_ISSET(fd_usb, &rfds)) czytaj_linie(fd_usb, buf_s, sizeof buf_s, &n_s);
    }
}
