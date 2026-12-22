# MoRA RAG benchmark

[Theo dõi tiến độ, nhật ký chạy và số liệu báo cáo](TRACKING.md)

MoRA có hai bộ eval. Dev dùng để phân tích lỗi và tinh chỉnh. Test dùng để đánh giá phiên bản đã chốt trên PDF chưa từng dùng để phát triển. Mỗi bộ có manifest, câu hỏi và Space riêng.

| Bộ | Manifest | Câu hỏi | Mapping tạo bởi `prepare` |
| --- | --- | --- | --- |
| Dev | `datasets/dev/corpus.json` | `datasets/dev/questions.jsonl` | `results/prepared-dev.json` |
| Test | `datasets/test/corpus.json` | `datasets/test/questions.jsonl` | `results/prepared-test.json` |

Dev có 35 câu trên ba PDF đã dùng trong quá trình phát triển. Test v1 có 70 câu trên sáu PDF tiếng Việt riêng trong `mora-data/test/`. Manifest test ghi URL nguồn, số trang và SHA-256 của từng PDF.

## Cơ cấu bộ test

| Nhóm | Dev | Test |
| --- | ---: | ---: |
| `direct` | 6 | 12 |
| `table` | 6 | 12 |
| `diagram` | 4 | 8 |
| `calculation` | 4 | 8 |
| `synthesis` | 5 | 10 |
| `insufficient_evidence` | 6 | 12 |
| `conversation` | 4 | 8 |

Chọn slide hoặc tài liệu có sơ đồ, tài liệu có bảng và văn bản kỹ thuật. Rải câu hỏi qua các PDF. So với corpus dev, kiểm tra cả PDF trùng khớp và các bản khác của cùng tài liệu.

1. Tạo `datasets/test/corpus.json` theo manifest dev. Đặt `version` là `test-v1`. Mỗi tài liệu có `key` riêng, đường dẫn tương đối tính từ manifest, số trang PDF và SHA-256.
2. Tạo `datasets/test/questions.jsonl` theo schema của bộ dev, mỗi dòng một ca và có `split` bằng `test`. Giữ rubric đủ cụ thể để chấm từng ý. Dùng số trang PDF bắt đầu từ 1. Với ca hội thoại, điền lịch sử đủ để giải tham chiếu.
3. Viết sáu ca test hỏi thông tin thiếu trong corpus và sáu ca hỏi thông tin có ở PDF ngoài phạm vi `selected_documents`. Ghi rõ giới hạn nguồn trong rubric. Rà tay đáp án và trang nguồn, sau đó khóa PDF, câu hỏi và rubric.

## Chạy benchmark

Chạy từ thư mục gốc workspace. Đặt `$moraEvalSplit` thành `dev` để tinh chỉnh hoặc `test` để đánh giá phiên bản đã chốt.

```powershell
$moraEvalSplit = 'dev'
.\eval\.venv\Scripts\python.exe eval/run_benchmark.py validate --split $moraEvalSplit
.\eval\.venv\Scripts\python.exe eval/run_benchmark.py prepare --split $moraEvalSplit
```

`prepare` cần backend, PostgreSQL, Qdrant, AI service với model đọc PDF, embedding và chat, cùng `MORA_EVAL_TOKEN`. Chỉ chạy `prepare` khi cần tạo Space hoặc lập chỉ mục lại. Dùng `prepare --split <split> --resume` để tiếp tục chờ hoặc `--retry-failed` để tải lại PDF lỗi.

Sau khi PDF ở trạng thái READY, cấu hình trace theo Space đã chuẩn bị rồi khởi động lại AI service với cùng cấu hình model. Khởi động Phoenix và dùng thư mục capture mà runner đọc.

```powershell
$env:EVAL_SPACE_ID = [string]((Get-Content "eval/results/prepared-$moraEvalSplit.json" -Raw | ConvertFrom-Json).spaceId)
$env:EVAL_CAPTURE_DIR = Join-Path (Get-Location) 'eval/captures'
$env:EVAL_OTLP_ENDPOINT = 'http://127.0.0.1:6006/v1/traces'
$env:RETRIEVAL_ENABLED = 'true'
```

Từ terminal chạy benchmark đã có `MORA_EVAL_TOKEN` và `OPENAI_API_KEY`, dùng ID runner in ra để chấm RAGAS. Runner xóa hội thoại trong Space benchmark trước mỗi ca.

```powershell
.\eval\.venv\Scripts\python.exe eval/run_benchmark.py run --split $moraEvalSplit
.\eval\.venv\Scripts\python.exe eval/run_benchmark.py ragas 'eval/results/<run-id>'
```

Đối chiếu số ca, số trace khớp, lỗi judge, split và hash đầu vào trong báo cáo. Để đo cải tiến, chạy baseline và bản mới trên cùng test với cùng cấu hình chấm. Runner vẫn hỗ trợ `--corpus`, `--prepared` trước lệnh con và `--dataset` sau lệnh con cho đầu vào tùy chỉnh.
