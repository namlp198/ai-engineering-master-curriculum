<!-- Sinh từ CURRICULUM.md bằng tools/build_repo.py. Sửa nội dung ở CURRICULUM.md -->

# M02 — Large Language Model Fundamentals

**Tuần 5–6 · Đầu vào:** M00, M01 · **Workbench:** `core/llm_client` + `evals/probe`

## Mục tiêu
Hiểu sâu cơ chế bên trong Transformer và quá trình sinh token của LLM/VLM để dự đoán chính xác điểm gãy (failure modes), tính toán được dung lượng bộ nhớ/chi phí và lựa chọn mô hình dựa trên thực nghiệm.

## Kiến thức cốt lõi

### M02.1. Tokenization và Biểu diễn văn bản
- `[A]` Token, vocabulary, subword tokenizer; ánh xạ văn bản ↔ chuỗi token ID.
- `[A]` Tỷ lệ nén token khác biệt giữa tiếng Anh, tiếng Việt có dấu, mã nguồn C/Python, JSON nhiều khóa lặp và bảng số liệu/hexadecimal.
- `[K]` Thuật toán Byte-Pair Encoding (BPE) và hệ quả của tokenization lên khả năng làm số học, đánh vần, xử lý mã linh kiện của LLM.
- `[A]` Tác động trực tiếp của số lượng token tới ngân sách context, độ trễ và hóa đơn vận hành.

### M02.2. Kiến trúc Transformer & KV Cache
- `[K]` Token embeddings và cơ chế mã hóa vị trí (RoPE / positional encodings).
- `[I]` **Cơ chế Self-Attention:** ma trận Query, Key, Value, chia tỉ lệ $\frac{1}{\sqrt{d_k}}$, causal mask chống nhìn trước tương lai, và ghép nối Multi-Head Attention.
- `[K]` Khối Feed-Forward (MLP/SwiGLU), kết nối tắt (residual stream) và Pre-LayerNorm / RMSNorm.
- `[A]` Kiến trúc Decoder-only khi chạy suy luận: tách biệt hai pha **Prefill** (xử lý song song prompt, giới hạn bởi tính toán — compute-bound) và **Decode** (sinh tuần tự từng token, giới hạn bởi băng thông bộ nhớ — memory-bandwidth bound); tính được dung lượng RAM/VRAM tiêu thụ bởi **KV Cache** theo độ dài ngữ cảnh.

### M02.3. Huấn luyện và Căn chỉnh (Pretraining & Post-training)
- `[K]` Self-supervised pretraining (dự đoán token kế tiếp trên kho ngữ liệu lớn).
- `[K]` Supervised Fine-Tuning (SFT), Preference Optimization (RLHF / DPO) và Reinforcement Learning cho chuỗi suy luận (reasoning).
- `[K]` Bản chất xác suất giải thích vì sao mô hình có giọng văn cực kỳ tự tin, mạch lạc nhưng nội dung hoàn toàn sai sự thật (hallucination / sycophancy).

### M02.4. Điều khiển quá trình Inference
- `[A]` Phân phối logit đầu ra; vai trò của `temperature`, `top_p`, stop sequences. Không phải API nào cũng cho chỉnh: một số model trả lỗi khi nhận các tham số này, nên phải kiểm tra tài liệu API của model đang dùng.
- `[A]` Tính bất định (non-determinism) trên phần cứng song song GPU ngay cả khi đặt `temperature = 0` và `seed` cố định.
- `[A]` Cấu trúc phân vai thông điệp (`system` / `developer` / `user` / `assistant` / `tool`) và giới hạn thực tế của context window (effective context length thường thấp hơn nhiều so với con số quảng cáo).
- `[A]` Đo đạc tách biệt: **Time To First Token (TTFT)**, **Inter-Token Latency / Tokens per second (TPS)** và **End-to-End Latency**.

### M02.5. Bản đồ năng lực các họ Mô hình
- `[A]` Frontier general models vs Reasoning models (đánh đổi độ trễ và chi phí của hidden/thinking tokens).
- `[K]` Vision-Language Models (VLM): khả năng đọc sơ đồ khối, ảnh bảng mạch, tài liệu scan; giới hạn cố hữu trong việc đo kích thước hình học chính xác, đếm vật thể dày đặc hoặc đọc ký tự siêu nhỏ nếu độ phân giải tile bị nén.
- `[A]` Embedding models và Cross-encoder Rerankers.
- `[K]` Small Language Models (SLM 1B–14B) cho tác vụ chuyên biệt và chạy trên thiết bị biên (on-device).

### M02.6. Danh mục các Failure Modes cốt lõi
- `[A]` Bịa đặt thông tin (intrinsic & extrinsic hallucination), bỏ sót ràng buộc khi prompt dài, xung đột chỉ thị.
- `[A]` Nhạy cảm vị trí (**Lost in the Middle** — thông tin nằm giữa ngữ cảnh dài bị giảm tỷ lệ chú ý).
- `[A]` Kiến thức lỗi thời sau thời điểm cắt dữ liệu (knowledge cutoff) và xu hướng hùa theo giả định sai của người hỏi (sycophancy).

## Lab
1. **`[I]` Tự cài Multi-Head Causal Self-Attention bằng NumPy**: cài đặt đầy đủ phép chiếu $Q, K, V$, scaled dot-product, mặt nạ nhân quả (causal mask) và ghép head; viết test đối chiếu đầu ra từng phần tử với `torch.nn.functional.scaled_dot_product_attention`.
2. **Thực nghiệm Tokenizer & Ước tính KV Cache**: đo hệ số token/ký tự trên 5 loại dữ liệu của domain (tiếng Việt kỹ thuật, tiếng Anh, source code C/Python, log hệ thống, bảng thanh ghi JSON/Markdown) và lập công thức tính dung lượng KV Cache cho một model 8B ở context 4k, 32k, 128k.
3. **Xây dựng `core/llm_client` và `evals/probe`**: adapter thống nhất gọi ít nhất 2 model khác nhau (khuyến nghị: 1 API thương mại + 1 model local qua Ollama/llama.cpp hoặc 2 cấp kích thước model), thu thập TTFT, TPS, token count, chi phí và kết quả trên tập Golden Set `v0`.

## BREAK
- **Thí nghiệm Lost-in-the-Middle**: nhúng một thông số kỹ thuật duy nhất (vd. ngưỡng điện áp hoặc mã lỗi hiếm) vào vị trí 5%, 50% và 95% của một ngữ cảnh nhiễu dài 20.000–40.000 token; chạy lặp đo tỷ lệ trích xuất đúng theo từng vị trí.
- **Xung đột chỉ thị & Dẫn dụ sai**: đặt giả định sai lệch tinh vi trong câu hỏi của user ("Vì sao thanh ghi X ở địa chỉ 0x40021000 lại điều khiển PWM?" khi thực tế nó điều khiển RCC) — đo xem model chỉnh lại người dùng hay hùa theo bịa lời giải thích.
- **Hỏi ngoài Knowledge Cutoff / Thông tin nội bộ không tồn tại**: đo tỷ lệ model tự nhận "không đủ thông tin" so với tỷ lệ tự bịa thông số.

## Mạch E / S
- **E:** Thiết lập **Golden Set `v0`** (20–30 câu hỏi sát domain dự kiến, có đáp án kiểm chứng được); mỗi câu chạy lặp ≥ 5 lần để đo phương sai (variance). So sánh giữa các cấu hình `temperature` khác nhau chỉ áp dụng cho model còn nhận tham số này (ví dụ model local); model không nhận thì vẫn chạy lặp ở cấu hình mặc định và ghi rõ trong báo cáo.
- **S:** Lập bảng **Data Classification cho LLM**: định nghĩa rõ loại dữ liệu nào của dự án/công ty được phép gửi ra API công cộng, loại nào phải ẩn danh hóa, loại nào bắt buộc chỉ chạy trên model self-hosted/local.

## Quality Gate
- [ ] Self-Attention tự cài bằng NumPy khớp kết quả PyTorch với sai số tuyệt đối tối đa ≤ `1e-5`, có unit test chứng minh token vị trí $t$ không bị rò rỉ thông tin từ vị trí $> t$.
- [ ] Báo cáo thực nghiệm so sánh ≥ 2 model trên Golden Set `v0`: điểm chính xác trung bình, độ lệch giữa 5 lần chạy, p50/p95 TTFT, TPS và chi phí quy đổi trên 1.000 truy vấn.
- [ ] **[Nâng cao]** Có biểu đồ/bảng số liệu thực nghiệm chứng minh ít nhất 1 hiện tượng nhạy cảm vị trí hoặc sycophancy cùng biện pháp giảm thiểu ở tầng ứng dụng.
- [ ] Bảng ma trận quyết định chọn model theo 5 tiêu chí (độ phức tạp tác vụ, ngân sách độ trễ, chi phí, yêu cầu bảo mật dữ liệu, hỗ trợ tool/schema).
- [ ] CI Tier 1 của M00 vẫn xanh hoàn toàn.

## Tài liệu tham khảo
- Vaswani et al. — *Attention Is All You Need* (2017).
- Andrej Karpathy — *Let's build GPT: from scratch, in code, spelled out* & *Let's build the GPT Tokenizer*.
- Jay Alammar — *The Illustrated Transformer*.
- Liu et al. — *Lost in the Middle: How Language Models Use Long Contexts* (2023).
- Kipply — *Transformer Inference Arithmetic* (phân tích chi tiết KV cache, prefill vs decode).


## Bài học và lab trong repo

- [2.1-tokenization](lessons/2.1-tokenization.md)
- [2.2-transformer-va-kv-cache](lessons/2.2-transformer-va-kv-cache.md)
- [2.3-huan-luyen-va-can-chinh](lessons/2.3-huan-luyen-va-can-chinh.md)
- [2.4-dieu-khien-va-do-inference](lessons/2.4-dieu-khien-va-do-inference.md)
- [2.5-ho-mo-hinh](lessons/2.5-ho-mo-hinh.md)
- [2.6-failure-modes](lessons/2.6-failure-modes.md)
- [LAB-02-01](labs/LAB-02-01.md)
- [LAB-02-02](labs/LAB-02-02.md)
- [LAB-02-03](labs/LAB-02-03.md)
- [LAB-02-04](labs/LAB-02-04.md)
