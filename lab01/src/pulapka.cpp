// =============================================================================
//  Lab 1 -- pulapka pomiarowa: "najszybsza petla swiata"
//
//  Skompiluj dwa razy i porownaj czasy (kazde polecenie w osobnej linii):
//      g++ -O0 pulapka.cpp -o pulapka_O0
//      g++ -O2 pulapka.cpp -o pulapka_O2
//      ./pulapka_O0
//      ./pulapka_O2
//      ./pulapka_O2 cokolwiek
//  (Windows PowerShell: .\pulapka_O2 ; wiersz polecen cmd: pulapka_O2)
//  (MSVC: cl /Od /EHsc pulapka.cpp /Fe:pulapka_O0.exe   oraz   cl /O2 /EHsc pulapka.cpp /Fe:pulapka_O2.exe)
//
//  Pytanie: czy wersja -O2 naprawde liczy miliard operacji w ulamku mikrosekundy?
// =============================================================================
#include <chrono>
#include <cstdio>
#include <cstdlib>

int main(int argc, char** argv) {
    using zegar = std::chrono::steady_clock;
    const long long N = 1000000000LL;                 // miliard iteracji
    const bool uzyj_wyniku = argc > 1;                // dowolny argument = wypisz wynik

    // --- Pomiar 1: wynik nigdzie nieuzywany ---------------------------------
    auto t0 = zegar::now();
    unsigned long long suma = 0;
    for (long long i = 0; i < N; ++i)
        suma += static_cast<unsigned long long>(i) * 3u + 1u;
    auto t1 = zegar::now();
    std::printf("Pomiar 1 (wynik nieuzywany): %.9f s\n",
                std::chrono::duration<double>(t1 - t0).count());

    // --- Pomiar 2: dane zalezne od wejscia programu, wynik wypisany ---------
    const unsigned long long ziarno = static_cast<unsigned long long>(argc);
    t0 = zegar::now();
    unsigned long long x = ziarno, suma2 = 0;
    for (long long i = 0; i < N / 10; ++i) {
        x = x * 6364136223846793005ULL + 1442695040888963407ULL;   // zalezy od poprzedniej iteracji
        suma2 += x >> 60;
    }
    t1 = zegar::now();
    std::printf("Pomiar 2 (wynik uzywany):    %.9f s   suma=%llu\n",
                std::chrono::duration<double>(t1 - t0).count(), suma2);

    if (uzyj_wyniku) std::printf("suma z pomiaru 1 = %llu\n", suma);
    return 0;
}
