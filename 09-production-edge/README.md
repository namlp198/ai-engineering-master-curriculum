<!-- Sinh từ CURRICULUM.md bằng tools/build_repo.py. Sửa nội dung ở CURRICULUM.md -->

# M09 — Production AI Systems, Edge & Model Adaptation

**Tuần 21–22 · Đầu vào:** M07, M08 · **Workbench:** `v0.7`

## Mục tiêu
Đưa Workbench lên kiến trúc triển khai sẵn sàng cho vận hành thực tế với khả năng quan sát phân tán toàn trình, tối ưu hóa sâu chi phí/độ trễ, quy trình nâng cấp mô hình an toàn (canary/rollback), đồng thời làm chủ năng lực tự vận hành mô hình trên thiết bị biên (Edge) hoặc tinh chỉnh mô hình chuyên biệt (Model Adaptation) theo định hướng chuyên ngành.

## Kiến thức cốt lõi (Phần bắt buộc chung cho mọi Track: M09.1 – M09.5)

### M09.1. Kiến trúc Triển khai Dịch vụ AI (Deployment Architecture)
- `[A]` Tách tiến trình API Gateway / Web server bất đồng bộ khỏi tầng Background Worker xử lý các vòng lặp agent dài qua hàng đợi bền vững (queue-based job processing).
- `[A]` Quản lý lưu trữ trạng thái phiên, cơ sở dữ liệu quan hệ, chỉ mục vector, bộ nhớ đệm và kho lưu trữ đối tượng (artifacts/reports).
- `[K]` Phân tích bài toán chọn hạ tầng: Managed Cloud API vs On-Premise GPU Server vs Hybrid Cloud–Edge.

### M09.2. Khả năng Quan sát Toàn trình (Observability & Online Eval)
- `[A]` Distributed Tracing tuân thủ **OpenTelemetry Semantic Conventions for Generative AI**: một trace duy nhất nối liền từ HTTP request → hàng đợi → truy vấn RAG → từng lần gọi LLM (ghi phiên bản prompt, model, nhiệt độ, token, độ trễ TTFT/decode) → từng lần thực thi tool → phản hồi cuối.
- `[A]` Bảng điều khiển (Dashboard) theo dõi thời gian thực: phân phối độ trễ `p50 / p95 / p99`, TTFT, lưu lượng, tỷ lệ lỗi phân theo bảng phân loại (error taxonomy), và tốc độ đốt ngân sách.
- `[A]` Ghi log bảo vệ quyền riêng tư (privacy-aware telemetry: phân quyền xem payload thô hoặc băm/ẩn danh hóa PII).
- `[A]` **Đánh giá trực tuyến (Online Evaluation & Drift Alerting):** trích mẫu bất đồng bộ một tỷ lệ traffic thực tế để chấm chất lượng nền mà không làm tăng độ trễ của người dùng; phát cảnh báo khi tỷ lệ từ chối, lỗi schema hoặc điểm groundedness trượt khỏi ngưỡng lịch sử.

### M09.3. Kỹ thuật Tối ưu Hiệu năng (Performance Engineering)
- `[A]` Tối ưu hóa đường găng độ trễ: streaming từng phần, song song hóa bước kiểm tra đầu vào / truy xuất độc lập, gom lô (batching) cho tác vụ nhúng tài liệu, quản lý áp lực ngược (backpressure) khi hàng đợi dâng cao.

### M09.4. Kỹ thuật Tối ưu Chi phí (Cost Engineering)
- `[A]` Bóc tách cấu thành chi phí toàn phần: input tokens, output/reasoning tokens, hệ số nhân do retry/vòng lặp agent sửa lỗi (retry amplification), embedding, reranking và hạ tầng chạy nền.
- `[A]` **Các đòn bẩy giảm chi phí chủ lực (Cost Levers):**
  1. **Prompt Caching:** thiết kế cấu trúc prompt đặt toàn bộ phần bất biến (system instructions, tool definitions, tài liệu tham chiếu tĩnh) cố định tuyệt đối ở phần đầu (prefix) để đạt tỷ lệ trúng bộ nhớ đệm cao.
  2. **Model Routing / Cascading:** định tuyến tác vụ phân loại/trích xuất đơn giản sang model nhỏ tốc độ cao, chỉ chuyển tác vụ lập luận phức tạp sang model lớn.
  3. **Batch API:** gom các luồng xử lý không cần phản hồi tức thời (nạp tài liệu, mô tả sơ đồ, chạy Tier 3 eval ban đêm) sang chế độ lô giá rẻ.
  4. **Context Pruning & Output Bounding:** cắt bỏ đoạn truy xuất điểm thấp sau rerank và giới hạn độ dài đầu ra hợp lý.
- `[A]` Thước đo kinh tế chuẩn: **Cost per Successful Verified Task** (chi phí tính trên mỗi tác vụ hoàn thành đúng, không phải chi phí rẻ trên mỗi request bị lỗi phải chạy lại).

### M09.5. Quản lý Vòng đời Mô hình (Model Lifecycle Management)
- `[A]` Ghim cứng phiên bản model cụ thể (version pinning, tránh trỏ thẳng vào nhãn `latest` trên môi trường sản xuất).
- `[A]` Quy trình nâng cấp chuẩn: `Chạy Offline Eval Tier 3 đạt gate → Triển khai Canary trên tỷ lệ nhỏ traffic → Đối chiếu chỉ số Online → Promote 100% hoặc Rollback tức thì bằng cấu hình`.
- `[A]` Kịch bản sống sót khi nhà cung cấp chính sập diện rộng (circuit breaker + degraded mode hoặc chuyển sang model dự phòng khác nhà cung cấp).

## Chuyên đề Tự chọn theo Track (Bắt buộc hiểu `[K]` cả hai; triển khai `[A]` 1 chuyên đề trong Lab: bắt buộc với Robotics/Embedded/Vision, Nâng cao với Network)

> [!TIP]
> - Học viên theo **Track Robotics, Embedded Systems hoặc Machine Vision** được khuyến nghị mạnh chọn **Chuyên đề 9A (Edge & Self-hosted Inference)**.
> - Học viên theo **Track Network Infrastructure** (kể cả kỹ sư phần mềm chọn track này) có thể chọn **Chuyên đề 9A (Self-hosted vLLM/llama.cpp)** hoặc **Chuyên đề 9B (Fine-tuning & Distillation)**.

### M09.6 (Chuyên đề 9A). Self-hosted, Quantization & Edge Inference
- `[K]` *(Chung)* / `[A]` *(Chọn 9A)*: Bài toán ngân sách bộ nhớ phần cứng: trọng số mô hình + KV Cache theo độ dài ngữ cảnh và số luồng đồng thời; đặc thù **bộ nhớ hợp nhất CPU/GPU (Unified Memory)** trên các bo mạch biên như dòng NVIDIA Jetson Orin.
- `[K]` / `[A]`: Lượng tử hóa mô hình (**Quantization:** `FP16/BF16 → INT8 / INT4`, định dạng `GGUF`, `AWQ`, `FP8`) và đo kiểm định lượng mức suy giảm độ chính xác (đặc biệt trên tác vụ đọc bảng số liệu và gọi tool) so với bản gốc.
- `[K]` / `[A]`: Vận hành động cơ phục vụ mô hình: `vLLM` (PagedAttention, continuous batching cho máy chủ GPU) hoặc `llama.cpp` / `TensorRT-LLM` (cho máy trạm và thiết bị biên), kết hợp **Grammar-constrained decoding** để giữ tỷ lệ đúng JSON schema trên SLM 3B–8B.
- `[K]` / `[A]`: **Đồng cư trú tài nguyên trên thiết bị biên (Co-tenancy & Thermal/Power Budget):** giới hạn VRAM/threads để khi SLM sinh token không làm nghẽn băng thông bộ nhớ, không gây tụt FPS của luồng xử lý ảnh camera hoặc làm trễ chu kỳ điều khiển thời gian thực.

### M09.7 (Chuyên đề 9B). Model Adaptation — Fine-tuning & Task Distillation
- `[K]` *(Chung)* / `[A]` *(Chọn 9B)*: Đường biên quyết định tinh chỉnh mô hình: **chỉ fine-tune** để cố định hành vi/định dạng chuyên biệt, ép rút ngắn prompt dài lặp đi lặp lại, giảm độ trễ/chi phí bằng model nhỏ hoặc giữ dữ liệu tuyệt mật nội bộ; **không fine-tune** thay cho RAG khi tri thức nguồn thay đổi liên tục.
- `[K]` / `[A]`: Thực hiện quy trình chuẩn bị tập dữ liệu sạch (khử trùng lặp với tập test), chạy tinh chỉnh tham số hiệu quả (**PEFT: LoRA / QLoRA**) hoặc **Chưng cất tác vụ (Distillation:** dùng model lớn đã qua kiểm chứng sinh nhãn chất lượng cao để dạy một SLM nhỏ cho một tác vụ hẹp cố định).
- `[K]` / `[A]`: Đánh giá công bằng trên cùng bộ Eval Suite M07 giữa `(Model nhỏ đã LoRA)` vs `(Model nhỏ gốc + Few-shot/RAG)` vs `(Model lớn qua API)` về chất lượng, độ trễ, chi phí và hiện tượng quên kiến thức tổng quát (catastrophic forgetting).

## Lab — Deployed & Optimized Workbench (v0.7)
- Đóng gói hệ thống đa dịch vụ bằng `Docker Compose` trong `deploy/`: API service + Worker + Queue/Cache + DB/Vector DB + OpenTelemetry Collector + hệ thống lưu trữ trace và bảng điều khiển giám sát (vd. Jaeger/Tempo + Prometheus + Grafana hoặc Phoenix/Langfuse tự host qua OTel).
- Cài đặt quản lý hạn ngạch chi phí (cost quota), áp dụng tối thiểu **2 đòn bẩy tối ưu chi phí/độ trễ** (bắt buộc có tối ưu cấu trúc prefix cho Prompt Caching hoặc Model Routing) và đo hiệu quả trước–sau.
- Thực hiện thật một chu trình nâng cấp/thay đổi model qua cấu hình **Canary → Giám sát → Rollback**.
- **[Bắt buộc: Robotics/Embedded/Vision · Nâng cao: Network]** Hoàn thành phần thực hành `[A]` của **Chuyên đề 9A** (chạy SLM lượng tử hóa local/Jetson, đo tốc độ, bộ nhớ, nhiệt/công suất và điểm Golden Set so với API) **hoặc Chuyên đề 9B** (huấn luyện 1 adapter LoRA/QLoRA cho một tác vụ con trong Workbench và đo kiểm bằng Eval Suite M07).

## BREAK
- Ngắt hoàn toàn kết nối tới nhà cung cấp LLM chính trong 10 phút giữa lúc hệ thống đang nhận tải — kiểm tra cơ chế chuyển mạch dự phòng hoặc trả trạng thái suy giảm an toàn (graceful degradation), đảm bảo 0 job trong hàng đợi bị mất dấu.
- Tạo cơn bão thử lại (**Retry Storm**): 30 client đồng loạt bắn request và retry tức thì khi backend chậm lại — kiểm tra rate limiter, jitter và hàng đợi giữ cho hệ thống không sập dây chuyền.
- Chèn một dấu thời gian (`timestamp` thay đổi từng giây) ngay dòng đầu tiên của System Prompt — quan sát tỷ lệ trúng Prompt Cache rơi về 0% và chi phí/TTFT tăng vọt trên dashboard.
- *(Với Chuyên đề 9A)* Chạy suy luận SLM liên tục đồng thời với một tiến trình xử lý ảnh/tải giả lập thời gian thực — đo mức sụt giảm FPS/jitter khi chưa khóa trần tài nguyên và sau khi khóa.
- *(Với Chuyên đề 9B)* Kiểm thử model sau LoRA trên các câu hỏi ngoài tác vụ hẹp ban đầu (như từ chối câu hỏi không có đáp án hoặc tuân thủ an toàn) để phát hiện hiện tượng suy thoái năng lực nền.

## Mạch E / S
- **E:** Kích hoạt Online Sampling Eval kèm cảnh báo drift trên dashboard; bắt buộc mọi thay đổi model ID phải đính kèm báo cáo Tier 3 trước khi bật Canary.
- **S:** Đảm bảo cô lập dữ liệu đa người dùng (tenant isolation) xuyên suốt cả tầng response cache lẫn tầng truy vấn Vector DB (User B không bao giờ nhận được bản trả lời cache từ tài liệu riêng của User A); ẩn danh hóa dữ liệu nhạy cảm trên hệ thống trace.

## Quality Gate
- [ ] Truy xuất được trọn vẹn một request đa bước (`HTTP API → Queue → Worker → Retrieval → LLM → Tool → Response`) trên một biểu đồ Distributed Trace duy nhất với đầy đủ thuộc tính OpenTelemetry GenAI.
- [ ] Dashboard vận hành hiển thị sống các chỉ số: `p50/p95` latency, TTFT, tỷ lệ trúng cache, phân loại lỗi, token và **Cost per Successful Task**.
- [ ] Đạt mức cải thiện định lượng **giảm ≥ 30% chi phí trên mỗi task thành công HOẶC giảm ≥ 30% độ trễ p95** so với bản `v0.6`, trong khi các chỉ số chất lượng chính trên Eval Suite không suy giảm ngoài khoảng tin cậy 95%.
- [ ] Vượt qua bài kiểm tra giả lập sập provider chính 10 phút với **0 tác vụ trong hàng đợi bị thất lạc hoặc hỏng trạng thái**.
- [ ] Có bằng chứng log/metrics đã thực hiện thành công một đợt triển khai Canary và kích hoạt Rollback về phiên bản cũ trong **≤ 2 phút**.
- [ ] **[Bắt buộc: Robotics/Embedded/Vision · Nâng cao: Network]** Hoàn thành báo cáo thực nghiệm định lượng có số liệu đo đạc tái tạo được cho chuyên đề đã chọn (**9A: Edge/Quantized SLM** hoặc **9B: LoRA/Distillation**).
- [ ] Kiểm thử tự động xác nhận 0 rò rỉ chéo giữa các tenant qua lớp bộ nhớ đệm (cache poisoning/leakage); toàn bộ Gate M00–M08 vẫn đạt.

## Tài liệu tham khảo
- OpenTelemetry — *Semantic Conventions for Generative AI Systems*.
- Kwon et al. — *Efficient Memory Management for Large Language Model Serving with PagedAttention* (`vLLM`, 2023).
- Hu et al. — *LoRA: Low-Rank Adaptation of Large Language Models* (2021); Dettmers et al. — *QLoRA* (2023).
- Kho mã nguồn & tài liệu kỹ thuật `llama.cpp`, NVIDIA Jetson AI Lab / TensorRT-LLM.
- Beyer et al. — *Site Reliability Engineering* (Google SRE Book — chương Canarying Releases & Handling Overload).

