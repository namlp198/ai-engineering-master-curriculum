# implementations/ — mã nền cho lab M03

| Thư mục | Cho sẵn | Bạn viết |
|---|---|---|
| `prompts/` | `assistant/v1.md`, `lock.json` | phiên bản mới khi cần |
| `lab-03-01/` | `test_gateway.py` | `gateway.py` |
| `lab-03-02/` | `test_prompt_registry.py`, `test_structured.py` | `prompt_registry.py`, `answer_schema.py`, `structured.py` |
| `lab-03-03/` | `test_sessions.py`, `test_redact.py` | `sessions.py`, `redact.py` |
| `lab-03-04/` | `test_app.py`, `test_smoke_eval.py` | `app.py`, `smoke_eval.py` |
| `reference/` | Lời giải tham khảo — **chỉ xem sau khi tự làm** | — |

```bash
uv run pytest 03-llm-application      # test mã bạn viết
```

PowerShell, chạy lời giải tham khảo:

```powershell
$env:WB_REF=1; uv run pytest 03-llm-application; Remove-Item Env:WB_REF
```

Không test nào gọi model thật.
