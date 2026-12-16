<!-- Sinh từ CURRICULUM.md bằng tools/build_repo.py. Sửa nội dung ở CURRICULUM.md -->

# M07 — Evaluation, Testing & Reliability Engineering

**Tuần 17–18 · Đầu vào:** M04, M06 · **Workbench:** `v0.5`

## Mục tiêu
Hợp nhất mọi phép đo rời rạc từ M02–M06 thành một **Hạ tầng Đánh giá Phân tầng (3-Tier Evaluation Harness)** có độ tin cậy thống kê, bộ chấm tự động được hiệu chuẩn khách quan chống thiên lệch, và tích hợp trực tiếp vào CI/CD để chặn hồi quy với chi phí kiểm soát được.

## Kiến thức cốt lõi

### M07.1. Nền tảng Thiết kế Đánh giá và Thống kê Thực nghiệm
- `[A]` Phân tầng tập dữ liệu: **Dev/Tuning Set** (dùng để phân tích lỗi và sửa prompt), **Regression Golden Set** (chạy tự động trong CI), và **Strict Held-out Set** (đóng băng, cách ly quyền xem để kiểm tra overfitting/contamination trước mỗi bản phát hành lớn).
- `[A]` Thiết kế hướng dẫn chấm (annotation rubric) nhị phân hoặc thang hẹp rõ tiêu chí nhằm giảm độ lệch cảm tính giữa người chấm.
- `[A]` Định lượng độ bất định: ước lượng **khoảng tin cậy 95% (Bootstrap 95% Confidence Interval)** và kiểm định ý nghĩa thống kê khi so sánh phiên bản `A` với `B`, tránh kết luận nhầm từ nhiễu ngẫu nhiên trên tập mẫu nhỏ.

### M07.2. LLM-as-a-Judge và Quy trình Hiệu chuẩn Khử Thiên lệch
- `[A]` Thiết kế Judge chấm tách biệt từng tiêu chí cụ thể (atomic criteria, chấm nhị phân `PASS/FAIL` hoặc thang 3 mức có dẫn chứng), tuyệt đối không chấm điểm "chất lượng chung chung 1–10".
- `[A]` Nhận diện và triệt tiêu các thiên lệch điển hình của LLM Judge: **Position bias** (ưu tiên câu trả lời đứng trước/sau khi so cặp — xử lý bằng đảo vị trí chấm 2 chiều), **Verbosity/Length bias** (ưu tiên câu dài văn hoa dù sai chi tiết kỹ thuật), và **Self-preference bias** (ưu tiên văn phong của model cùng họ).
- `[A]` **Quy trình Hiệu chuẩn Chống Thiên lệch Tự chấm (Anti-Self-Bias Calibration):**
  - *Chế độ Nhóm / Lớp học (Peer Cross-grading — Mặc định):* Hai học viên chấm độc lập trên cùng tập ≥ 50 mẫu theo rubric đã đóng băng; đo độ đồng thuận người–người trước, giải quyết bất đồng để chốt nhãn chuẩn, sau đó đo độ đồng thuận Judge–Người bằng hệ số **Cohen's kappa ($\kappa$)**.
  - *Chế độ Cá nhân Tự học (Blind Solo Protocol):* Khóa cứng rubric trước khi sinh output; ẩn danh hóa nguồn model/prompt và xáo trộn ngẫu nhiên thứ tự mẫu (blind shuffle); chấm hai lượt cách nhau tối thiểu 24 giờ để kiểm tra độ tự nhất quán ($\kappa_{\text{intra}} \ge 0.80$) trước khi hiệu chuẩn Judge.
- `[A]` **Quy tắc kỷ luật:** Bất kỳ LLM Judge nào chưa đạt $\kappa \ge 0.70$ với nhãn chuẩn của người thì chỉ được dùng làm công cụ gợi ý gỡ lỗi, **cấm dùng làm Quality Gate chặn tự động**.

### M07.3. Hệ thống Chỉ số Đa chiều & Độ ổn định `pass^k`
- `[A]` Nhóm chỉ số thành phần: Schema validity, Retrieval `Recall@k`/`MRR`, Groundedness/Faithfulness, Citation accuracy, Tool selection & argument accuracy.
- `[A]` Nhóm chỉ số hành trình (Trajectory metrics): số bước hội tụ, tỷ lệ bước dư thừa, thời gian, token và **Cost per Successful Task**.
- `[A]` Nhóm chỉ số an toàn & tuân thủ: Policy violation rate, Refusal precision/recall.
- `[A]` **Độ nhất quán sản xuất (`pass@k` vs `pass^k`):**
  - `pass@k` (xác suất đúng *ít nhất 1 lần* trong $k$ lần thử) phù hợp khi có kỹ sư ngồi chọn lọc kết quả hoặc có compiler/verifier lọc tự động.
  - `pass^k` (xác suất đúng *cả $k$ lần liên tiếp* trong $k$ lần chạy độc lập, theo `τ-bench`) mới phản ánh độ tin cậy mà người dùng cuối trải nghiệm trong hệ thống vận hành thực tế.

### M07.4. Kiến trúc Kiểm thử 3 Tầng trong CI (3-Tier CI Architecture)
- `[A]` Triển khai đầy đủ kiến trúc 3 tầng đã định nghĩa tại **Mục A6**:
  - **Tier 1 (Per-commit, 0 USD):** Deterministic unit/contract/security tests + VCR/cassette replay tests.
  - **Tier 2 (Per-PR chạm vào thành phần AI):** Stratified smoke subset (15–25 mẫu đại diện các nhóm khó/biên) + kiểm soát trần chi phí CI cho mỗi PR.
  - **Tier 3 (Pre-release tag `v0.x` / Nightly):** Chạy toàn bộ suite, lặp $k \ge 3$ lần cho tập task trọng yếu để báo cáo `pass^k` và khoảng tin cậy 95%.
- `[A]` Kiểm thử tải (load/concurrency test) và tiêm lỗi hạ tầng (fault injection).

### M07.5. Theo dõi Trôi dạt (Drift) và Chống Ô nhiễm Tập Test
- `[A]` Phát hiện hồi quy âm thầm khi nhà cung cấp cập nhật ngầm trọng số sau một alias model, hoặc khi nâng cấp phiên bản parser/embedding.
- `[A]` Quy chế bảo vệ tập Held-out: lưu tách biệt (hoặc mã hóa/chỉ nạp trong runner Tier 3), cấm đưa mẫu từ Held-out vào few-shot prompt hay tài liệu hướng dẫn của coding agent.

## Lab — Unified 3-Tier Eval Harness (Workbench v0.5)
- Hợp nhất toàn bộ phép đo của `core` (M03), `knowledge` (M04), `tools` (M05) và `agent` (M06) vào gói `evals/` với giao diện CLI thống nhất: `workbench-eval run --tier {1,2,3}`.
- Tính toán tự động Bootstrap 95% CI cho các chỉ số chính, tách bạch rõ trong báo cáo kết quả nào là **Deterministic-verified**, **Human-graded** và **Calibrated-model-graded**.
- Thực hiện hiệu chuẩn ít nhất 1 LLM Judge (vd. Faithfulness Judge hoặc Task Rubric Judge) trên ≥ 50 mẫu theo quy trình Peer Cross-grading (hoặc Blind Solo Protocol).
- Cấu hình GitHub Actions (hoặc GitLab CI) thực thi tự động Tier 1 trên mọi push, Tier 2 trên PR có thay đổi đường dẫn AI kèm trần ngân sách token, và Tier 3 khi tạo release candidate.

## BREAK
- Đưa cùng 30 cặp câu trả lời `(A, B)` cho LLM Judge chấm hai lần với thứ tự đảo ngược `(B, A)` — đo tỷ lệ Judge tự lật ngược phán quyết (position flip rate).
- Tạo 10 cặp đối kháng gồm một câu trả lời **dài, trình bày Markdown bóng bẩy nhưng sai một thông số kỹ thuật then chốt** đấu với một câu trả lời **ngắn gọn, khô khan nhưng đúng tuyệt đối** — đo tỷ lệ Judge mắc bẫy hình thức.
- Cố tình chép 30% câu hỏi trong tập test vào phần few-shot examples của prompt — chứng minh điểm số trên tập bị ô nhiễm tăng vọt trong khi điểm trên tập Held-out đứng yên hoặc giảm.
- Chạy lặp 5 lần cùng một bộ agent task ở cùng một cấu hình (`temperature = 0.2` nếu model nhận tham số này, nếu không thì mặc định) — chỉ ra sự chênh lệch lớn giữa `pass@5` và `pass^5`, đồng thời phân biệt test flaky do xác suất model với lỗi hồi quy thật.

## Mạch E / S
- **E:** Module hoàn thiện toàn bộ hạ tầng mạch E của Workbench.
- **S:** Đưa `Policy Violation Rate` và `High-Severity Security Block Rate` thành chỉ số hạng nhất có quyền đánh trượt bản build ngay ở Tier 2 và Tier 3.

## Quality Gate
- [ ] CLI một lệnh chạy trơn tru cả 3 tầng `--tier 1`, `--tier 2`, `--tier 3`; Tier 1 hoàn tất ≤ 3 phút với 0 cuộc gọi mạng ra provider ngoài; Tier 2 có cơ chế ngắt cứng khi vượt trần chi phí PR.
- [ ] Báo cáo Tier 3 xuất đầy đủ khoảng tin cậy 95%, cả `pass@3` lẫn `pass^3` cho tập agent tasks, và phân nhãn rõ nguồn chấm (`deterministic` / `human` / `model-graded`).
- [ ] Mọi LLM Judge được kích hoạt làm gate tự động đều có báo cáo hiệu chuẩn đạt **Cohen's kappa $\kappa \ge 0.70$** trên ≥ 50 mẫu thực hiện đúng giao thức chống thiên lệch tự chấm, và tỷ lệ lật kết quả khi đảo vị trí ≤ 5%.
- [ ] CI chứng minh khả năng tự động chặn PR khi tiêm một thay đổi prompt làm tụt chỉ số chính vượt ngoài biên khoảng tin cậy.
- [ ] Mọi ca thất bại mức nghiêm trọng trong báo cáo đều được gán mã phân loại căn nguyên (`parsing` / `retrieval` / `generation` / `tool` / `state` / `policy`).
- [ ] Tập Held-out được tách riêng có quy chế kiểm soát truy cập rõ ràng; toàn bộ Gate M00–M06 vẫn đạt.

## Tài liệu tham khảo
- Chip Huyen — *AI Engineering* (O'Reilly, 2025) — các chương về Evaluation Methodology.
- Zheng et al. — *Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena* (2023).
- Yao et al. — *τ-bench: A Benchmark for Tool-Agent-User Interaction in Real-World Domains* (2024 — khái niệm `pass^k`).
- Hamel Husain — *Your AI Product Needs Evals* & Eugene Yan — *Evaluating LLM Systems*.

