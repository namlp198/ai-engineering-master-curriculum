<!-- Tài liệu hư cấu cho lab. -->
<!-- page: 1 -->
# WB32F4 Errata

## ES-01: OVER8 của USART_CR1

Trên silicon rev A, đặt OVER8 = 1 làm sai tốc độ baud khi clock ngoại vi trên 42 MHz. Giữ OVER8 = 0.
