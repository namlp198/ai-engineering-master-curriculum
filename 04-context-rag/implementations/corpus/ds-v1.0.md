<!-- Tài liệu hư cấu cho lab; WB32F4 không phải linh kiện thật. -->
<!-- page: 1 -->
# WB32F4 Datasheet

## Điện áp và dòng

| Tham số | Min | Max | Đơn vị |
|---|---|---|---|
| VDD | 1.8 | 3.6 | V |
| Dòng ra mỗi chân I/O | - | 20 | mA |

Ghi chú (1): đo ở 25 °C.

<!-- page: 2 -->
## Thanh ghi

### USART_CR1

Địa chỉ 0x40011000. Bit OVER8 chọn oversampling 8 lần.

| Bit | Tên | Mô tả |
|---|---|---|
| 15 | OVER8 | 0: oversampling 16; 1: oversampling 8 |
| 13 | UE | bật USART |
