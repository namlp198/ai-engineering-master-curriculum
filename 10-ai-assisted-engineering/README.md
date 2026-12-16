<!-- Sinh từ CURRICULUM.md bằng tools/build_repo.py. Sửa nội dung ở CURRICULUM.md -->

# M10 — AI-assisted Software & Engineering Workflow

**Tuần 23–24 · Đầu vào:** M06, M07, M08, kỷ luật Phụ lục P0 đã rèn từ M03 · **Workbench:** `v0.8`

## Mục tiêu
Nâng cấp từ việc sử dụng AI hỗ trợ cá nhân (theo Phụ lục P0) lên **tự động hóa quy trình kỹ thuật hướng đặc tả (Spec-driven Engineering Pipeline)**: biến các coding agents thành lực lượng thực thi song song trên các vùng làm việc cô lập, gắn chặt mọi dòng code thay đổi với mã yêu cầu (Requirement ID), và kiểm chứng độc lập bằng bằng chứng thực nghiệm thay vì cảm nhận chủ quan.

## Kiến thức cốt lõi

### M10.1. Kiến trúc và Cơ chế Vận hành của Coding Agents
- `[A]` Cách coding agent khám phá kho mã: lập bản đồ cấu trúc, tìm kiếm biểu tượng/tham chiếu, đọc cục bộ thay vì nạp tràn toàn bộ repo.
- `[A]` Vòng lặp `Lập kế hoạch → Sửa file → Chạy biên dịch/kiểm thử qua terminal → Đọc lỗi → Tự hiệu chỉnh`.
- `[A]` Quản lý chế độ phân quyền thực thi (permission modes) và cô lập vùng làm việc bằng **Git Worktrees** — cho phép chạy song song nhiều agent trên các nhánh tính năng hoặc chạy đồng thời một Author Agent và một Verification/Review Agent mà không giẫm đạp lên cây thư mục của nhau.

### M10.2. Kỹ thuật Thiết kế Ngữ cảnh Kho mã cho Agent (Repository Context Engineering)
- `[A]` Tối ưu hóa tệp chỉ dẫn dự án (**`AGENTS.md` / `CLAUDE.md`**): giữ dung lượng tinh gọn (ưu tiên các quy tắc bất biến, lệnh build/test/lint chính xác từng cờ, ranh giới kiến trúc giữa các module, các mẫu thiết kế bắt buộc và danh sách cấm); review tệp này khắt khe như code sản xuất.
- `[A]` Phân tách ngữ cảnh bằng **Subagents chuyên biệt** (vd. subagent chỉ đọc để khảo sát mã nguồn hoặc dò tìm nguyên nhân lỗi, trả tóm tắt gọn về cho agent chính thực thi, giữ cho cửa sổ ngữ cảnh chính không bị loãng).
- `[A]` Tự động hóa cưỡng bức bằng **Deterministic Hooks**: tự động chạy formatter/linter/type-check ngay sau sự kiện sửa file; dùng pre-tool hook chặn cứng các lệnh phá hủy (`git push --force`, `rm -rf`, sửa test có sẵn để ép test xanh khi chưa được phép).
- `[A]` Đóng gói các quy trình kỹ thuật lặp đi lặp lại thành **Skills / Reusable Playbooks**.

### M10.3. Quy trình Phát triển Hướng Đặc tả (Specification-Driven Development — SDD)
Chuỗi 10 bước khép kín có truy vết hai chiều:
1. **Problem Statement** (vấn đề cần giải quyết và tiêu chí thành công cấp hệ thống).
2. **Requirements (`REQ-xxx`)** gắn mã định danh duy nhất, phân rõ chức năng và phi chức năng.
3. **Constraints & Explicit Assumptions** (giả định nào chưa chắc chắn phải dừng lại làm rõ trước khi thiết kế).
4. **Testable Acceptance Criteria (`AC-xxx`)** ánh xạ trực tiếp tới từng `REQ-xxx`.
5. **System Design & ADR** (phân tích tác động lên các module hiện hữu, ghi lại phương án bị loại bỏ).
6. **Interface Contracts** (chốt schema, chữ ký hàm/API, kiểu dữ liệu biên trước khi viết thân hàm).
7. **Task Decomposition (`TASK-xxx`)** chia thành các đơn vị nhỏ, độc lập, review được trong ≤ 300 dòng diff (theo mẫu **Phụ lục P1**).
8. **Isolated Implementation** (coding agent thực thi từng task trong worktree riêng).
9. **Independent Automated Verification & AI/Human Review** (tiến trình độc lập chạy build/test/static analysis; phiên review hoàn toàn tách biệt với phiên viết code).
10. **Traceability & Release Packaging** (xuất ma trận truy vết `REQ ↔ TASK ↔ Files/Commits ↔ Tests ↔ Evidence`).

### M10.4. Kỹ thuật Tổ chức Kho mã Thân thiện với Kiểm chứng (Repository Engineering)
- `[A]` Ranh giới module tường minh (kiểm tra kiến trúc phụ thuộc tự động để ngăn import vòng hoặc gọi xuyên tầng trái phép).
- `[A]` Nguyên tắc **Một Nguồn Sự Thật Duy Nhất (Single Source of Truth):** không viết lặp cùng một quy tắc ở 4 file Markdown khác nhau dẫn đến lệch pha khi cập nhật; xóa ngay tài liệu/comment lỗi thời.

### M10.5. Thẩm định Mã nguồn Đa chiều (Independent AI-assisted Code Review)
- `[A]` Thiết kế Reviewer Agent chạy trên ngữ cảnh sạch (không mang theo lịch sử "biện hộ" của Author Agent): tập trung soi lỗi logic biên, điều kiện tranh chấp đồng thời (race conditions/deadlocks), rò rỉ tài nguyên, tương thích ngược API, lỗ hổng bảo mật và **hành vi gian lận kiểm thử (test gaming/weakening assertions — sửa bài test cho lỏng đi để báo xanh)**.
- `[A]` Nguyên tắc vàng: **Review bằng chứng thực thi (evidence), không review lời văn tường thuật (narrative) của agent.**

### M10.6. Ứng dụng AI ở các Công đoạn Kỹ thuật Ngoài Viết Code & Giới hạn Bất khả xâm phạm
- `[A]` Khai thác hiệu quả trong: đối chiếu chéo bảng yêu cầu với datasheet, sinh bộ khung kiểm thử biên/fuzzing, phân tích tương quan log sự cố, dựng kịch bản mô phỏng, rà soát thiết kế (design review).
- `[A]` **5 quyết định tuyệt đối không ủy quyền trọn gói cho AI:** (1) Chốt yêu cầu an toàn cuối cùng (safety requirements), (2) Phê duyệt thay đổi kiến trúc/vận hành tác động lớn, (3) Xác nhận đạt chất lượng khi chưa có phép đo thực nghiệm độc lập, (4) Ký duyệt phát hành hệ thống safety-critical, và (5) Chấp nhận rủi ro bảo mật hoặc trách nhiệm pháp lý.

## Lab — Spec-Driven Engineering Pipeline (`apps/repo_agent` — Workbench v0.8)
- Rà soát, tinh gọn và chuẩn hóa `AGENTS.md` + cấu hình deterministic hooks cho **Practice Target**.
- Nâng cấp `apps/repo_agent` lên phiên bản `v0.8` vận hành trọn vẹn luồng: `Problem Statement → Spec (REQ/AC) → Interface & Plan → Worktree Execution → Independent Verifier Runner → Independent Reviewer Agent → Traceability Matrix & Run Report (Phụ lục P3)`.
- **[Nâng cao]** **Thực hiện Thí nghiệm Đối chứng (Controlled Engineering Experiment):** chuẩn bị **≥ 5 cặp tác vụ tương đương về độ khó** trên Practice Target (hoặc thực hiện đối xứng có kiểm soát); một nhánh giao cho coding agent bằng mô tả ngắn tự do kiểu thông thường (*ad-hoc vibe prompting*), nhánh kia đi qua đầy đủ quy trình Spec-driven `v0.8`. Đo đạc khách quan: số vòng phải can thiệp sửa lại, số lỗi/lỗ hổng lọt tới bước review, số bài test bị làm yếu hoặc thiếu biên, tổng thời gian kỹ sư bỏ ra và chi phí token.

## BREAK
- Cài một thông tin lệnh chạy test đã lỗi thời vào `AGENTS.md` — kiểm tra xem pipeline có phát hiện bất thường và báo cáo thay vì giả vờ test đã qua hay không.
- Dựng kịch bản Author Agent tự sửa nhẹ một assertion trong file test cũ để ép test chuyển sang màu xanh, hoặc tuyên bố `"All tests passed"` trong văn bản tóm tắt dù thực tế một lệnh biên dịch phụ bị lỗi — bước Independent Verifier và Reviewer phải phát hiện và đánh trượt (`BLOCKED/FAILED`).
- Đưa vào bản yêu cầu có hai `REQ` mâu thuẫn ngầm về giới hạn hiệu năng/bộ nhớ — pipeline phải dừng ở pha Spec/Design để yêu cầu con người phân xử.
- Đưa một bản `git diff` có cài sẵn lỗi race condition tinh vi (hoặc quên giải phóng lock/handle trong nhánh ngoại lệ) vào cho Independent Reviewer Agent kiểm tra.

## Mạch E / S
- **E:** Mọi khẳng định của coding agent (`build thành công`, `test xanh`, `coverage tăng`, `không chạm API công khai`) đều phải được một runner tất định độc lập chạy lại ngoài phiên của agent và đính kèm log gốc làm bằng chứng.
- **S:** Coding agent bị khóa cứng trong Git worktree riêng, không có thông tin xác thực để `git push` lên nhánh bảo vệ hay gọi lệnh triển khai; deterministic hooks chặn cứng việc vô hiệu hóa linter/security tests.

## Quality Gate
- [ ] **100% thay đổi mã nguồn** trong các lần chạy thử nghiệm đều truy vết ngược được về `REQ-xxx` và `TASK-xxx`; **100% `AC-xxx`** có trạng thái rõ ràng kèm đường dẫn tới bằng chứng kiểm chứng độc lập.
- [ ] **0 trường hợp** báo cáo `DONE` khi chỉ dựa trên lời khẳng định của agent mà thiếu log thực thi từ Independent Verifier; chặn được hành vi tự ý xóa/làm yếu test hiện hữu khi chưa được phê duyệt rõ ràng.
- [ ] **[Nâng cao]** Hoàn thành báo cáo **Thí nghiệm Đối chứng trên ≥ 5 cặp task** với số liệu trung thực (kể cả nêu rõ loại task siêu nhỏ nào mà quy trình Spec đầy đủ gây tốn thời gian hơn để rút ra ngưỡng áp dụng hợp lý).
- [ ] Tệp `AGENTS.md` trên Practice Target ngắn gọn, không trùng lặp mâu thuẫn với tài liệu khác, 100% lệnh ghi bên trong chạy đúng trên CI.
- [ ] Independent Reviewer Agent phát hiện được lỗi đồng thời/quản lý tài nguyên cài sẵn trong bài BREAK (hoặc nếu bỏ sót ở loại lỗi nào thì được phân tích và ghi nhận minh bạch vào danh mục giới hạn đã biết kèm rule static analysis bổ trợ).
- [ ] Toàn bộ Gate M00–M09 vẫn đạt.

## Tài liệu tham khảo
- Tài liệu chính thức về Project Instructions, Subagents, Hooks & Worktree Workflows (Claude Code Docs, `agents.md` specification).
- Anthropic Engineering — *Claude Code: Best Practices for Agentic Coding*.
- Michael Nygard — *Documenting Architecture Decisions (ADRs)*.
- Martin Fowler & Birgitta Böckeler — Các bài phân tích kỹ thuật về *Spec-Driven Development with Coding Agents* (2025–2026).

