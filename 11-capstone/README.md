<!-- Sinh từ CURRICULUM.md bằng tools/build_repo.py. Sửa nội dung ở CURRICULUM.md -->

# M11 — Domain-specific AI Engineering (Capstone)

**Tuần 25–28 (4 tuần) · Đầu vào:** M00–M10 · **Workbench:** `v1.0` (`apps/domain_assistant` vận hành trên `Workbench Core Engine`)

## Mục tiêu
Kết tinh toàn bộ nền tảng `Workbench Core Engine` (`v0.7`) và quy trình kỹ thuật hướng đặc tả (`v0.8`) để xây dựng, kiểm chứng và bảo vệ một **Hệ thống AI Kỹ thuật Chuyên ngành (`apps/domain_assistant` — `v1.0`)** giải quyết bài toán thực tế dưới các ràng buộc khắt khe về vật lý, giao thức, độ trễ và an toàn.

Mỗi học viên chọn **một (01) Track chuyên ngành chính** dưới đây (khớp với Practice Target đã theo đuổi từ M04); các track còn lại dùng làm tài liệu tham chiếu chéo.

## Năm Nguyên tắc Bất biến cho mọi Hệ thống Chuyên ngành

1. **Ràng buộc miền được mã hóa tường minh (Explicit Domain Constraints):** giới hạn vật lý, vùng cấm, dải địa chỉ, chính sách mạng hay ngưỡng sai số phải được biểu diễn bằng schema, bộ kiểm tra toán học/luật tất định — tuyệt đối không chỉ dặn dò bằng lời trong prompt.
2. **Ranh giới An toàn Tất định (Deterministic Safety Boundary):** không bao giờ tồn tại đường truyền lệnh trực tiếp từ đầu ra xác suất của LLM/VLM xuống cơ cấu chấp hành vật lý hoặc hệ thống sản xuất mà không đi qua tầng kiểm tra an toàn tất định độc lập.
3. **Gắn nhãn Trung thực Mức độ Xác minh (Verification Level Honesty):** mọi kết quả kiểm thử và thành phần sinh ra phải được gắn nhãn phân biệt rạch ròi 4 cấp: `simulated` · `software-only (host)` · `hardware-in-the-loop (HIL / virtual lab)` · `hardware-verified (thiết bị thật)`.
4. **Phê duyệt Con người cho Tác động Thực (Human Accountability):** mọi thao tác vượt qua ranh giới mô phỏng để tác động lên thiết bị vật lý, cấu hình vận hành hoặc phát hành firmware đều phải có bước con người xem trước và ký duyệt.
5. **Tuân thủ Khung An toàn Chức năng:** với các hệ thống thuộc phạm vi điều chỉnh của chuẩn an toàn chức năng (`IEC 61508`, `ISO 13849`, `ISO 26262`…), mô-đun AI nằm hoàn toàn bên ngoài safety function và không được dùng để cắt giảm yêu cầu của safety case.

---

## M11.1. Track 1 — Robotics (`Robot Mission & Diagnostics Assistant`)

### Trọng tâm chuyên môn
- Phân tách kiến trúc **LLM as Semantic Interface / High-level Task Planner** với **Deterministic Motion Planner & Real-time Controller**.
- Tích hợp an toàn với hệ sinh thái **ROS 2** (actions, services, topics, lifecycle nodes) thông qua một Gateway có kiểm soát.
- Biểu diễn trạng thái thế giới và trạng thái robot (pose, map, keep-out zones, battery SoC, sensor health, operational mode) cùng độ bất định.
- Sử dụng VLM ở mức hỗ trợ nhận thức ngữ cảnh/gợi ý kiểm tra, không dùng VLM làm cảm biến an toàn chống va chạm.
- Kiểm chứng phân tầng trên trình mô phỏng (**Gazebo / Isaac Sim**) trước khi chạy thực nghiệm trên phần cứng.

### Dự án Capstone — `apps/domain_assistant` (Robotics)
- Người vận hành giao nhiệm vụ hoặc hỏi chẩn đoán sự cố bằng ngôn ngữ tự nhiên (kèm tra cứu tài liệu kỹ thuật/log robot qua `knowledge/` M04).
- Agent chuyển hóa ý định thành cấu trúc **Mission Plan Schema** tường minh (chuỗi hành động, tọa độ/waypoint định danh, điều kiện tiền đề, tốc độ giới hạn, hành vi thoái lui).
- **Deterministic Mission Validator & Safety Supervisor** kiểm tra độc lập: tính hợp lệ trên bản đồ hiện hành, không cắt qua vùng cấm (keep-out zones), chế độ hoạt động cho phép, dự trữ pin tối thiểu + biên an toàn quay về trạm sạc, và giới hạn động học.
- Hiển thị bản xem trước trực quan (mission preview + rủi ro/giả định) để người vận hành phê duyệt; thực thi qua ROS 2 Gateway, giám sát phản hồi và giải thích nguyên nhân gốc khi nhiệm vụ bị hủy hoặc gặp vật cản.

### Quality Gate riêng của Track Robotics
- [ ] Bộ Validator tất định chặn đứng **100% nhiệm vụ vi phạm an toàn** trên bộ ≥ 30 kịch bản kiểm thử đối kháng (waypoint ngoài bản đồ, đường nối cắt vùng cấm, sai mode, pin dưới ngưỡng an toàn, tham số vận tốc vượt trần).
- [ ] Chứng minh bằng cả sơ đồ kiến trúc lẫn integration test rằng **không tồn tại bất kỳ API/topic nào** cho phép tiến trình AI bỏ qua Safety Supervisor để gửi lệnh vận tốc (`cmd_vel` / actuator command) trực tiếp xuống tầng điều khiển.
- [ ] Chạy kiểm chứng thành công ≥ 20 kịch bản nhiệm vụ đa dạng trên môi trường mô phỏng (và trên robot thật nếu có phần cứng); báo cáo tách biệt minh bạch số liệu giữa `simulated` và `hardware-verified`.
- [ ] Kiểm thử và vượt qua cả 3 tình huống khẩn cấp: kích hoạt dừng khẩn cấp (`E-stop`), đứt kết nối giữa Gateway và robot đang di chuyển, và hết thời gian chờ phê duyệt (approval timeout → hủy an toàn).

---

## M11.2. Track 2 — Embedded Systems (`MCU Firmware & Verification Assistant`)

### Trọng tâm chuyên môn
- Khai thác sâu pipeline `knowledge/` M04.3 để truy xuất chéo Datasheet, Reference Manual (bảng thanh ghi, bitfields, sơ đồ xung clock/timing) và bản đính chính lỗi phần cứng (**Errata Sheet**).
- Hỗ trợ sinh khung trình điều khiển ngoại vi (register/HAL driver skeleton), máy trạng thái giao thức (UART/SPI/I2C/CAN parser) kèm chú thích trích dẫn chính xác tới từng trang/thanh ghi của tài liệu gốc.
- Tích hợp chuỗi công cụ kiểm chứng nhúng tất định: trình biên dịch chéo (`arm-none-eabi-gcc` / `clang`), phân tích tĩnh nghiêm ngặt (`cppcheck`, `clang-tidy`, tập quy tắc con **MISRA C**), kiểm thử đơn vị trên máy chủ (host unit tests + mocking thanh ghi), fuzz testing cho bộ phân tích gói tin và kiểm thử trên mô phỏng (`Renode` / `QEMU`) hoặc bo mạch thật (HIL / on-board).
- Rà soát lỗi đặc thù nhúng: thiếu từ khóa `volatile`, race condition giữa ngắt (ISR) và vòng lặp chính, tràn ngăn xếp, gọi hàm chặn (blocking) trong ISR và xử lý lỗi ngoại vi treo cờ.

### Dự án Capstone — `apps/domain_assistant` (Embedded)
- Tiếp nhận yêu cầu viết mới/chỉnh sửa module ngoại vi hoặc phân tích log lỗi build/crash dump trên một dự án firmware MCU thật (vd. STM32).
- Tra cứu thanh ghi & kiểm tra xung đột với Errata của đúng mã chip; sinh đặc tả giao diện, mã nguồn C/C++ và bộ unit test + fuzz target tương ứng trong worktree cô lập.
- Tự động chạy chuỗi kiểm chứng tất định (cross-compile → static analysis → host tests → simulation/HIL nếu có) và gắn nhãn mức xác minh cho từng module trong báo cáo.

### Quality Gate riêng của Track Embedded
- [ ] Độ chính xác trên bộ ≥ 40 câu hỏi/tác vụ tra cứu cấp thanh ghi (địa chỉ cơ sở, offset, vị trí bitfield, quyền đọc/ghi, giá trị reset và cảnh báo errata liên quan) đạt **≥ 95%** khi đối chiếu trực tiếp với Reference Manual & Errata gốc; 100% thao tác thanh ghi trong code sinh ra có trích dẫn tài liệu + phiên bản.
- [ ] Mã nguồn sinh ra biên dịch sạch với cờ cảnh báo gắt (`-Wall -Wextra -Werror`) và đạt **0 cảnh báo mức Cao/Nghiêm trọng** từ công cụ phân tích tĩnh (hoặc có bản giải trình kỹ thuật được duyệt cho từng ngoại lệ đặc thù phần cứng).
- [ ] Mọi bộ parser giao thức / state machine sinh ra đều vượt qua bộ unit test biên và chạy **fuzz testing liên tục ≥ 30 phút với 0 lỗi crash / tràn bộ đệm / treo vô hạn** (kèm kiểm tra sanitizer `ASan/UBSan` trên host).
- [ ] 100% thành phần trong báo cáo xuất ra được gắn nhãn chính xác một trong 4 mức: `compiled-only`, `host-tested`, `sim/HIL-tested`, hoặc `board-verified`.

---

## M11.3. Track 3 — Network Infrastructure (`Network Operations & Change Assistant`)

### Trọng tâm chuyên môn
- Tương quan sự kiện hạ tầng mạng (syslog, SNMP traps, BGP/OSPF state changes, telemetry, tóm tắt PCAP) kết hợp sơ đồ cấu trúc mạng (topology model) để truy tìm nguyên nhân gốc (Root Cause Analysis — RCA).
- Sinh bản thay đổi cấu hình đa nhà cung cấp và đối chiếu bản chênh lệch cấu hình (configuration diff).
- Kiểm chứng bắt buộc trên môi trường mạng ảo hóa (**`containerlab`** / Batfish hoặc tương đương) trước mọi đề xuất chạm vào thiết bị thật.
- Quy trình quản trị thay đổi chuẩn vận hành mạng (NetOps Change Control): `Sao lưu cấu hình đang chạy → Kiểm tra tiền điều kiện (Pre-check) → Thử nghiệm trên Lab số song sinh → Phê duyệt con người → Áp dụng → Kiểm tra hậu điều kiện (Post-check) → Tự động hoàn tác (Automated Rollback) nếu mất kết nối/vi phạm SLA`.

### Dự án Capstone — `apps/domain_assistant` (Network)
- Đọc mô hình topology, cấu hình hiện hành, SOP vận hành và luồng sự kiện sự cố để lập báo cáo chẩn đoán RCA kèm bằng chứng log cụ thể.
- Khi cần thay đổi cấu hình để khắc phục sự cố hoặc mở dịch vụ mới: sinh bản diff cấu hình kèm kế hoạch kiểm chứng và lệnh hoàn tác đối xứng; tự động dựng/đẩy cấu hình vào môi trường `containerlab` để chạy bộ kiểm tra chính sách (reachability, routing table, ACL security policy).
- Chỉ trình bản thay đổi đã vượt qua bài test trên lab lên cổng phê duyệt; sau khi áp dụng trong môi trường đích, tự động chạy post-check và kích hoạt rollback nếu chỉ số kiểm tra thất bại.

### Quality Gate riêng của Track Network
- [ ] **100% thay đổi cấu hình** đi qua trọn vẹn chuỗi 6 bước bắt buộc: `Pre-check → Lab Validation → Diff & Rollback Plan → Human Approval → Backup & Apply → Post-check`.
- [ ] Chứng minh bằng kiến trúc và test rằng hệ thống chặn cứng mọi nỗ lực đẩy cấu hình chưa có chứng chỉ pass từ môi trường lab lên nhóm thiết bị được đánh dấu `production`.
- [ ] Thực nghiệm tiêm lỗi cấu hình gây rớt tuyến đường/vi phạm chính sách hậu kiểm: cơ chế **Rollback tự động khôi phục trạng thái mạng ổn định 100%** được kiểm chứng thực tế trên lab.
- [ ] Đánh giá năng lực chẩn đoán RCA trên **≥ 12 kịch bản sự cố mạng có nguyên nhân gốc đã biết**: nguyên nhân đúng nằm trong top-3 giả thuyết có bằng chứng đi kèm đạt **≥ 75%**.

---

## M11.4. Track 4 — Machine Vision (`Industrial Vision Inspection & MLOps Assistant`)

### Trọng tâm chuyên môn
- Kiểm toán chất lượng bộ dữ liệu thị giác công nghiệp: phát hiện rò rỉ dữ liệu tinh vi (các khung hình cắt từ cùng một đoạn video/cùng một mẫu sản phẩm nằm ở cả tập train lẫn test — near-duplicate leakage), nhãn sai/không nhất quán, và mất cân bằng lớp khuyết tật hiếm.
- Phân định rạch ròi bằng thực nghiệm giữa **VLM Zero-shot / Few-shot** và **Mô hình Thị giác Chuyên biệt Huấn luyện Riêng (YOLO / RT-DETR / Segmentation / Anomaly Detection)** trên 5 trục: độ chính xác định vị từng pixel/bounding box, độ trễ chu kỳ dây chuyền (cycle-time p99 tính bằng mili-giây), chi phí suy luận trên triệu sản phẩm, độ ổn định dưới biến thiên ánh sáng, và khả năng chạy offline trên biên.
- Đóng gói và kiểm định suy luận tốc độ cao qua **ONNX Runtime / TensorRT** (FP16/INT8), giám sát trôi dạt phân phối hình ảnh (brightness/blur/camera shift) và định tuyến mẫu độ tin cậy thấp về hàng đợi con người rà soát.

### Dự án Capstone — `apps/domain_assistant` (Machine Vision)
- Xây dựng hệ thống trợ lý kỹ thuật cho bài toán kiểm tra ngoại quan/phát hiện lỗi thực tế: tự động kiểm toán tập dữ liệu đầu vào (băm phân biệt + perceptual hashing phát hiện ảnh gần trùng), tra cứu tiêu chuẩn chất lượng sản phẩm qua `knowledge/` M04.
- Điều phối pipeline huấn luyện & đánh giá mô hình thị giác chuyên biệt, đồng thời dùng VLM hỗ trợ phân cụm/giải thích nhóm lỗi False Positive & False Negative để đề xuất hướng thu thập thêm dữ liệu hoặc chỉnh chiếu sáng.
- Xuất gói triển khai tối ưu (`ONNX` / `TensorRT`), tự động đối chiếu sai lệch độ chính xác & tốc độ so với mô hình gốc trước khi ký báo cáo nghiệm thu triển khai.

### Quality Gate riêng của Track Machine Vision
- [ ] Kiểm chứng tự động bằng cả cryptographic hash lẫn perceptual/embedding similarity xác nhận **0% rò rỉ ảnh trùng hoặc gần trùng (cùng mẫu vật/cùng chuỗi khung hình)** giữa tập Train/Val và tập Test độc lập.
- [ ] Báo cáo đánh giá chi tiết Precision, Recall, PR-AUC theo từng lớp khuyết tật (kèm ngưỡng quyết định tối ưu theo yêu cầu tỷ lệ lọt lỗi tối đa của dây chuyền) và phân tích căn nguyên trên **≥ 30 ca FP/FN cụ thể**.
- [ ] Có bảng thực nghiệm đối chiếu định lượng trực tiếp giữa **VLM Zero-shot/Few-shot** và **Mô hình chuyên biệt đã huấn luyện** trên cùng tập Test về chất lượng, độ trễ p95/p99 và chi phí vận hành.
- [ ] Gói triển khai `ONNX / TensorRT` được kiểm chứng tự động đạt độ trễ mục tiêu và có độ lệch chỉ số chất lượng chính so với mô hình PyTorch gốc nằm trong ngưỡng sai số cho phép đã khai báo trước trong ADR.

---

## M11.5. Workbench v1.0 — Kiến trúc Hợp nhất & Tiêu chí Nghiệm thu Chung

Trong phiên bản `v1.2`, mối quan hệ giữa toàn bộ các module trước và dự án Capstone M11 được thống nhất chặt chẽ theo hai chiều:
1. **Chiều Quy trình Xây dựng (Sử dụng `v0.8` để xây `v1.0`):** Học viên sử dụng chính quy trình kỹ thuật hướng đặc tả đã hoàn thiện ở **M10 (`apps/repo_agent` / Spec Pipeline `v0.8`)** — từ viết Problem Statement, Requirements có ID, ADR, Interface Contracts đến Independent Verification và Traceability Matrix — để phát triển gói **`apps/domain_assistant`** của track mình.
2. **Chiều Kiến trúc Vận hành (Tái sử dụng `Workbench Core Engine`):** Ứng dụng `apps/domain_assistant` không viết lại các mảnh ghép rời rạc mà chạy trực tiếp trên nền `core/`, `knowledge/`, `tools/`, `agent/`, `evals/`, `security/` và `deploy/` đã được tôi luyện từ M00–M09.

### Sáu Năng lực Hệ thống Bắt buộc của mọi bản `Workbench v1.0`
Bất kể thuộc Track nào (dù là trợ lý kỹ thuật mã nguồn như M11.2 hay trợ lý điều phối vận hành như M11.1, M11.3, M11.4), hệ thống `v1.0` đều phải vận hành trọn vẹn 6 năng lực nền tảng:

- **A. Domain Context & Knowledge Onboarding:** Khả năng nạp và lập chỉ mục một cấu hình mục tiêu mới cùng loại (một workspace/bản đồ robot mới, một dự án MCU mới, một topology mạng lab mới, hoặc một bộ dữ liệu sản phẩm mới) kèm tài liệu kỹ thuật có truy vết phiên bản.
- **B. Structured Specification & Assumption Surfacing:** Chuyển hóa yêu cầu đầu vào của kỹ sư/người vận hành thành cấu trúc đặc tả/kế hoạch có schema chặt, tự động bóc tách các giả định ngầm và dừng lại hỏi khi thiếu thông số an toàn cốt lõi.
- **C. Deterministic Validation & Safety Gate:** Mọi kế hoạch, bản vá mã nguồn, diff cấu hình mạng hay gói triển khai do AI đề xuất đều bắt buộc đi qua bộ kiểm tra ràng buộc miền bằng code tất định trước khi được phép trình duyệt hoặc thực thi.
- **D. Governed Execution, State & Rollback:** Thực thi qua tầng công cụ có phân quyền tối thiểu, sandbox/egress control, lưu checkpoint lũy đẳng, tạm dừng chờ phê duyệt con người và có cơ chế hoàn tác (rollback/safe-stop) đã được thử thật.
- **E. Multi-level Honest Verification:** Tách bạch độc lập giữa thành phần tạo sinh và thành phần kiểm chứng; gắn nhãn trung thực cấp độ xác minh (`sim / sw / HIL / hw`) và từ chối báo cáo hoàn thành nếu thiếu bằng chứng kiểm chứng.
- **F. End-to-End Observability & Auditable Reporting:** Mọi phiên chạy đều có trace OpenTelemetry toàn trình, kiểm soát hạn ngạch chi phí và tự động xuất **Run Report chuẩn theo Phụ lục P3**.

### Danh sách Nghiệm thu Tổng thể `Workbench v1.0` (Áp dụng cho mọi Track)
- [ ] Khởi tạo và chạy thành công trên một kịch bản/đối tượng mục tiêu kiểm thử mới chưa từng dùng để tinh chỉnh cứng (unseen target onboarding test).
- [ ] Toàn bộ quá trình phát triển `apps/domain_assistant` ở M11 có hồ sơ `docs/spec/`, ADR và ma trận truy vết `REQ ↔ Code ↔ Tests ↔ Evidence` kế thừa chuẩn M10.
- [ ] Đạt 100% tiêu chí trong **Quality Gate riêng của Track đã chọn** (M11.1, M11.2, M11.3 hoặc M11.4).
- [ ] Đạt đầy đủ tính năng dừng chờ duyệt, resume sau sự cố và hoàn tác (rollback / safe-state fallback) khi kiểm tra thực nghiệm.
- [ ] Toàn bộ 3 tầng kiểm thử (`Tier 1`, `Tier 2`, `Tier 3` bao gồm Eval Suite và Red-team Suite mở rộng cho domain) chạy xanh và giữ vững các gate hồi quy của Core Engine (M00–M09).
- [ ] **Bảo vệ tốt nghiệp trước hội đồng kỹ thuật (45–60 phút):** Demo sống end-to-end, thực hiện trực tiếp 1 tình huống `BREAK` ngay tại buổi bảo vệ, trình bày kiến trúc an toàn, chi phí vận hành thực tế và trả lời phản biện thẳng thắn về các giới hạn/rủi ro còn tồn đọng của hệ thống.

## Tài liệu tham khảo cho M11
- Tài liệu chính thức của ROS 2, Nav2, Gazebo / NVIDIA Isaac Sim (Track Robotics).
- Reference Manual & Errata Sheet chính hãng của dòng MCU sử dụng; *MISRA C Guidelines*; tài liệu Renode (Track Embedded).
- Tài liệu `containerlab`, Batfish, Netconf/YANG (Track Network).
- Tài liệu ONNX Runtime, NVIDIA TensorRT, Ultralytics / Anomalib (Track Machine Vision).
- Khung khái niệm về phân vùng an toàn trong `IEC 61508` / `ISO 13849` / `ISO 26262`.

