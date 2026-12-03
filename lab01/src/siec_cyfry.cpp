// =============================================================================
//  Sprzetowe wspomaganie obliczen AI -- Lab 1, czesc A
//  Siec od cyfr (64 -> 32 -> 10) w C++: ta sama siec, te same wagi, ten sam
//  pomiar co w notatniku z cwiczen 0 -- tylko bez interpretera Pythona.
//
//  WERSJA STUDENCKA -- uzupelnij linijke oznaczona TODO.
//
//  Kompilacja (trzy warianty do porownania; polecenia dla MSVC w README):
//      g++ -std=c++17 -O0                               siec_cyfry.cpp -o siec_O0
//      g++ -std=c++17 -O3 -march=native                 siec_cyfry.cpp -o siec_O3
//      g++ -std=c++17 -O3 -march=native -ffast-math     siec_cyfry.cpp -o siec_fast
//  Uruchomienie:  ./siec_O3        (opcjonalny argument: liczba powtorzen pomiaru)
// =============================================================================
#include <algorithm>
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <vector>

#include "wagi_cyfry.h"

// -----------------------------------------------------------------------------
//  Rozpoznanie jednej cyfry. x: 64 pikseli (0..1). Zwraca cyfre 0..9.
//  To jest dokladnie ten sam rachunek, ktory w cwiczeniach 0 robily petle Pythona.
// -----------------------------------------------------------------------------
static int rozpoznaj(const float* x) {
    float h[N_UKR];

    // Warstwa 1: 32 neurony, kazdy sumuje 64 iloczyny i przechodzi przez ReLU.
    for (int j = 0; j < N_UKR; ++j) {
        float s = B1[j];
        for (int i = 0; i < N_WE; ++i)
            // TODO: dodaj do s iloczyn wagi i piksela. W notatniku z cwiczen 0 ta
            // linijka brzmiala:   s += W[j][i] * x[i]
            // Tu W1 jest JEDNA tablica: waga (j, i) lezy pod indeksem j * N_WE + i.
            s += W1[j * N_WE + i] * x[i];
        h[j] = s > 0.0f ? s : 0.0f;                // ReLU
    }

    // Warstwa 2: 10 wyjsc, kazde sumuje 32 iloczyny. Wygrywa najwieksze.
    int najlepsze = 0;
    float max_z = -1e30f;
    for (int k = 0; k < N_WY; ++k) {
        float z = B2[k];
        for (int j = 0; j < N_UKR; ++j)
            z += W2[k * N_UKR + j] * h[j];
        if (z > max_z) { max_z = z; najlepsze = k; }
    }
    return najlepsze;
}

// -----------------------------------------------------------------------------
//  Wsad (batch): wiele cyfr w jednym wywolaniu. W NumPy wsad dawal ~30x.
//  Tu jest to po prostu petla po cyfrach -- czy cos sie zmieni?
// -----------------------------------------------------------------------------
static void rozpoznaj_wsad(const float* X, int n, int* wynik) {
    for (int c = 0; c < n; ++c)
        wynik[c] = rozpoznaj(X + c * N_WE);
}

// =============================================================================
//  Ponizej: test poprawnosci i infrastruktura pomiarowa -- bez zmian.
// =============================================================================
using zegar = std::chrono::steady_clock;

static double sekundy(zegar::time_point a, zegar::time_point b) {
    return std::chrono::duration<double>(b - a).count();
}

// Mediana z `powt` pomiarow funkcji f(); kazdy pomiar obejmuje `ile` rozpoznan.
// Zwraca czas JEDNEGO rozpoznania w mikrosekundach oraz (przez referencje) maksimum.
template <typename F>
static double zmierz_us(F&& f, long ile, int powt, double& max_us, long long& kontrola) {
    f();                                            // rozgrzewka (poza pomiarem)
    std::vector<double> czasy;
    for (int p = 0; p < powt; ++p) {
        auto t0 = zegar::now();
        kontrola += f();                            // wynik JEST uzywany: suma kontrolna
        auto t1 = zegar::now();
        czasy.push_back(sekundy(t0, t1) / ile * 1e6);
    }
    std::sort(czasy.begin(), czasy.end());
    max_us = czasy.back();
    return czasy[czasy.size() / 2];
}

int main(int argc, char** argv) {
    const int powt = argc > 1 ? std::atoi(argv[1]) : 7;

    std::printf("=== Lab 1A: siec od cyfr w C++ ===\n");
#if defined(__OPTIMIZE__)
    std::printf("Optymalizacja : TAK");
#elif defined(_MSC_VER)
    std::printf("Optymalizacja : MSVC nie podaje -- sprawdz flagi (/Od czy /O2)");
#else
    std::printf("Optymalizacja : NIE (-O0)");
#endif
#if defined(__FAST_MATH__)
    std::printf(", -ffast-math: TAK");
#elif defined(_M_FP_FAST)
    std::printf(", /fp:fast: TAK");
#endif
#if defined(__AVX512F__)
    std::printf(" | wektory: AVX-512\n");
#elif defined(__AVX2__)
    std::printf(" | wektory: AVX2\n");
#elif defined(__ARM_NEON)
    std::printf(" | wektory: NEON\n");
#else
    std::printf(" | wektory: tylko podstawowe (brak -march=native?)\n");
#endif

    // --- dane testowe: 200 obrazkow jako float 0..1 (tak jak w notatniku) ---
    std::vector<float> X(size_t(N_TEST) * N_WE);
    for (size_t p = 0; p < X.size(); ++p) X[p] = OBRAZKI[p] / 16.0f;
    std::vector<int> odp(N_TEST);

    // --- test poprawnosci: zgodnosc z wzorcem NumPy i trafnosc -------------------
    rozpoznaj_wsad(X.data(), N_TEST, odp.data());
    int zgodne = 0, trafne = 0;
    for (int n = 0; n < N_TEST; ++n) {
        zgodne += odp[n] == WZORZEC[n];
        trafne += odp[n] == ETYKIETY[n];
    }
    std::printf("Zgodnosc z NumPy: %d/%d %s\n", zgodne, N_TEST,
                zgodne == N_TEST ? "OK" : "<-- BLAD: twoj kod liczy co innego niz wzorzec (pomiar pominiety)");
    if (zgodne != N_TEST) return 1;
    std::printf("Trafnosc        : %d/%d (tyle samo co w NumPy -- to pomylki SIECI, nie kodu)\n",
                trafne, N_TEST);

    // --- pomiar 1: jedna cyfra naraz (opoznienie) ---------------------------------
    // Rozpoznajemy kolejno wszystkie 200 obrazkow, kazdy osobnym wywolaniem,
    // i dzielimy czas przez 200. Powtarzamy `powt` razy, bierzemy mediane.
    long long kontrola = 0;
    double max1, max_wsad;
    const double us1 = zmierz_us([&] {
        long long s = 0;
        for (int n = 0; n < N_TEST; ++n) s += rozpoznaj(&X[size_t(n) * N_WE]);
        return s;
    }, N_TEST, powt, max1, kontrola);

    // --- pomiar 2: wsad 200 cyfr w jednym wywolaniu -------------------------------
    const double us_wsad = zmierz_us([&] {
        rozpoznaj_wsad(X.data(), N_TEST, odp.data());
        long long s = 0;
        for (int n = 0; n < N_TEST; ++n) s += odp[n];
        return s;
    }, N_TEST, powt, max_wsad, kontrola);

    std::printf("\n%-28s %14s %18s %12s\n", "wariant", "na cyfre [us]", "rozpoznan / s", "max [us]");
    std::printf("%-28s %14.3f %18.0f %12.3f\n", "jedna cyfra naraz", us1, 1e6 / us1, max1);
    std::printf("%-28s %14.3f %18.0f %12.3f\n", "wsad 200 cyfr", us_wsad, 1e6 / us_wsad, max_wsad);
    std::printf("(suma kontrolna %lld -- wypisana po to, zeby kompilator nie usunal obliczen)\n", kontrola);
    std::printf("TABLICA;cpp;jedna;%.4f;%.0f\n", us1, 1e6 / us1);
    std::printf("TABLICA;cpp;wsad200;%.4f;%.0f\n", us_wsad, 1e6 / us_wsad);
    return 0;
}
