# implementations/ — mã nền cho lab M02

| Thư mục | Cho sẵn | Bạn viết |
|---|---|---|
| `lab-02-01/` | `test_attention.py` | `attention.py` **[I]** |
| `lab-02-02/` | `test_tokens_kv.py` | `tokens_kv.py` |
| `lab-02-03/` | `test_llm_client.py`, `test_probe.py` | `llm_client.py`, `probe.py` |
| `lab-02-04/` | `test_position.py` | `position.py` |
| `reference/` | Lời giải tham khảo — **chỉ xem sau khi tự làm** | — |

```bash
uv run --group m02 pytest 02-llm-fundamentals      # test mã bạn viết
```

PowerShell, chạy lời giải tham khảo:

```powershell
$env:WB_REF=1; uv run --group m02 pytest 02-llm-fundamentals; Remove-Item Env:WB_REF
```

Không test nào gọi model thật.
