# Mora RAG benchmark

Bộ mặc định phục vụ báo cáo hội đồng là `datasets/golden_defense_v1.jsonl`, gồm 45 câu test và 15 câu dev trên ba PDF gốc. Manifest là `datasets/corpus_smoke_v1.json`. Bản CSV dùng để duyệt câu hỏi. Các báo cáo lịch sử vẫn nằm trong `results/`.

## Benchmark phục vụ hội đồng

Chạy từ thư mục gốc workspace để kiểm tra dữ liệu defense.

```powershell
.\eval\.venv\Scripts\python.exe eval/run_benchmark.py validate --split test
.\eval\.venv\Scripts\python.exe eval/run_benchmark.py validate --split dev
```

Bộ defense giữ nguyên nhãn lịch sử và đã được dùng trong quá trình phát triển. Dùng lại Space đã ghi trong `eval/results/prepared-defense-v1.json`. Chỉ chạy `prepare --split test` khi cần tạo chỉ mục mới.

Cần backend, AI service, PostgreSQL và Qdrant đang hoạt động, các model đọc PDF, embedding, chat được cấu hình. Thiết lập `MORA_EVAL_TOKEN` và `OPENAI_API_KEY` trong terminal chạy benchmark. Giữ bí mật các giá trị này.

Sau khi tài liệu READY, cấu hình terminal AI trước khi khởi động Uvicorn từ `mora-ai`.

```powershell
$env:EVAL_SPACE_ID = [string]((Get-Content ..\eval\results\prepared-defense-v1.json -Raw | ConvertFrom-Json).spaceId)
$env:EVAL_CAPTURE_DIR = 'D:\Desktop\mora\eval\captures'
$env:EVAL_OTLP_ENDPOINT = 'http://127.0.0.1:6006/v1/traces'
$env:RETRIEVAL_ENABLED = 'true'
.\venv\Scripts\uvicorn.exe app.main:app --host 0.0.0.0 --port 8000
```

Quay về terminal workspace để chạy và chấm RAGAS. Runner xóa hội thoại trong Space benchmark riêng trước mỗi câu hỏi.

```powershell
.\eval\.venv\Scripts\python.exe eval/run_benchmark.py run --split test
.\eval\.venv\Scripts\python.exe eval/run_benchmark.py ragas 'eval/results/<run-id>'
```

Dùng ID thực tế mà runner in ra. `prepare --resume` tiếp tục chờ tài liệu, `prepare --retry-failed` tải lại tài liệu lỗi. Chạy `--help` để xem các tùy chọn `--corpus`, `--prepared`, `--dataset` và các lệnh chấm lại.

Xem [hướng dẫn đọc báo cáo](BENCHMARK_GUIDE.md) và [kế hoạch cải tiến](BENCHMARK_IMPROVEMENT_PLAN.md).
