idf_component_register(SRCS "main.c" "siec.c"
                       INCLUDE_DIRS "."
                       REQUIRES esp-nn esp_timer esp_pm esp_hw_support esp_system spi_flash
                                esp_driver_gpio esp_driver_rmt esp_driver_uart esp_driver_usb_serial_jtag vfs)
