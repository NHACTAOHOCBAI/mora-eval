# Hướng dẫn chạy smoke benchmark Mora

Nếu mới làm quen với benchmark, xem [hướng dẫn cho người mới](BENCHMARK_GUIDE.md) để hiểu vai trò của từng file và cách đọc kết quả của một lượt chạy thực tế.

Bộ smoke test gửi **5 câu hỏi mới, mỗi câu một lần** qua API chat của Spring. Runner kiểm tra phản hồi HTTP, trang trích dẫn, thời gian phản hồi và khả năng ghép từng lượt với trace Phoenix. Judge OpenAI tự chấm từng ý bắt buộc.

| Case | Tài liệu | Trang PDF kỳ vọng |
| --- | --- | --- |
| `os-io-01`, `os-interrupt-01` | `doc_slide.pdf` | 15, 19 |
| `rdt-timeout-01` | `doc_table.pdf` | 4 |
| `tech-size-01`, `tech-material-01` | `doc_tech.pdf` | 4, 7 |

[Năm câu hỏi và đáp án chuẩn](datasets/golden_smoke_v1.jsonl) · [Manifest ba PDF gốc](datasets/corpus_smoke_v1.json)

## 1. Chuẩn bị môi trường local

Chạy các lệnh từ thư mục gốc workspace Mora trên PowerShell, với các thư mục `eval` và `mora-ai` nằm cạnh nhau. Đặt ba PDF gốc trong thư mục `mora-data` cùng cấp theo đường dẫn và SHA-256 trong [manifest](datasets/corpus_smoke_v1.json); các PDF không được bao gồm trong repo này. Khởi động PostgreSQL, Qdrant, Spring và FastAPI theo cấu hình local của dự án. Backend cần kết nối kho tệp dùng cho môi trường thử nghiệm. AI cần có cấu hình model trong trang Admin, gồm model đọc PDF, embedding và chat. Backend và AI dùng cùng `AI_SERVICE_INTERNAL_KEY`.

```powershell
cd D:\Desktop\mora
docker compose -f eval/compose.phoenix.yml up -d
python eval/run_benchmark.py validate
.\mora-ai\venv\Scripts\python.exe -m pip install -r mora-ai/requirements-eval.txt
```

- Phoenix mở tại `http://127.0.0.1:6006`.
- `validate` kiểm tra SHA-256 của ba PDF và các tham chiếu trang trong dataset. Lệnh chạy được khi chưa đăng nhập Mora.
- Runner mặc định kết nối backend tại `http://127.0.0.1:8080`. Nếu backend local dùng cổng khác, đặt `--backend` trước lệnh con, ví dụ `python eval/run_benchmark.py --backend http://127.0.0.1:8081 prepare`. Dùng cùng URL khi chạy các lệnh sau.

## 2. Tạo Space và chờ PDF sẵn sàng

Đăng nhập Mora local bằng tài khoản có quyền tạo Space và upload PDF. Mở DevTools → **Network**, chọn một request gửi đến backend Mora và lấy phần giá trị sau `Bearer` trong header `Authorization`. Nhập giá trị đó vào PowerShell dành cho runner:

```powershell
$evalToken = Read-Host 'Nhập access token Mora local' -AsSecureString
$env:MORA_EVAL_TOKEN = [System.Net.NetworkCredential]::new('', $evalToken).Password
Remove-Variable evalToken
python eval/run_benchmark.py prepare
```

`prepare` tạo một Space benchmark riêng, tải cả ba PDF gốc qua API upload thật và chờ tài liệu chuyển sang `READY`. Runner lưu Space ID, ID từng tài liệu và hash corpus trong `eval/results/prepared.json`. Hãy giữ file này để dùng lại Space. Một lần chạy lại `prepare` sẽ tạo Space mới và xử lý lại toàn bộ 103 trang.

| Trạng thái | Ý nghĩa |
| --- | --- |
| `UPLOADING` | Backend đang lưu tệp. |
| `PARSING` | AI đang đọc các trang PDF. Tài liệu dài có thể mất vài phút. |
| `INDEXING` | Hệ thống đang lập chỉ mục nội dung đã đọc. |
| `READY` | Tài liệu có thể dùng để hỏi đáp. |
| `FAILED` | Quá trình xử lý tài liệu đã lỗi. Xem log AI và backend theo tên tệp hoặc ID. |

Tiếp tục chờ nếu terminal bị đóng, đang chạy dở hoặc hết thời gian chờ của runner:

```powershell
python eval/run_benchmark.py prepare --resume
```

Upload lại riêng các PDF đã `FAILED` trong Space đã lưu:

```powershell
python eval/run_benchmark.py prepare --retry-failed
```

Lệnh retry cập nhật ID mới trong manifest. Các bản ghi lỗi cũ được loại khỏi tập tài liệu dùng để chạy benchmark. Nếu file dài vẫn đang xử lý khi runner chạm giới hạn chờ mặc định 1.200 giây, dùng `prepare --resume --timeout 1800` để chờ thêm. Timeout của runner và timeout đọc PDF là hai cấu hình riêng.

## 3. Bật capture của AI cho Space vừa tạo

Sau khi runner báo `Corpus ready`, mở terminal của **AI service local**, dừng Uvicorn bằng `Ctrl+C` rồi chạy các lệnh dưới đây. Lệnh lấy Space ID từ `prepared.json`. Giữ terminal này mở trong lúc chạy benchmark.

```powershell
cd D:\Desktop\mora
$env:EVAL_SPACE_ID = [string]((Get-Content eval/results/prepared.json -Raw | ConvertFrom-Json).spaceId)
$env:EVAL_CAPTURE_DIR = Join-Path (Get-Location) 'eval/captures'
$env:EVAL_OTLP_ENDPOINT = 'http://127.0.0.1:6006/v1/traces'
$env:RETRIEVAL_ENABLED = 'true'
cd mora-ai
.\venv\Scripts\python.exe -m uvicorn app.main:app --port 8000
```

AI chỉ ghi capture cho Space được cấu hình. `EVAL_CAPTURE_DIR` phải trỏ đến thư mục mà runner có thể đọc. Nếu chọn thư mục khác, truyền đường dẫn đó cho runner bằng `run --captures <đường-dẫn>`.

## 4. Chạy năm câu và đọc kết quả

Quay lại terminal PowerShell ở thư mục gốc có `MORA_EVAL_TOKEN`:

```powershell
$judgeKey = Read-Host 'Nhập OpenAI API key' -AsSecureString
$env:OPENAI_API_KEY = [System.Net.NetworkCredential]::new('', $judgeKey).Password
Remove-Variable judgeKey
python eval/run_benchmark.py run
```

Runner xác minh ba PDF đang `READY`, xóa lịch sử trong **Space benchmark đã lưu** rồi gửi năm câu tuần tự với `requestId` mới. Mỗi lần chạy tạo một thư mục `eval/results/<run-id>/` riêng. Nếu request hoặc trace gặp lỗi, runner vẫn lưu báo cáo từng câu và thoát với mã 1.

| File | Nội dung |
| --- | --- |
| `report.json` | Kết quả smoke, số lượt ghép trace, số câu trích dẫn đúng và điểm đủ ý tự động. |
| `samples.jsonl` | Câu hỏi, câu trả lời, trang kỳ vọng, citations, trạng thái HTTP, `latencyMs`, `requestId` và `traceId` của từng lượt. |
| `captures/<caseId>.json` | Bản sao capture trong thư mục lượt chạy, gồm số lần tổng hợp và nguồn đưa vào bước tổng hợp. `captureFile` trong mẫu tương đối với thư mục lượt chạy. AI ghi bản gốc vào `eval/captures/<requestId>.json`. |

Trong Phoenix, mở trace theo `traceId` trong mẫu. Mở rộng `retrieval → evidence_round → evidence_task` để xem các trang qua từng bước tìm kiếm hoặc đọc. So sánh `output_pages` của bước tìm kiếm, `kept_pages` của tác vụ, `source_pages` của lần tổng hợp và `citation_pages` ở `finalize` để xác định trang bị loại ở đâu. Thuộc tính `mora.outcome` cho biết kết quả nghiệp vụ, kể cả khi request thành công nhưng thiếu căn cứ.

Span gọi model ghi token khi có usage và `mora.estimated_cost_vnd` theo bảng giá Mora. Capture lưu các trường tương ứng trong `steps`. Sau khi cập nhật mã ghi trace, cần khởi động lại FastAPI rồi chạy một lượt mới để xem các span bổ sung.

- **`smokePassed: true`** nghĩa là cả năm request trả HTTP 200 và ghép được với trace. Một câu báo thiếu căn cứ vẫn có thể đạt smoke.
- **`correctCitationCases`** đếm các câu có câu trả lời và tập cặp **tài liệu–trang** khớp chính xác với đáp án. Có thêm trang ngoài tập chuẩn sẽ trượt chỉ số này.
- **`correctAnswerAndCitationCases`** đếm câu đạt cả phần đúng ý do judge chấm và phần đúng nguồn do runner kiểm tra. Trường này là `null` khi vẫn còn câu chưa có kết quả chấm.

Để xem vì sao một câu chậm hoặc thiếu căn cứ, mở project `mora-smoke` trong Phoenix và đối chiếu `traceId` hoặc thuộc tính span `mora.request_id` với dòng tương ứng trong `samples.jsonl`.

## 5. Chấm tự động và chấm lại

`run` tự chấm từng `expected.required_points` bằng OpenAI. Judge mặc định là `gpt-4o-mini`. Dùng `--judge-model MODEL` để chọn model khác. Judge nhận câu hỏi, câu trả lời, đáp án tham chiếu và các ý bắt buộc. Bước này có thể phát sinh chi phí API.

Xem `judge.points` trong `samples.jsonl` để đọc điểm và lý do từng ý. Câu báo thiếu căn cứ tính là trượt. Lỗi judge được ghi trong `judgeErrors`, giữ điểm câu ở `null` và làm runner thoát với mã 1.

Để chấm lại từ kết quả đã lưu, thay `RUN_ID` bằng tên thư mục của lượt chạy:

```powershell
$runDir = 'eval/results/RUN_ID'
python eval/run_benchmark.py judge $runDir
```

Lệnh cập nhật `samples.jsonl` và `report.json` của lượt đó.

## Xử lý lỗi thường gặp

| Dấu hiệu | Cách kiểm tra |
| --- | --- |
| HTTP 401 khi chạy runner | Lấy access token mới từ tài khoản Mora local và kiểm tra backend URL. |
| `PDF processing failed` | Xem log parser theo file. Dùng `prepare --retry-failed` sau khi xử lý nguyên nhân. |
| `Space document IDs differ from the prepared corpus` | Kiểm tra danh sách tài liệu trong Space và `prepared.json`. Runner yêu cầu đủ các ID đang dùng và chỉ chấp nhận bản ghi lỗi cũ đã được ghi nhận trong manifest. |
| `capture_missing` | Kiểm tra AI đã restart với đúng `EVAL_SPACE_ID`, `EVAL_CAPTURE_DIR` và khóa nội bộ có khớp backend. |
| `trace_id_missing` | Kiểm tra `requirements-eval.txt` đã được cài vào đúng venv của AI và `EVAL_OTLP_ENDPOINT` đã được đặt. |
| `phoenix_trace_missing` | Kiểm tra Phoenix đang chạy, URL ingest kết thúc bằng `/v1/traces` và URL runner trỏ tới cùng Phoenix. Có thể tăng thời gian chờ bằng `run --trace-timeout 30`. |

Parser hiện mặc định **45 giây mỗi lần gọi OpenAI**, **1.200 giây cho toàn PDF** và Spring chờ tối đa **1.260 giây** cho `/api/parse`. Khi chỉnh cấu hình, giữ `AI_PDF_PARSE_READ_TIMEOUT_SECONDS` lớn hơn `PDF_PARSE_TIMEOUT_SECONDS` để Spring có thời gian nhận kết quả cuối.

## 6. Chấm điểm với Ragas

Cài dependency trong môi trường Python riêng cho benchmark. Đặt `OPENAI_API_KEY` trong terminal và thay `RUN_ID` bằng mã lượt chạy cần chấm. Nếu đã có `eval/.venv`, bỏ qua lệnh tạo môi trường.

```powershell
python -m venv eval/.venv
.\eval\.venv\Scripts\python.exe -m pip install -r eval/requirements-ragas.txt
.\eval\.venv\Scripts\python.exe eval/run_benchmark.py ragas eval/results/RUN_ID --judge-model gpt-4o-mini
```

Lệnh đọc capture của từng lượt và gửi câu hỏi, câu trả lời cùng context tới OpenAI để chấm, có thể phát sinh chi phí. Chỉ dùng tài liệu được phép gửi cho nhà cung cấp. `ragas_samples.jsonl` lưu điểm và trạng thái từng metric theo câu. `ragas_report.json` tổng hợp Faithfulness, Answer Relevancy, Context Precision và Context Recall. Hai chỉ số Context dùng `reference_answer` có trong bộ câu hỏi chuẩn.

Kiểm tra `scored`, `skipped` và `errors` trước khi so điểm trung bình. Runner bỏ qua câu không có câu trả lời hoặc có context rỗng. Capture bị thiếu hoặc không khớp sẽ được ghi là lỗi. Điểm Ragas nên được đọc cùng điểm đủ ý tự động và tỷ lệ trích dẫn khớp. Dùng bộ smoke năm câu để phát hiện lỗi nhanh.

Các lượt benchmark tạo trước khi bổ sung `spaceId` trong `samples.jsonl` không đủ dữ liệu để xác minh capture; hãy chạy benchmark lại trước khi chấm Ragas. Kiểm thử runner không cần API key bằng `python -m unittest discover -s eval/tests -v`.
