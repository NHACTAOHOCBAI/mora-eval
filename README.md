# Mora RAG benchmark

Bộ benchmark phục vụ báo cáo hội đồng là `datasets/golden_defense_v1.jsonl` (45 câu test, 15 câu dev, ba PDF gốc). Bộ generalization v1 gồm 16 câu trên bốn PDF mới. Các bộ cũ và lịch sử chạy được lưu ở `D:\Desktop\mora-benchmark-archive-20261219`.

## Benchmark phục vụ hội đồng

Chạy từ workspace bằng các lệnh sau, sau khi cấu hình AI capture theo Space trong `eval/results/prepared-defense-v1.json`.

```powershell
$corpus = 'eval/datasets/corpus_smoke_v1.json'
$prepared = 'eval/results/prepared-defense-v1.json'
$dataset = 'eval/datasets/golden_defense_v1.jsonl'
.\eval\.venv\Scripts\python.exe eval/run_benchmark.py --corpus $corpus --prepared $prepared validate --dataset $dataset --split test
.\eval\.venv\Scripts\python.exe eval/run_benchmark.py --corpus $corpus --prepared $prepared run --dataset $dataset --split test
```

Chỉ chạy `prepare --dataset $dataset --split test` với cùng tham số `--corpus` và `--prepared` khi cần tạo chỉ mục mới. Chấm RAGAS theo ID lượt chạy thực tế như hướng dẫn dưới đây. Bộ defense giữ nguyên nhãn lịch sử và đã được dùng trong quá trình phát triển. Kết quả generalization là phép đo riêng trên tài liệu mới.

## Chạy từ thư mục gốc workspace

```powershell
.\eval\.venv\Scripts\python.exe eval/run_benchmark.py validate --split test
.\eval\.venv\Scripts\python.exe eval/run_benchmark.py prepare --split test
```

Cần backend, AI service, PostgreSQL và Qdrant đang hoạt động, các model đọc PDF, embedding, chat được cấu hình. Thiết lập `MORA_EVAL_TOKEN` và `OPENAI_API_KEY` trong terminal chạy benchmark. Giữ bí mật các giá trị này.

Sau khi tài liệu READY, cấu hình terminal AI trước khi khởi động Uvicorn từ `mora-ai`.

```powershell
$env:EVAL_SPACE_ID = [string]((Get-Content ..\eval\results\prepared-generalization-v1.json -Raw | ConvertFrom-Json).spaceId)
$env:EVAL_CAPTURE_DIR = 'D:\Desktop\mora\eval\captures'
$env:RETRIEVAL_ENABLED = 'true'
.\venv\Scripts\uvicorn.exe app.main:app --host 0.0.0.0 --port 8000
```

Quay về terminal workspace để chạy và chấm RAGAS. Runner xóa hội thoại trong Space benchmark riêng trước mỗi câu hỏi.

```powershell
.\eval\.venv\Scripts\python.exe eval/run_benchmark.py run --split test
.\eval\.venv\Scripts\python.exe eval/run_benchmark.py ragas eval/results/0062
```

Dùng ID thực tế mà runner in ra. `prepare --resume` tiếp tục chờ tài liệu, `prepare --retry-failed` tải lại tài liệu lỗi. Chạy `--help` để xem các tùy chọn `--corpus`, `--prepared`, `--dataset` và các lệnh chấm lại.

Xem [hướng dẫn đọc báo cáo](BENCHMARK_GUIDE.md) và [kế hoạch cải tiến](BENCHMARK_IMPROVEMENT_PLAN.md).
