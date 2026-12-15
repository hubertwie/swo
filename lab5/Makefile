# Test siec.c na komputerze (Linux/macOS, gcc): porównanie 200 cyfr z wzorcem NumPy.
# Wymaga katalogu firmware/components/esp-nn (jest w paczce).
NN = firmware/components/esp-nn
host: test_host.c firmware/main/siec.c firmware/main/wagi.h
	gcc -O2 -DHOST -I firmware/main -I $(NN)/include -I $(NN)/src/common -o test_host test_host.c firmware/main/siec.c $(NN)/src/fully_connected/esp_nn_fully_connected_ansi.c
	./test_host dane/wzorzec_lab5.txt
wagi:
	python3 gen_wagi.py
