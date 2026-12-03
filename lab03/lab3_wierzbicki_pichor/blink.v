// blink.v: pierwszy układ. Licznik zliczający takty zegara 12 MHz; dioda pokazuje jeden z jego bitów.
//
// BITY = 24: licznik przepełnia się co 2^24 taktów = 1,4 s, więc najstarszy bit zmienia stan co 0,7 s.
// Przycisk uBUTTON (BTN_N, aktywny stanem niskim, czyli 0 = wciśnięty) wybiera bit o 3 pozycje młodszy:
// dioda miga 8 razy szybciej. Diody na płytce są aktywne stanem niskim (0 = świeci).
//
// Nie ma tu pętli ani "programu": `licznik <= licznik + 1` wykonuje się przy KAŻDYM zboczu zegara,
// zawsze, równolegle z resztą układu.

module blink #(parameter BITY = 24) (
    input  wire CLK,       // 12 MHz z płytki
    input  wire BTN_N,     // przycisk, 0 = wciśnięty
    output wire LEDG_N,    // zielona dioda, 0 = świeci
    output wire LEDR_N     // czerwona dioda: miga 2x szybciej niż zielona (bez przycisku)
);
    reg [BITY-1:0] licznik = 0;

    // A1. Uzupełnij: (1) blok always, który przy każdym zboczu zegara zwiększa licznik o 1;
    //     (2) wire `bit_led`: gdy BTN_N == 1 (puszczony) najstarszy bit licznika, gdy 0 bit o 3 młodszy.
    //     Pamiętaj: w always @(posedge CLK) przypisania są przez `<=`; wybór z warunkiem to `? :`.
    always @(posedge CLK) begin
        licznik <= licznik + 1;
    end
    // tu blok always

    wire bit_led = (BTN_N == 1) ? licznik[BITY-1] : licznik[BITY-4];   // tu wybór bitu

    assign LEDG_N = ~bit_led;             // 0 = świeci, więc negujemy
    assign LEDR_N = ~licznik[BITY-2];
endmodule
