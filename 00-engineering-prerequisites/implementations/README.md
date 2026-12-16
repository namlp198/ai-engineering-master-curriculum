# implementations/ — mã nền cho lab M00

| Thư mục | Cho sẵn | Bạn viết |
|---|---|---|
| `lab-00-01/` | `test_config_logging.py` | `wb_config.py`, `wb_logging.py` |
| `lab-00-02/` | `test_client.py` | `wb_client.py` |
| `lab-00-03/` | `fault_server.py`, `test_faults.py` | báo cáo BREAK |
| `reference/` | Lời giải tham khảo — **chỉ xem sau khi tự làm và đã có số đo** | — |

Chạy từ thư mục gốc repo:

```bash
uv run pytest                 # test mã bạn viết
WB_REF=1 uv run pytest        # kiểm tra môi trường bằng lời giải tham khảo
```

PowerShell: `$env:WB_REF=1; uv run pytest; Remove-Item Env:WB_REF`

`test_*.py` là đặc tả nghiệm thu: sửa code, không sửa test (trừ khi ghi rõ lý do trong báo cáo).
