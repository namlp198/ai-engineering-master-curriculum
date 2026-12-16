# implementations/ — mã nền cho lab M01

| Thư mục | Cho sẵn | Bạn viết |
|---|---|---|
| `lab-01-01/` | `test_lr.py` | `lr.py` **[I]** |
| `lab-01-02/` | `test_autograd.py` | `autograd.py` **[I]** |
| `lab-01-03/` | `sim_logs.py`, `test_metrics.py` | `metrics.py`, phân tích |
| `lab-01-04/` | `leaky_pipeline.py`, `test_leakage.py` | `clean_pipeline.py` |
| `reference/` | Lời giải tham khảo — **chỉ xem sau khi tự làm** | — |

```bash
uv run pytest 01-ml-fundamentals                  # test mã bạn viết
WB_REF=1 uv run pytest 01-ml-fundamentals         # lời giải tham khảo
```

PowerShell: `$env:WB_REF=1; uv run pytest 01-ml-fundamentals; Remove-Item Env:WB_REF`
