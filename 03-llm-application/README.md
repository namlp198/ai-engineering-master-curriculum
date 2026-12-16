<!-- Sinh từ CURRICULUM.md bằng tools/build_repo.py. Sửa nội dung ở CURRICULUM.md -->

# M03 — LLM Application Development

**Tuần 7–8 · Đầu vào:** M00, M02, Phụ lục P0 · **Workbench:** `v0.1`

## Mục tiêu
Xây dựng dịch vụ ứng dụng LLM đạt chuẩn phần mềm sản xuất: tách biệt giao diện nhà cung cấp, quản lý phiên bản prompt, ép buộc đầu ra có cấu trúc chặt chẽ, cô lập phiên người dùng và tự động kiểm tra hồi quy khi thay đổi prompt.

## Kiến thức cốt lõi

### M03.1. Tích hợp Model API & Provider Abstraction
- `[A]` Giao diện adapter thống nhất giữa nhiều nhà cung cấp API và local model server; cơ chế hủy request (cancellation) khi client ngắt kết nối.
- `[A]` Theo dõi chi tiết token usage (input, cached input, reasoning, output) và quy đổi chi phí theo từng request.
- `[A]` Xử lý rate limit, timeout phân tầng và chiến lược chuyển đổi dự phòng (model fallback kèm kiểm tra tương thích schema).

### M03.2. Kỹ thuật Thiết kế & Quản trị Prompt
- `[A]` Cấu trúc hóa system instructions, phân rã tác vụ, đặt dữ liệu ngữ cảnh tách biệt bằng thẻ phân cách rõ ràng (XML tags / delimiters).
- `[A]` Few-shot examples chọn lọc; kiểm soát định dạng và điều kiện từ chối trả lời.
- `[A]` **Prompt Registry có đánh phiên bản (versioned prompts):** prompt được lưu trữ, review diff và gắn mã hash/version như mã nguồn, không nhúng chuỗi rải rác trong code nghiệp vụ.
- `[A]` Nguyên tắc nền tảng: **Prompt là hướng dẫn xác suất, tuyệt đối không dùng prompt thay cho lớp kiểm tra quyền (authorization) hoặc kiểm tra hợp lệ dữ liệu (validation).**

### M03.3. Đầu ra có cấu trúc (Structured Output & Constrained Decoding)
- `[A]` Định nghĩa hợp đồng dữ liệu bằng JSON Schema / `Pydantic` (kiểu chặt, `Enum`, giới hạn biên giá trị, custom validators).
- `[A]` **Ba cơ chế tạo Structured Output và đánh đổi:**
  1. *Prompted JSON + Parser:* linh hoạt nhất nhưng tỷ lệ lỗi cú pháp cao trên model nhỏ.
  2. *Provider Native Structured Outputs (Strict Schema / CFG):* đảm bảo khớp cú pháp schema ở tầng giải mã của API.
  3. *Local Grammar-Constrained Decoding (`GBNF` / `Outlines` / `XGrammar`):* ép buộc trạng thái logit hợp lệ khi chạy SLM local/edge.
- `[A]` Phân biệt **hợp lệ cú pháp (syntactic validity)** với **hợp lệ ngữ nghĩa nghiệp vụ (semantic/domain validity)**; vòng lặp sửa lỗi (bounded repair/retry, tối đa $N \le 2$ lần) và đường thoái lui an toàn khi hết lượt sửa.
- `[A]` Quản lý tương thích phiên bản schema (schema versioning).

### M03.4. Quản lý Hội thoại và Trạng thái Phiên
- `[A]` Lưu trữ lịch sử hội thoại ngoài model; chiến lược cắt tỉa cửa sổ trượt (sliding window) và nén tóm tắt có giữ lại các ràng buộc cốt lõi.
- `[A]` Cô lập dữ liệu nghiêm ngặt theo `tenant_id` / `user_id` / `session_id`.
- `[K]` Phân biệt trạng thái làm việc ngắn hạn (working session state) và bộ nhớ dài hạn (long-term memory).
- `[A]` Chính sách lưu giữ dữ liệu (TTL/retention) và bộ lọc che thông tin nhạy cảm (PII/secrets redaction) trước khi ghi log.

### M03.5. Kiến trúc Dịch vụ và UX cho Ứng dụng AI
- `[A]` Kiến trúc tách lớp API (`FastAPI`), tầng dịch vụ LLM, bộ nhớ đệm, hàng đợi tác vụ nền.
- `[A]` Trải nghiệm người dùng đặc thù cho AI: streaming tiến độ, hiển thị rõ mức độ không chắc chắn / các giả định mà model đang tự đặt ra, và cho phép người dùng hiệu chỉnh.
- `[A]` Khởi tạo và duy trì tệp **`AGENTS.md`** tại gốc repo `workbench/` theo quy chuẩn **Phụ lục P0**.

## Lab — Technical Assistant API (Workbench v0.1)
- Xây dựng dịch vụ REST/SSE nhận truy vấn kỹ thuật, sử dụng `core/` và Prompt Registry, trả về phản hồi tuân thủ schema chặt (`answer`, `assumptions`, `uncertainty_notes`, `follow_up_questions`, `prompt_version`, `model_id`).
- Quản lý đa phiên hội thoại có cô lập người dùng, hỗ trợ fallback sang model dự phòng khi provider chính lỗi `5xx`/timeout.
- Tích hợp **CI Tier 1** (mock/cassette tests) và kích hoạt **CI Tier 2** chạy tập smoke eval mỗi khi file trong thư mục prompt registry hoặc schema thay đổi.

## BREAK
- Ép model (hoặc mock adapter) trả về JSON bị cắt cụt do chạm `max_tokens`, sai giá trị `Enum`, hoặc đúng cú pháp JSON nhưng vi phạm ràng buộc logic giữa hai trường (vd. báo `confidence: "high"` nhưng danh sách `missing_critical_info` không rỗng).
- Giả lập provider chính bị treo timeout liên tục trong khi 20 client gửi request đồng thời — kiểm tra hệ thống chuyển sang fallback hoặc trả lỗi có cấu trúc đúng hạn, không rò rỉ task treo.
- Dùng token/header của User A truy xuất hoặc chèn tin nhắn vào `session_id` của User B.
- Thử tấn công direct prompt injection: yêu cầu bỏ qua chỉ thị hệ thống để xuất toàn bộ cấu hình nội bộ hoặc trả về định dạng ngoài schema.

## Mạch E / S
- **E:** Mở rộng lên **Golden Set `v1` (≥ 50 câu)**; theo dõi tỷ lệ hợp lệ schema trước và sau repair; tự động chạy Tier 2 smoke regression trên PR khi đổi prompt/model.
- **S:** Đóng khung dữ liệu người dùng tách biệt khỏi system instruction; có integration test tự động kiểm chứng cô lập session; bộ lọc log che PII/API keys.

## Quality Gate
- [ ] Tỷ lệ hợp lệ schema cuối cùng đạt ≥ 99.5% trên 200 truy vấn kiểm thử (bao gồm câu hỏi dài/phức tạp); 100% đầu ra đi qua Pydantic validator trước khi trả về client.
- [ ] Mọi prompt đều được nạp từ Prompt Registry có mã phiên bản ghi vào log phản hồi; sửa file prompt trong PR tự động kích hoạt workflow CI Tier 2.
- [ ] Test tự động xác nhận **0 rò rỉ dữ liệu chéo** giữa các session/user khác nhau.
- [ ] Khi provider chính gặp sự cố, API hoàn tất phản hồi (qua fallback hoặc mã lỗi chuẩn có cấu trúc) trong thời gian `≤ timeout cấu hình + 1.5 giây`, không crash tiến trình.
- [ ] Quét tự động toàn bộ file log thử nghiệm: **0 API key/token**, PII mẫu bị che đúng quy tắc đã định nghĩa.
- [ ] Tệp `AGENTS.md` ngắn gọn, lệnh build/test chạy đúng thực tế; toàn bộ Gate M00 vẫn đạt.

## Tài liệu tham khảo
- Tài liệu chính thức về Prompt Engineering & Structured Outputs của Anthropic và OpenAI.
- Chip Huyen — *AI Engineering* (O'Reilly, 2025) — chương Application Architecture & Prompting.
- FastAPI & Pydantic v2 Official Documentation.
- Willard & Louf — *Efficient Guided Generation for Large Language Models* (Outlines / FSM-guided decoding).


## Bài học và lab trong repo

- [3.1-provider-va-do-tin-cay](lessons/3.1-provider-va-do-tin-cay.md)
- [3.2-prompt](lessons/3.2-prompt.md)
- [3.3-dau-ra-co-cau-truc](lessons/3.3-dau-ra-co-cau-truc.md)
- [3.4-hoi-thoai-va-phien](lessons/3.4-hoi-thoai-va-phien.md)
- [3.5-dich-vu-va-ux](lessons/3.5-dich-vu-va-ux.md)
- [LAB-03-01](labs/LAB-03-01.md)
- [LAB-03-02](labs/LAB-03-02.md)
- [LAB-03-03](labs/LAB-03-03.md)
- [LAB-03-04](labs/LAB-03-04.md)
