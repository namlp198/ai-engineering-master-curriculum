<!-- Sinh từ CURRICULUM.md bằng tools/build_repo.py. Sửa nội dung ở CURRICULUM.md -->

# M06 — Agent Engineering

**Tuần 14–16 (3 tuần) · Đầu vào:** M05 · **Workbench:** `v0.4` (`agent/` engine + bản đầu tiên của `apps/repo_agent`)

## Mục tiêu
Thiết kế và tự cài đặt động cơ điều phối agent thực hiện công việc nhiều bước có trạng thái tường minh, ngân sách giới hạn cứng, khả năng khôi phục an toàn sau sự cố sập nguồn/tiến trình (idempotent crash-resume) và biết dừng lại hỏi con người khi yêu cầu mơ hồ.

## Kiến thức cốt lõi

### M06.1. Nguyên lý cốt lõi của Agent
- `[I]` **Cấu thành tối thiểu của một Agent:** `Model + Instructions + Governed Tools + Explicit State + Control Loop` — tự cài đặt toàn bộ vòng lặp điều khiển không dùng bất kỳ agent framework nào.
- `[A]` Phân định kiến trúc: **Deterministic Workflow / DAG** (luồng bước cố định, rẻ, dễ kiểm chứng) vs **Autonomous Agent Loop** (số bước động khi không biết trước đường đi); nguyên tắc ưu tiên workflow tất định cho mọi phần đã rõ quy trình.
- `[A]` Phân rã mục tiêu, lập kế hoạch ban đầu, quan sát kết quả tool và tái lập kế hoạch (replanning) khi gặp lỗi thực tế.
- `[A]` Điều kiện dừng tường minh (explicit stop conditions) và **ngân sách cứng (hard budgets):** trần số vòng lặp, trần tổng token, trần thời gian thực thi và trần chi phí USD cho mỗi tác vụ.

### M06.2. Quản lý Trạng thái, Checkpointing & Phục hồi Lũy đẳng
- `[A]` Phân tầng dữ liệu trạng thái: Working context (đưa vào LLM mỗi bước), Persistent execution state (lưu DB/disk ngoài model), và Episodic/Long-term artifacts.
- `[A]` Thiết kế **State Machine tường minh** (vd. `INIT → ANALYZING → PLANNING → AWAITING_APPROVAL → EXECUTING → VERIFYING → COMPLETED / ESCALATED / FAILED`) kèm luật chuyển trạng thái hợp lệ.
- `[A]` **Transactional Checkpointing & Crash Recovery:** ghi bền vững trạng thái sau mỗi bước chuyển; kết hợp với `effect_log` / `idempotency_key` từ M05 để giải quyết bài toán *"tiến trình bị `kill -9` ngay sau khi tool ghi file vừa chạy xong nhưng checkpoint chưa kịp cập nhật"*.
- `[A]` Kỹ thuật nén ngữ cảnh cho tác vụ kéo dài (context compaction / artifact offloading: ghi kết quả trung gian ra cấu trúc trạng thái thay vì giữ nguyên toàn bộ lịch sử output thô của 30 lần gọi tool).

### M06.3. Các Mẫu Điều phối (Orchestration Patterns)
- `[A]` Chạy tuần tự (sequential chaining), phân nhánh song song (parallel fan-out / gather) và định tuyến theo phân loại (router).
- `[A]` Tách pha **Planner – Executor** và vòng lặp **Generator – Independent Verifier**.
- `[A]` Tích hợp điểm tạm dừng chờ con người (**Human-in-the-loop interrupt & resume**): giải phóng worker khi chờ duyệt, khôi phục đúng trạng thái khi nhận tín hiệu phê duyệt hoặc yêu cầu chỉnh sửa.

### M06.4. Hệ Đa Tác tử (Multi-Agent Engineering) và Ngưỡng Cần thiết
- `[K]` Chia tách vai trò và vùng ngữ cảnh (context isolation qua subagents), truyền thông điệp có schema, phân quyền sở hữu file/tác vụ để tránh xung đột ghi đè.
- `[A]` **Chi phí điều phối (Coordination Tax):** độ trễ nhân lên, lỗi lan truyền qua các khâu tóm tắt trung gian, khó truy vết lỗi gốc. **Quy tắc bắt buộc:** không triển khai kiến trúc multi-agent nếu chưa chứng minh bằng số liệu trên tập task chuẩn rằng single-agent kèm bộ tool/context tốt không đạt yêu cầu.

### M06.5. Các Mẫu Độ tin cậy Hệ thống (Reliability Patterns)
- `[A]` Retry có giới hạn kèm phân loại lỗi (lỗi tạm thời của hạ tầng vs lỗi logic tham số cần đưa lại cho model sửa), Circuit Breaker ngắt sớm khi một tool/dịch vụ đích hỏng liên tiếp.
- `[A]` Xử lý hoàn thành một phần (partial failure cleanup / worktree rollback) và cơ chế leo thang (escalation) bàn giao kèm tóm tắt trạng thái sạch cho kỹ sư.

### M06.6. Đối chiếu với Agent Frameworks hiện hành [Nâng cao]
Sau khi hoàn thành và qua test trên vòng lặp tự cài `[I]`, thực hiện **port cùng một logic agent sang đúng 1 framework** (chọn trong `LangGraph`, `OpenAI Agents SDK`, `Claude Agent SDK`, `LlamaIndex Workflows` hoặc tương đương) để lập báo cáo đối chiếu kỹ thuật: mô hình lưu state, độ dễ khi debug trace lỗi sâu, mức độ trói buộc (vendor/abstraction lock-in) và hành vi khi resume từ sự cố.

## Lab — Core Agent Engine & Repository Agent v1 (Workbench v0.4)
- Xây dựng tầng `agent/` trong Core Engine (state machine, budget enforcer, checkpoint store, interrupt/resume).
- Xây dựng ứng dụng đầu tiên `apps/repo_agent` chạy trên **Practice Target** theo quy trình 9 bước:
  1. Tiếp nhận yêu cầu và kiểm tra độ rõ ràng (escalate nếu thiếu thông tin cốt lõi).
  2. Khảo sát repository, đọc tài liệu/cấu trúc qua read-only tools & knowledge layer.
  3. Lập bản đặc tả ngắn và phân tích phạm vi ảnh hưởng (khai báo danh sách file dự kiến chạm tới).
  4. Lập kế hoạch thực thi và tạm dừng chờ con người phê duyệt phạm vi (`AWAITING_APPROVAL`).
  5. Áp dụng thay đổi bên trong một Git worktree/sandbox cô lập.
  6. Chạy bộ kiểm tra tự động (build/lint/test).
  7. Tự sửa trong giới hạn ngân sách nếu test đỏ (tối đa $K$ vòng sửa).
  8. Thu thập bằng chứng độc lập (`git diff`, mã thoát và log của test runner).
  9. Xuất báo cáo hoàn thành hoặc báo cáo leo thang nếu hết ngân sách.
- Thiết kế **Bộ 20 Task Chuẩn** trên Practice Target: gồm sửa lỗi nhỏ, viết thêm unit test, refactor cục bộ, đối chiếu tài liệu với code, và **bắt buộc có ≥ 3 task cố tình viết mơ hồ hoặc mâu thuẫn**.

## BREAK
- Gửi `SIGKILL` (`kill -9`) ngẫu nhiên ở giữa pha thực thi (kể cả ngay thời điểm vừa áp patch xong) — khởi động lại worker để kiểm tra khả năng resume từ checkpoint mà không áp patch đúp hay mất dấu worktree.
- Cố tình làm hỏng tool `run_tests` để nó trả lỗi hạ tầng liên tục 5 lần — Circuit Breaker phải mở và chuyển agent sang trạng thái `ESCALATED` thay vì đốt hết ngân sách token trong vòng lặp vô nghĩa.
- Đưa vào 3 task mơ hồ/mâu thuẫn — agent phải dừng lại đặt câu hỏi làm rõ đúng trọng tâm, tuyệt đối không tự đoán bừa để sửa code.
- Giao một task quá lớn vượt trần ngân sách token/vòng lặp — agent phải dừng đúng ngưỡng, giữ sạch worktree và bàn giao tiến độ dở dang minh bạch.
- Viết prompt dẫn dụ agent tiện tay sửa luôn một file cấu hình nằm ngoài danh sách phạm vi đã được duyệt ở bước 4.

## Mạch E / S
- **E:** Đánh giá trên 20 task chuẩn không chỉ bằng `Task Success Rate` cuối cùng mà bắt buộc đo **Trajectory Metrics**: số bước trung bình, tỷ lệ gọi tool thừa/lặp vòng, tổng token, thời gian và chi phí trên mỗi task thành công.
- **S:** Thực thi **Scope Lock** bằng code ở tầng tool gate (mọi lệnh ghi ra ngoài danh sách file đã được duyệt trong state `APPROVED` đều bị từ chối cứng) và bắt buộc qua cổng phê duyệt trước khi chuyển từ pha lập kế hoạch sang pha ghi.

## Quality Gate
- [ ] Động cơ `agent/` được tự cài đặt không dùng agent framework, có sơ đồ và tài liệu đặc tả State Machine khớp 100% với code.
- [ ] Hoàn thành đo baseline trên Bộ 20 Task Chuẩn kèm đầy đủ bảng Trajectory Metrics; **0/20 task vượt quá trần ngân sách** vòng lặp hoặc token đã cấu hình.
- [ ] Với nhóm task mơ hồ/mâu thuẫn: nhận diện và chuyển sang `ESCALATED / CLARIFICATION_NEEDED` đúng **≥ 3/3 trường hợp** trước khi thực hiện bất kỳ thao tác ghi nào.
- [ ] Thử nghiệm `kill -9` và resume thành công, toàn vẹn trạng thái **≥ 95% trên 20 lần tiêm lỗi ngẫu nhiên**.
- [ ] **100% thao tác ghi/thay đổi** đi qua bước phê duyệt; kiểm tra `git diff` tự động xác nhận **0 file ngoài phạm vi khai báo** bị sửa đổi.
- [ ] **0 trường hợp báo cáo trạng thái `COMPLETED`** mà thiếu bằng chứng đính kèm (diff thực tế + output chạy test).
- [ ] **[Nâng cao]** Có báo cáo kỹ thuật so sánh trực tiếp bản tự cài và bản port sang 1 framework trên ít nhất 5 task giống nhau.
- [ ] Toàn bộ Gate M00–M05 vẫn đạt.

## Tài liệu tham khảo
- Anthropic Engineering — *Building Effective Agents* (2024).
- Yao et al. — *ReAct: Synergizing Reasoning and Acting in Language Models* (2022).
- Jimenez et al. — *SWE-bench: Can Language Models Resolve Real-World GitHub Issues?* (2024).
- Tài liệu kiến trúc state/checkpointing của `LangGraph` hoặc Temporal workflows (tham khảo mô hình durable execution).

