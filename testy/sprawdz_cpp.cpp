// Instalacja, czesc A -- test srodowiska C++.
// Kompilacja: patrz README (trzeba wlaczyc optymalizacje).
#include <chrono>
#include <cstdio>
#include <vector>

int main() {
    std::printf("=== Test srodowiska C++ ===\n");

#if defined(__clang__)
    std::printf("Kompilator   : clang++ %d.%d.%d\n", __clang_major__, __clang_minor__, __clang_patchlevel__);
#elif defined(__GNUC__)
    std::printf("Kompilator   : g++ %d.%d.%d\n", __GNUC__, __GNUC_MINOR__, __GNUC_PATCHLEVEL__);
#elif defined(_MSC_VER)
    std::printf("Kompilator   : MSVC %d\n", _MSC_VER);
#else
    std::printf("Kompilator   : nieznany\n");
#endif

#if defined(_MSVC_LANG)
    std::printf("Standard     : %ld\n", static_cast<long>(_MSVC_LANG));
#else
    std::printf("Standard     : %ld\n", static_cast<long>(__cplusplus));
#endif

#if defined(_MSC_VER) && !defined(__clang__)
    std::printf("Optymalizacja: (MSVC tego nie zglasza -- upewnij sie, ze uzyles /O2)\n");
#elif defined(__OPTIMIZE__)
    std::printf("Optymalizacja: TAK\n");
#else
    std::printf("Optymalizacja: NIE  <-- skompiluj ponownie z -O3\n");
#endif

#if defined(__AVX512F__)
    std::printf("Wektory      : AVX-512\n");
#elif defined(__AVX2__)
    std::printf("Wektory      : AVX2\n");
#elif defined(__ARM_NEON) || defined(__aarch64__)
    std::printf("Wektory      : NEON\n");
#else
    std::printf("Wektory      : tylko podstawowe  <-- brakuje -march=native albo /arch:AVX2\n");
#endif

#if defined(_OPENMP)
    std::printf("OpenMP       : tak\n");
#else
    std::printf("OpenMP       : nie (potrzebne tylko do zadania dodatkowego)\n");
#endif

    // Maly test obliczeniowy: y = y + a*x, milion elementow, 200 powtorzen.
    const int n = 1000000, powt = 200;
    std::vector<double> x(n, 1.5), y(n, 0.25);
    const auto t0 = std::chrono::steady_clock::now();
    for (int p = 0; p < powt; ++p) {
        const double a = 1.0 + p * 1e-6;
        for (int i = 0; i < n; ++i) y[i] += a * x[i];
    }
    const auto t1 = std::chrono::steady_clock::now();
    const double t = std::chrono::duration<double>(t1 - t0).count();

    double suma = 0.0;
    for (double v : y) suma += v;
    std::printf("Test         : %.3f s, %.2f GFLOPS, suma kontrolna %.1f (oczekiwana: ok. 300279850.0)\n",
                t, 2.0 * n * powt / t / 1e9, suma);
    std::printf("=== koniec ===\n");
    return 0;
}
