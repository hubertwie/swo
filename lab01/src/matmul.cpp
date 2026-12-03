// =============================================================================
//  Sprzetowe wspomaganie obliczen AI -- Lab 1, czesc B: drabina wydajnosci
//  Mnozenie macierzy kwadratowych C = A * B, typ double, uklad wierszowy
//  (row-major): element (i, j) lezy pod indeksem i*N + j.
//
//  Uzupelnij funkcje oznaczone TODO.
//
//  Kompilacja -- patrz README. Uruchomienie:
//      ./matmul N [wariant] [T] [powtorzenia]      np.  ./matmul 1024 ikj 64 3
//  Warianty: naiwny, ikj, kafelki, omp, wszystkie
// =============================================================================
#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <vector>

using Macierz = std::vector<double>;

// -----------------------------------------------------------------------------
//  Szczebel 1: wersja naiwna, kolejnosc petli i-j-k (prosto z definicji).
// -----------------------------------------------------------------------------
bool mnoz_naiwny(const Macierz& A, const Macierz& B, Macierz& C, int N) {
    for (int i = 0; i < N; ++i)
        for (int j = 0; j < N; ++j) {
            double suma = 0.0;
            for (int k = 0; k < N; ++k)
                suma += A[i * N + k] * B[k * N + j];   // B czytane "w dol kolumny"
            C[i * N + j] = suma;
        }
    return true;
}

// -----------------------------------------------------------------------------
//  Szczebel 2: kolejnosc i-k-j. Ta sama liczba operacji, inny wzorzec dostepu:
//  wewnetrzna petla idzie po kolejnych komorkach wiersza B i wiersza C.
// -----------------------------------------------------------------------------
bool mnoz_ikj(const Macierz& A, const Macierz& B, Macierz& C, int N) {
    // TODO (szczebel 2):
    //  1. Wyzeruj C (w tej wersji wynik jest akumulowany bezposrednio w C).
    //  2. Zamien kolejnosc petli na i-k-j: dla ustalonych i, k wartosc A[i][k]
    //     jest stala, a wewnetrzna petla po j dodaje A[i][k] * B[k][j] do C[i][j].
    //  3. Zanim uruchomisz: po jakich adresach w pamieci chodzi teraz wewnetrzna
    //     petla i czym rozni sie to od wersji naiwnej? (narysuj na kartce)
    //  Po zaimplementowaniu zmien 'return false' na 'return true'.
    // Ponizsza linijka tylko wycisza ostrzezenie "unused parameter" w pustym szablonie.
    // Nic nie robi w czasie dzialania. Po uzupelnieniu funkcji USUN ja.
    for (int i = 0; i < N * N; ++i) {
        C[i] = 0.0;
    }

    for (int i = 0; i < N; ++i)
        for (int k = 0; k < N; ++k) {
            double A_i_k = A[i * N + k];
            for (int j = 0; j < N; ++j)
                C[i * N + j] += A_i_k * B[k * N + j];   // B czytane "w dol kolumny"
        }
    return true;
}

// -----------------------------------------------------------------------------
//  Szczebel 3: kafelkowanie (blocking / tiling). Liczymy blokami T x T tak,
//  zeby trzy aktywne kafelki miescily sie w pamieci podrecznej.
// -----------------------------------------------------------------------------
bool mnoz_kafelki(const Macierz& A, const Macierz& B, Macierz& C, int N, int T) {
    // TODO (szczebel 3, zadanie dodatkowe):
    //  Podziel obliczenia na kafelki T x T: trzy zewnetrzne petle (ii, kk, jj)
    //  ida co T, trzy wewnetrzne (i, k, j) -- w obrebie kafelka, w kolejnosci
    //  i-k-j z poprzedniego szczebla.
    //  Uwaga na brzeg: N nie musi byc wielokrotnoscia T (std::min).
    //  Sprawdz kilka wartosci T (np. 16, 32, 64, 128, 256) -- trzeci argument programu.
    // Ponizsza linijka tylko wycisza ostrzezenie "unused parameter" w pustym szablonie.
    // Nic nie robi w czasie dzialania. Po uzupelnieniu funkcji USUN ja.
    (void)A; (void)B; (void)C; (void)N; (void)T;
    return false;
}

// -----------------------------------------------------------------------------
//  Szczebel 4 (zadanie dodatkowe): kafelki + wiele watkow (OpenMP).
//  Rownoleglimy petle po kafelkach wierszy: kazdy watek pisze do innych
//  wierszy C, wiec watki sobie nie przeszkadzaja.
// -----------------------------------------------------------------------------
bool mnoz_omp(const Macierz& A, const Macierz& B, Macierz& C, int N, int T) {
    // TODO (szczebel 4, zadanie dodatkowe):
    //  Wersja z kafelkami + '#pragma omp parallel for' na petli po ii.
    //  Dlaczego akurat na tej petli? Co by sie stalo przy petli po kk?
    //  Kompilacja wymaga flagi OpenMP (patrz README).
    // Ponizsza linijka tylko wycisza ostrzezenie "unused parameter" w pustym szablonie.
    // Nic nie robi w czasie dzialania. Po uzupelnieniu funkcji USUN ja.
    (void)A; (void)B; (void)C; (void)N; (void)T;
    return false;
}

// =============================================================================
//  Ponizej infrastruktura pomiarowa -- nie wymaga zmian.
// =============================================================================

static void wypelnij(Macierz& M, unsigned ziarno) {
    // Prosty generator LCG: te same dane na kazdej maszynie, niezalezne od kompilatora.
    // Dane powstaja W CZASIE DZIALANIA programu (zabezpieczenie nr 1 przed "pulapka").
    unsigned long long s = ziarno;
    for (auto& x : M) {
        s = s * 6364136223846793005ULL + 1442695040888963407ULL;
        x = static_cast<double>((s >> 33) % 2000) / 1000.0 - 1.0;   // [-1, 1)
    }
}

static double suma_kontrolna(const Macierz& M) {
    double s = 0.0;
    for (double x : M) s += x;
    return s;
}

static double max_roznica(const Macierz& X, const Macierz& Y) {
    double m = 0.0;
    for (size_t i = 0; i < X.size(); ++i) m = std::max(m, std::fabs(X[i] - Y[i]));
    return m;
}

template <typename F>
static void zmierz(const char* nazwa, int N, int powtorzenia, Macierz& C,
                   const Macierz* wzorzec, F&& f) {
    using zegar = std::chrono::steady_clock;
    std::vector<double> czasy;
    for (int p = 0; p < powtorzenia + 1; ++p) {          // +1: przebieg rozgrzewkowy
        auto t0 = zegar::now();
        bool ok = f();
        auto t1 = zegar::now();
        if (!ok) { std::printf("%-10s  -- nie zaimplementowano / niedostepne --\n", nazwa); return; }
        if (p > 0) czasy.push_back(std::chrono::duration<double>(t1 - t0).count());
    }
    std::sort(czasy.begin(), czasy.end());
    const double mediana = czasy[czasy.size() / 2];
    const double gflops = 2.0 * N * N * double(N) / mediana / 1e9;
    // Wynik JEST uzywany (suma kontrolna na ekran): zabezpieczenie nr 2 przed "pulapka".
    std::printf("%-10s  N=%5d  mediana=%9.4f s  min=%9.4f s  %8.3f GFLOPS  suma=%.6f",
                nazwa, N, mediana, czasy.front(), gflops, suma_kontrolna(C));
    if (wzorzec) {
        const double r = max_roznica(C, *wzorzec);
        std::printf("  max|roznica|=%.2e %s", r, r < 1e-6 ? "OK" : "BLAD!");
    }
    std::printf("\n");
    std::printf("CSV;cpp;%s;%d;%.6f;%.4f\n", nazwa, N, mediana, gflops);
}

int main(int argc, char** argv) {
    if (argc < 2) {
        std::printf("Uzycie: %s N [naiwny|ikj|kafelki|omp|wszystkie] [T=64] [powtorzenia=3]\n", argv[0]);
        return 1;
    }
    const int N = std::atoi(argv[1]);
    const std::string wariant = argc > 2 ? argv[2] : "wszystkie";
    const int T = argc > 3 ? std::atoi(argv[3]) : 64;
    const int powt = argc > 4 ? std::atoi(argv[4]) : 3;
    const bool wsz = wariant == "wszystkie";

#if defined(__OPTIMIZE__)
    std::printf("[info] kompilacja Z optymalizacja\n");
#elif defined(_MSC_VER)
    std::printf("[info] MSVC -- sprawdz sam(a), czy uzyto /O2 (a nie /Od lub trybu Debug)\n");
#else
    std::printf("[UWAGA] kompilacja BEZ optymalizacji (-O0)\n");
#endif
#if defined(__AVX512F__)
    std::printf("[info] instrukcje wektorowe: AVX-512\n");
#elif defined(__AVX2__)
    std::printf("[info] instrukcje wektorowe: AVX2\n");
#elif defined(__ARM_NEON)
    std::printf("[info] instrukcje wektorowe: NEON\n");
#else
    std::printf("[info] instrukcje wektorowe: tylko podstawowe (brak -march=native / /arch:AVX2?)\n");
#endif
#ifdef _OPENMP
    std::printf("[info] OpenMP: TAK\n");
#endif

    Macierz A(size_t(N) * N), B(size_t(N) * N), C(size_t(N) * N), W;
    wypelnij(A, 1);
    wypelnij(B, 2);

    // Wzorzec poprawnosci: wersja naiwna (liczona raz, poza pomiarem), tylko dla N <= 1024.
    const Macierz* wz = nullptr;
    if (N <= 1024 && wariant != "naiwny") {
        W.resize(size_t(N) * N);
        mnoz_naiwny(A, B, W, N);
        wz = &W;
    }

    if (wsz || wariant == "naiwny")  zmierz("naiwny",  N, powt, C, nullptr, [&] { return mnoz_naiwny(A, B, C, N); });
    if (wsz || wariant == "ikj")     zmierz("ikj",     N, powt, C, wz,      [&] { return mnoz_ikj(A, B, C, N); });
    if (wsz || wariant == "kafelki") zmierz("kafelki", N, powt, C, wz,      [&] { return mnoz_kafelki(A, B, C, N, T); });
    if (wsz || wariant == "omp")     zmierz("omp",     N, powt, C, wz,      [&] { return mnoz_omp(A, B, C, N, T); });
    return 0;
}
