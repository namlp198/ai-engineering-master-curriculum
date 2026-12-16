# AI Engineering Master Curriculum (tiếng Việt)

Giáo trình 28 tuần (người học một mình nên dự phòng tới ~36 tuần) về xây dựng, đánh giá, bảo mật và vận hành hệ thống AI trong môi trường kỹ thuật.

- Phiên bản: **1.3** · Python ≥ 3.11, `uv` · Lab chạy trên Windows; phần tín hiệu/quan sát cần Linux hoặc WSL2
- Tài liệu gốc: [CURRICULUM.md](CURRICULUM.md) · Lộ trình: [LEARNING-ROADMAP.md](LEARNING-ROADMAP.md) · [Nhật ký thay đổi](CHANGELOG.md)

## Bắt đầu

1. Đọc phần A của `CURRICULUM.md`; chọn Capstone track trước M04.
2. `uv sync`, rồi `python tools/check_labs.py` để kiểm tra môi trường (LAB-02-01 cần thêm `uv sync --group m02`, tải PyTorch; thiếu thì test đối chiếu bị skip; M04 cần thêm nhóm `m04`: `uv sync --group m02 --group m04`).
3. Vào [00-engineering-prerequisites/](00-engineering-prerequisites/README.md): bài 0.1–0.4 và LAB-00-01…05.
4. Qua module bằng báo cáo theo [templates/gate-report.md](templates/gate-report.md), lưu vào `reports/`.

## Module

| Module | Thư mục | Nội dung |
|---|---|---|
| M00 Engineering prerequisites | [00-engineering-prerequisites](00-engineering-prerequisites/README.md) | **Đã viết** |
| M01 AI/ML fundamentals | [01-ml-fundamentals](01-ml-fundamentals/README.md) | **Đã viết** |
| M02 LLM fundamentals | [02-llm-fundamentals](02-llm-fundamentals/README.md) | **Đã viết** |
| M03 LLM application | [03-llm-application](03-llm-application/README.md) | **Đã viết** |
| M04 Context & RAG | [04-context-rag](04-context-rag/README.md) | **Đã viết** |
| M05 Tools & integration | [05-tools-integration](05-tools-integration/README.md) | Đề cương |
| M06 Agent engineering | [06-agent-engineering](06-agent-engineering/README.md) | Đề cương |
| M07 Evaluation | [07-evaluation](07-evaluation/README.md) | Đề cương |
| M08 Security & governance | [08-security-governance](08-security-governance/README.md) | Đề cương |
| M09 Production & edge | [09-production-edge](09-production-edge/README.md) | Đề cương |
| M10 AI-assisted engineering | [10-ai-assisted-engineering](10-ai-assisted-engineering/README.md) | Đề cương |
| M11 Capstone | [11-capstone](11-capstone/README.md) | Đề cương |

## Giáo trình liên quan (nguồn Practice Target theo track)

| Track M11 | Repo |
|---|---|
| Robotics | `slam-nav2-master-curriculum` |
| Embedded | `embedded-systems-master-curriculum` |
| Network | `network-infrastructure-master-curriculum` |

Ba repo nằm cùng cấp với repo này. Machine Vision chưa có repo giáo trình đi kèm.

## Trạng thái nội dung

Đã viết: **M00** (4 bài, 5 lab; LAB-00-01…03 có test, LAB-00-01/02 có lời giải tham khảo) và **M01** (4 bài, 5 lab; LAB-01-01…04 có test và lời giải tham khảo; dữ liệu log là dữ liệu tổng hợp) và **M02** (6 bài, 4 lab có test và lời giải tham khảo; test dùng mock, phần đo trên model thật người học tự chạy) và **M03** (5 bài, 4 lab có test và lời giải tham khảo: gateway, prompt registry, đầu ra có cấu trúc, phiên, REST/SSE) và **M04** (5 bài, 4 lab có test và lời giải tham khảo; tài liệu mẫu là hư cấu, chưa đo với embedding model thật). M05–M11 mới có README sinh từ giáo trình.

Đã kiểm chứng trên Windows: test lời giải tham khảo, ruff, pyright. **Chưa chạy thử:** `Dockerfile`, `ci.yml`, gitleaks, LAB-00-05, `SIGTERM` trên Linux, `llm_client` và `gateway` với model thật (API Claude, Ollama), `ci-tier2.yml`, Golden Set v1 và gate 200 truy vấn, retrieval M04 với embedding và reranker thật.

## Quy ước

- `CURRICULUM.md` là nguồn chuẩn. Sửa ở đó rồi chạy `python tools/build_repo.py .`; chỉ README module được sinh lại.
- Tên tệp bài học: chữ thường, không dấu, nối bằng gạch ngang.
- `implementations/reference/` chỉ xem sau khi tự làm.
