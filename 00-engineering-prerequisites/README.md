<!-- Sinh từ CURRICULUM.md bằng tools/build_repo.py. Sửa nội dung ở CURRICULUM.md -->

# M00 — Engineering Prerequisites

**Tuần 1–2 · Đầu vào:** Lập trình cơ bản (hoặc đã qua `M00-Prep`) · **Workbench:** `v0.0`

## Mục tiêu
Xây dựng nền tảng kỹ thuật phần mềm vững chắc (bất đồng bộ, kiểm soát kiểu dữ liệu, xử lý lỗi mạng, container, CI/CD) để phát triển và debug hệ thống AI ở cấp độ dịch vụ sản xuất, thay vì viết script rời rạc.

## Kiến thức cốt lõi

### M00.1. Python hiện đại cho AI Engineering
- `[A]` Cấu trúc dữ liệu, hàm, class, context managers (`with` / `async with`), generators (`yield` cho streaming).
- `[A]` Type hints nghiêm ngặt (`mypy` / `pyright`), `dataclasses`, `Pydantic v2` validation và settings management.
- `[A]` Lập trình bất đồng bộ `asyncio`, quản lý đồng thời (`Semaphore`, `TaskGroup`) cho tác vụ I/O-bound gọi nhiều API.
- `[A]` Phân loại ngoại lệ (exception hierarchy), chiến lược retry, timeout tách biệt (connect timeout vs read timeout).
- `[A]` Quản lý môi trường và khóa phiên bản phụ thuộc bằng `uv` (hoặc `pip` + lockfile).
- `[A]` Tổ chức package chuẩn, cấu hình đa môi trường và structured JSON logging.

### M00.2. Giao thức Web và API
- `[K]` Vòng đời HTTP/HTTPS, headers, status codes, kết nối persistent/connection pooling; DNS, TCP, TLS.
- `[A]` REST API, xử lý JSON payload lớn và streaming response (`Server-Sent Events - SSE`, chunked transfer).
- `[A]` Xác thực: API keys, Bearer tokens; `[K]` OAuth 2.0 và thực hành một luồng client credentials/auth code.
- `[A]` Rate limits (`Retry-After`, headers hạn ngạch), exponential backoff kết hợp full jitter.
- `[K]` WebSocket hai chiều, webhooks (kèm xác thực chữ ký HMAC) và quản lý phiên bản API.

### M00.3. Kỷ luật Software Engineering & AI Coding Hygiene
- `[A]` Git workflow, nhánh ngắn hạn, pull requests, tự review diff trước khi commit.
- `[A]` Kiểm thử tự động với `pytest`: unit test, fixtures, mocking HTTP (`respx` / `pytest-httpserver`), integration test.
- `[A]` Dependency injection và thiết kế adapter/interface tách biệt logic nghiệp vụ khỏi nhà cung cấp bên ngoài.
- `[A]` Quản lý secrets qua biến môi trường; quét secret tự động.
- `[A]` Đóng gói `Dockerfile` tối giản, chạy non-root user; thiết lập CI pipeline (CI Tier 1).
- `[A]` Áp dụng **Phụ lục P0 (AI Coding Hygiene)**: tắt AI khi làm mục `[I]`, kiểm chứng độc lập mọi đoạn code có AI hỗ trợ.

### M00.4. Linux và Quan sát Hệ thống
- `[A]` Quản lý tiến trình (process), tín hiệu dừng êm (`SIGTERM` vs `SIGKILL`, graceful shutdown), quyền filesystem.
- `[K]` TCP/IP, ports, sockets, kiểm tra kết nối và phân giải tên miền.
- `[A]` Đọc log hệ thống/container và theo dõi tài nguyên CPU, RAM, GPU (`nvidia-smi` / `tegrastats`), disk và network.

## Lab — Resilient API Client & Workbench v0.0
- Khởi tạo kho mã `workbench/` theo cấu trúc Mục A5: trình nạp cấu hình (`Pydantic Settings`), bộ ghi log JSON có `correlation_id`, khung thư mục đầy đủ.
- Xây dựng HTTP client bất đồng bộ gọi một dịch vụ ngoài (kèm mock server kiểm thử): hỗ trợ streaming SSE, timeout rõ ràng, retry có backoff + jitter, tôn trọng header `Retry-After`.
- Thiết lập Docker và **CI Tier 1**: chạy lint (`ruff`), type-check, `pytest` có đo coverage và quét secret (`gitleaks`).

## BREAK
- Cấu hình mock server trả ngẫu nhiên 30% lỗi hỗn hợp: `500`, `429`, treo quá read timeout, và ngắt dòng SSE giữa chừng (truncated stream).
- Gửi `SIGTERM` khi client đang xử lý dở 10 request song song — kiểm tra khả năng đóng kết nối sạch, không làm hỏng file/trạng thái.
- Cố tình commit một chuỗi giống API key thật vào nhánh thử nghiệm — pre-commit hoặc CI Tier 1 phải chặn đứng.

## Mạch E / S
- **E:** 100% test chạy tự động trong CI Tier 1 (≤ 3 phút); CI đỏ thì khóa merge.
- **S:** Không hardcode secret; tích hợp `gitleaks` quét toàn bộ lịch sử commit trong CI.

## Quality Gate
- [ ] CI Tier 1 xanh; test coverage ≥ 75% cho tầng HTTP client và config/logging.
- [ ] Trước mock server lỗi 30%, client đạt ≥ 99% tác vụ thành công sau retry hợp lệ; tuyệt đối không retry các mã `400/401/403/404/422`.
- [ ] Xử lý được dòng streaming bị cắt ngang bằng ngoại lệ tường minh, không trả dữ liệu cụt âm thầm như thành công.
- [ ] Secret scan pass trên toàn bộ lịch sử Git; có bằng chứng CI đã chặn commit chứa fake key.
- [ ] Truy vết trọn vẹn vòng đời một request qua nhiều lần retry bằng `correlation_id` trong log; chẩn đoán đúng 3 kịch bản BREAK từ log thực tế.

## Tài liệu tham khảo
- Python Documentation (`asyncio`, `logging`); Pydantic v2 Documentation.
- Brett Slatkin — *Effective Python* (3rd Edition).
- AWS Architecture Blog — *Exponential Backoff And Jitter*.
- Scott Chacon — *Pro Git*; Docker & GitHub Actions Official Docs.


## Bài học và lab trong repo

- [0.1-python-cho-ai-engineering](lessons/0.1-python-cho-ai-engineering.md)
- [0.2-giao-thuc-web-va-api](lessons/0.2-giao-thuc-web-va-api.md)
- [0.3-ky-luat-phan-mem](lessons/0.3-ky-luat-phan-mem.md)
- [0.4-linux-va-quan-sat](lessons/0.4-linux-va-quan-sat.md)
- [LAB-00-01](labs/LAB-00-01.md)
- [LAB-00-02](labs/LAB-00-02.md)
- [LAB-00-03](labs/LAB-00-03.md)
- [LAB-00-04](labs/LAB-00-04.md)
- [LAB-00-05](labs/LAB-00-05.md)
