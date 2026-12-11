# Hướng dẫn chạy smoke benchmark Mora

Bộ smoke test gửi **5 câu hỏi mới, mỗi câu một lần** qua API chat của Spring. Runner kiểm tra phản hồi HTTP, trang trích dẫn, thời gian phản hồi và khả năng ghép từng lượt với trace Phoenix. Phần đúng ý được chấm tay theo đáp án chuẩn.

| Case | Tài liệu | Trang PDF kỳ vọng |
| --- | --- | --- |
| `os-io-01`, `os-interrupt-01` | `doc_slide.pdf` | 15, 19 |
| `rdt-timeout-01` | `doc_table.pdf` | 4 |
| `tech-size-01`, `tech-material-01` | `doc_tech.pdf` | 4, 7 |

[Ba câu hỏi và đáp án chuẩn](datasets/golden_smoke_v1.jsonl) · [Manifest ba PDF gốc](datasets/corpus_smoke_v1.json)

## 1. Chuẩn bị môi trường local

Chạy các lệnh từ thư mục gốc workspace Mora trên PowerShell, với các thư mục `mora-eval` và `mora-ai` nằm cạnh nhau. Đặt ba PDF gốc trong thư mục `mora-data` cùng cấp theo đường dẫn và SHA-256 trong [manifest](datasets/corpus_smoke_v1.json); các PDF không được bao gồm trong repo này. Khởi động PostgreSQL, Qdrant, Spring và FastAPI theo cấu hình local của dự án. Backend cần kết nối kho tệp dùng cho môi trường thử nghiệm. AI cần có cấu hình model trong trang Admin, gồm model đọc PDF, embedding và chat. Backend và AI dùng cùng `AI_SERVICE_INTERNAL_KEY`.

```powershell
cd D:\Desktop\mora
docker compose -f mora-eval/compose.phoenix.yml up -d
python mora-eval/run_benchmark.py validate
.\mora-ai\venv\Scripts\python.exe -m pip install -r mora-ai/requirements-eval.txt
```

- Phoenix mở tại `http://127.0.0.1:6006`.
- `validate` kiểm tra SHA-256 của ba PDF và các tham chiếu trang trong dataset. Lệnh chạy được khi chưa đăng nhập Mora.
- Runner mặc định kết nối backend tại `http://127.0.0.1:8080`. Nếu backend local dùng cổng khác, đặt `--backend` trước lệnh con, ví dụ `python mora-eval/run_benchmark.py --backend http://127.0.0.1:8081 prepare`. Dùng cùng URL khi chạy các lệnh sau.

## 2. Tạo Space và chờ PDF sẵn sàng

Đăng nhập Mora local bằng tài khoản có quyền tạo Space và upload PDF. Mở DevTools → **Network**, chọn một request gửi đến backend Mora và lấy phần giá trị sau `Bearer` trong header `Authorization`. Nhập giá trị đó vào PowerShell dành cho runner:

```powershell
$evalToken = Read-Host 'Nhập access token Mora local' -AsSecureString
$env:MORA_EVAL_TOKEN = [System.Net.NetworkCredential]::new('', $evalToken).Password
Remove-Variable evalToken
python mora-eval/run_benchmark.py prepare
```

`prepare` tạo một Space benchmark riêng, tải cả ba PDF gốc qua API upload thật và chờ tài liệu chuyển sang `READY`. Runner lưu Space ID, ID từng tài liệu và hash corpus trong `mora-eval/results/prepared.json`. Hãy giữ file này để dùng lại Space. Một lần chạy lại `prepare` sẽ tạo Space mới và xử lý lại toàn bộ 103 trang.

| Trạng thái | Ý nghĩa |
| --- | --- |
| `UPLOADING` | Backend đang lưu tệp. |
| `PARSING` | AI đang đọc các trang PDF. Tài liệu dài có thể mất vài phút. |
| `INDEXING` | Hệ thống đang lập chỉ mục nội dung đã đọc. |
| `READY` | Tài liệu có thể dùng để hỏi đáp. |
| `FAILED` | Quá trình xử lý tài liệu đã lỗi. Xem log AI và backend theo tên tệp hoặc ID. |

Tiếp tục chờ nếu terminal bị đóng, đang chạy dở hoặc hết thời gian chờ của runner:

```powershell
python mora-eval/run_benchmark.py prepare --resume
```

Upload lại riêng các PDF đã `FAILED` trong Space đã lưu:

```powershell
python mora-eval/run_benchmark.py prepare --retry-failed
```

Lệnh retry cập nhật ID mới trong manifest. Các bản ghi lỗi cũ được loại khỏi tập tài liệu dùng để chạy benchmark. Nếu file dài vẫn đang xử lý khi runner chạm giới hạn chờ mặc định 1.200 giây, dùng `prepare --resume --timeout 1800` để chờ thêm. Timeout của runner và timeout đọc PDF là hai cấu hình riêng.

## 3. Bật capture của AI cho Space vừa tạo

Sau khi runner báo `Corpus ready`, ghi lại `EVAL_SPACE_ID`. Trong terminal của **AI service local**, dừng Uvicorn bằng `Ctrl+C`, đặt các biến dưới đây và khởi động lại. Thay `13` bằng Space ID thực tế. Giữ terminal này mở trong lúc chạy benchmark.

```powershell
cd D:\Desktop\mora
$env:EVAL_SPACE_ID = '13'
$env:EVAL_CAPTURE_DIR = Join-Path (Get-Location) 'mora-eval/captures'
$env:EVAL_OTLP_ENDPOINT = 'http://127.0.0.1:6006/v1/traces'
$env:RETRIEVAL_ENABLED = 'true'
cd mora-ai
.\venv\Scripts\python.exe -m uvicorn app.main:app --port 8000
```

AI chỉ ghi capture cho Space được cấu hình. `EVAL_CAPTURE_DIR` phải trỏ đến thư mục mà runner có thể đọc. Nếu chọn thư mục khác, truyền đường dẫn đó cho runner bằng `run --captures <đường-dẫn>`.

## 4. Chạy ba câu và đọc kết quả

Quay lại terminal PowerShell ở thư mục gốc có `MORA_EVAL_TOKEN`:

```powershell
python mora-eval/run_benchmark.py run
```

Runner xác minh ba PDF đang `READY`, xóa lịch sử trong **Space benchmark đã lưu** rồi gửi ba câu tuần tự với `requestId` mới. Mỗi lần chạy tạo một thư mục `mora-eval/results/<run-id>/` riêng. Nếu request hoặc trace gặp lỗi, runner vẫn lưu báo cáo từng câu và thoát với mã 1.

| File | Nội dung |
| --- | --- |
| `report.json` | Kết quả smoke, số lượt ghép trace, số câu trích dẫn đúng và điểm sau khi chấm tay. |
| `samples.jsonl` | Câu hỏi, câu trả lời, trang kỳ vọng, citations, trạng thái HTTP, `latencyMs`, `requestId` và `traceId` của từng lượt. |
| `mora-eval/captures/<requestId>.json` | Kết quả của pipeline, số lần tổng hợp và nguồn thực sự đưa vào bước tổng hợp. File nằm ngoài thư mục kết quả theo lượt chạy. |

- **`smokePassed: true`** nghĩa là cả năm request trả HTTP 200 và ghép được với trace. Một câu báo thiếu căn cứ vẫn có thể đạt smoke.
- **`correctCitationCases`** đếm các câu có câu trả lời và tập cặp **tài liệu–trang** khớp chính xác với đáp án. Có thêm trang ngoài tập chuẩn sẽ trượt chỉ số này.
- **`correctAnswerAndCitationCases`** đếm câu đạt cả phần đúng ý do người chấm và phần đúng nguồn do runner kiểm tra. Trường này là `null` trước khi chấm tay.

Để xem vì sao một câu chậm hoặc thiếu căn cứ, mở project `mora-smoke` trong Phoenix và đối chiếu `traceId` hoặc thuộc tính span `mora.request_id` với dòng tương ứng trong `samples.jsonl`.

## 5. Chấm tay và lưu điểm

Đọc `answer` của mỗi dòng trong `samples.jsonl` và đối chiếu với `expected.required_points`. Đánh `true` khi câu trả lời đủ các ý bắt buộc, `false` khi thiếu ý hoặc trả lời sai. Runner chấm trích dẫn riêng.

Tạo `grades.json` trong thư mục của lượt chạy, ví dụ:

```json
{
  "slide-01": true,
  "table-01": true,
  "tech-01": false
}
```

Thay `RUN_ID` bằng tên thư mục runner in ra rồi chạy:

```powershell
$runDir = 'mora-eval/results/RUN_ID'
python mora-eval/run_benchmark.py grade $runDir "$runDir/grades.json"
```

Lệnh cập nhật `samples.jsonl` và `report.json` của lượt chạy. Giữ thư mục kết quả nếu muốn so sánh các lần chạy. Git bỏ qua capture và kết quả vì chúng có thể chứa văn bản trích xuất từ tài liệu.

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

## 6. Chấm Faithfulness với Ragas

Cài dependency trong môi trường Python riêng cho benchmark, đặt `OPENAI_API_KEY`, sau đó chạy:

```powershell
python -m pip install -r mora-eval/requirements-ragas.txt
python mora-eval/run_benchmark.py ragas mora-eval/results/RUN_ID --judge-model gpt-4o-mini
```

Lệnh đọc capture của từng lượt và gửi câu hỏi, câu trả lời cùng context tới OpenAI để chấm; việc này phát sinh chi phí. Chỉ dùng tài liệu được phép gửi cho nhà cung cấp. `ragas_samples.jsonl` chứa điểm/trạng thái từng metric theo câu; `ragas_report.json` tổng hợp Faithfulness, Answer Relevancy, Context Precision và Context Recall. Context Precision/Recall dùng `reference_answer` có trong golden set. Câu không có đáp án hoặc context được bỏ qua; lỗi được ghi riêng theo metric. Điểm không thay thế chấm đúng ý hoặc kiểm tra citation. Năm câu smoke chưa đủ để kết luận chất lượng hệ thống.

Các lượt benchmark tạo trước khi bổ sung `spaceId` trong `samples.jsonl` không đủ dữ liệu để xác minh capture; hãy chạy benchmark lại trước khi chấm Ragas. Kiểm thử runner không cần API key bằng `python -m unittest discover -s mora-eval/tests -v`.
