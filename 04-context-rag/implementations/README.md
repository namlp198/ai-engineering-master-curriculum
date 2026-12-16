# implementations/ — mã nền cho lab M04

| Thư mục | Cho sẵn | Bạn viết |
|---|---|---|
| `corpus/` | tài liệu **hư cấu** WB32F4, `manifest.json`, `ground_truth.jsonl` mẫu | thay bằng tài liệu của bạn |
| `lab-04-01/` | `test_documents.py`, `test_tables.py` | `documents.py`, `tables.py` |
| `lab-04-02/` | `test_retrieval.py` | `retrieval.py` |
| `lab-04-03/` | `test_grounding.py` | `grounding.py` |
| `lab-04-04/` | `test_rag_eval.py` | `rag_eval.py` |
| `reference/` | Lời giải tham khảo — **chỉ xem sau khi tự làm** | — |

```bash
uv sync --group m04
uv run pytest 04-context-rag      # test mã bạn viết
```

PowerShell, chạy lời giải tham khảo:

```powershell
$env:WB_REF=1; uv run pytest 04-context-rag; Remove-Item Env:WB_REF
```

Không test nào gọi model thật.
