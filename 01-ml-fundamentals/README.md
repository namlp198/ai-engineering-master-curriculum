<!-- Sinh từ CURRICULUM.md bằng tools/build_repo.py. Sửa nội dung ở CURRICULUM.md -->

# M01 — AI & Machine Learning Fundamentals

**Tuần 3–4 · Đầu vào:** M00, đại số tuyến tính và xác suất thống kê cơ bản · **Workbench:** *(Lab độc lập + khung quyết định phương pháp)*

## Mục tiêu
Hiểu bản chất toán học và thống kê của việc học từ dữ liệu, nhận diện bẫy đánh giá mô hình, và rèn năng lực quyết định **khi nào dùng thuật toán tất định, ML cổ điển hay LLM**.

## Kiến thức cốt lõi

### M01.1. Nguyên lý học máy cốt lõi
- `[K]` Phân biệt hệ thống dựa trên luật (rule-based), Machine Learning cổ điển, Deep Learning và Generative AI.
- `[K]` Supervised, unsupervised và self-supervised learning.
- `[A]` Thiết kế tập train / validation / test (bao gồm tách theo thời gian — temporal split và tách theo nhóm thiết bị/người dùng để tránh rò rỉ).
- `[I]` Hàm mất mát (cross-entropy / MSE) và tối ưu hóa Gradient Descent — **tự cài từ đầu cho Logistic Regression bằng NumPy**.
- `[A]` Bias-variance trade-off, overfitting, underfitting, regularization.
- `[A]` Data leakage (rò rỉ đặc trưng và rò rỉ khi tiền xử lý) và xử lý mất cân bằng lớp (class imbalance).

### M01.2. Mạng Nơ-ron (Neural Networks)
- `[K]` Kiến trúc neuron, tầng tuyến tính, hàm kích hoạt phi tuyến (ReLU, GELU, SiLU, Softmax).
- `[I]` Lan truyền tiến (forward pass) và lan truyền ngược (backpropagation / autograd) trên đồ thị tính toán nhỏ kiểu `micrograd`.
- `[K]` Learning rate schedule, mini-batch SGD, AdamW, gradient clipping.
- `[K]` Bản đồ các họ kiến trúc: MLP/GBDT cho bảng, CNN/ViT cho ảnh, Sequence models & Transformer cho chuỗi.

### M01.3. Đo lường và Đánh giá mô hình
- `[A]` Confusion matrix, Accuracy, Precision, Recall, F1, chọn ngưỡng quyết định (threshold tuning) theo chi phí sai số thực tế (chi phí bỏ sót lỗi vs báo động giả).
- `[A]` ROC-AUC và PR-AUC (ưu tiên PR curve khi lớp dương hiếm).
- `[A]` MAE, RMSE và phân tích phân phối sai số phần dư cho bài toán hồi quy.
- `[K]` Độ hiệu chuẩn xác suất (probability calibration: điểm tự tin 0.9 có đúng 90% thực tế không?).
- `[A]` Dịch chuyển phân phối (covariate shift, concept shift) và dữ liệu ngoài phân phối (OOD).

### M01.4. Ranh giới lựa chọn: Thuật toán truyền thống vs ML cổ điển vs LLM
- `[A]` Các bài toán **không nên dùng LLM làm bộ giải chính**: kiểm tra ràng buộc hình học/vật lý tất định, vòng điều khiển thời gian thực có deadline cứng (hard real-time), dự báo/phân loại trên dữ liệu bảng có cấu trúc và nhãn sạch (nơi XGBoost/LightGBM hoặc thống kê vượt trội về độ chính xác, chi phí và tốc độ), hoặc nơi pháp lý đòi hỏi giải thích toán học từng biến đầu vào.

## Lab
1. **`[I]` Tự cài Logistic Regression + Gradient Descent bằng NumPy** (có L2 regularization); kiểm chứng độ hội tụ và đối chiếu trọng số/accuracy với `scikit-learn`.
2. **`[I]` Tự cài engine autograd tối giản (~100 dòng)** và huấn luyện một MLP 2 tầng trên bài toán phi tuyến nhỏ.
3. Huấn luyện bộ phân loại thực tế gần với domain dự kiến (vd. phân loại mã log sự cố mạng/hệ thống, phát hiện bất thường cảm biến hoặc lỗi sản phẩm), luôn bắt đầu từ một **rule-based baseline**.
4. Phân tích chi tiết confusion matrix, đọc trực tiếp ≥ 15 mẫu False Positive / False Negative để tìm nguyên nhân gốc ở dữ liệu.
5. Viết bản **Engineering Decision Memo (≤ 2 trang)**: khi nào bài toán này dùng Rule-based, khi nào dùng Classical ML, khi nào cần LLM/VLM.

## BREAK
- Tiêm một đặc trưng gây rò rỉ tinh vi (vd. ID phiên ghi nhận sinh theo thứ tự nhãn lỗi, hoặc chuẩn hóa `StandardScaler` trên toàn bộ tập trước khi tách train/test) — chứng minh chỉ số test tăng ảo.
- Kiểm thử mô hình trên tập dữ liệu khác điều kiện vận hành (khác dòng thiết bị, phiên bản firmware log khác format, hoặc điều kiện nhiễu mới) — đo mức suy giảm.
- Báo cáo chỉ số Accuracy trên tập dữ liệu lệch 97% / 3% — chứng minh một mô hình "đoán toàn bộ bình thường" đạt 97% accuracy nhưng vô dụng (Recall lớp lỗi = 0%).

## Mạch E / S
- **E:** Mọi kết luận "mô hình hiệu quả" bắt buộc phải vượt qua baseline đơn giản (rule-based / majority / heuristic) trên tập test độc lập, báo cáo tối thiểu 3 metric phù hợp.
- **S:** Lập hồ sơ dữ liệu (data card ngắn): nguồn thu thập, giấy phép sử dụng, có chứa thông tin định danh khách hàng/nhà máy hay không.

## Quality Gate
- [ ] Logistic Regression tự cài bằng NumPy lệch ≤ 1% accuracy và tương đương log-loss so với `scikit-learn` trên cùng tập chia; engine autograd tự cài khớp đạo hàm số (numerical gradient check) với sai số ≤ `1e-5`.
- [ ] Báo cáo phân loại thực tế có baseline rõ ràng, ≥ 3 metric (bao gồm PR-AUC nếu lệch lớp), confusion matrix và phân tích nguyên nhân ≥ 10 ca đoán sai cụ thể.
- [ ] Phát hiện, khoanh vùng và sửa đúng lỗi data leakage trên một pipeline mẫu cho sẵn.
- [ ] Bản Decision Memo định lượng rõ 5 trục so sánh: chất lượng, độ trễ (p99), chi phí vận hành, khả năng giải thích/kiểm định an toàn, và chi phí tạo nhãn.

## Tài liệu tham khảo
- Aurélien Géron — *Hands-On Machine Learning with Scikit-Learn, Keras, and TensorFlow*.
- Andrej Karpathy — *Neural Networks: Zero to Hero* (bài `micrograd`).
- 3Blue1Brown — Chuỗi video *Neural Networks*.
- Chip Huyen — *Designing Machine Learning Systems* (chương Data Distribution Shifts & Evaluation).


## Bài học và lab trong repo

- [1.1-hoc-may-cot-loi](lessons/1.1-hoc-may-cot-loi.md)
- [1.2-mang-no-ron](lessons/1.2-mang-no-ron.md)
- [1.3-do-luong-va-danh-gia](lessons/1.3-do-luong-va-danh-gia.md)
- [1.4-chon-phuong-phap](lessons/1.4-chon-phuong-phap.md)
- [LAB-01-01](labs/LAB-01-01.md)
- [LAB-01-02](labs/LAB-01-02.md)
- [LAB-01-03](labs/LAB-01-03.md)
- [LAB-01-04](labs/LAB-01-04.md)
- [LAB-01-05](labs/LAB-01-05.md)
