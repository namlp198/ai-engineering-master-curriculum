# Data Classification cho LLM — <dự án>

**Người duyệt:** <tên> · **Ngày:** <yyyy-mm-dd> · **Xem lại:** <yyyy-mm-dd>

| Mức | Ví dụ trong dự án | API công cộng | Điều kiện | Model self-hosted/local |
|---|---|---|---|---|
| Công khai | datasheet công bố, mã nguồn mở | Được | — | Được |
| Nội bộ | tài liệu thiết kế, log test | <có/không> | ẩn danh hóa; hợp đồng về lưu giữ dữ liệu | Được |
| Mật | firmware, sơ đồ mạch, dữ liệu khách hàng | Không | — | Được |
| Cấm | khóa, mật khẩu, token, dữ liệu cá nhân không có cơ sở xử lý | Không | — | Không đưa vào prompt |

## Quy tắc ẩn danh hóa

| Trường | Cách thay thế | Kiểm tra tự động |
|---|---|---|
| <serial thiết bị> | <mã giả ổn định> | <regex/test> |

## Nhà cung cấp đang dùng

| Nhà cung cấp | Thời gian lưu dữ liệu | Có dùng để huấn luyện? | Vùng xử lý | Nguồn (link điều khoản, ngày đọc) |
|---|---|---|---|---|
| | | | | |

Chưa đọc được điều khoản thì ghi "chưa xác minh" và xếp dữ liệu vào mức không được gửi.
