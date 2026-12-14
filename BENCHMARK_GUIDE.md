# Benchmark Mora cho người mới

Benchmark này gửi 5 câu hỏi có đáp án chuẩn đến Mora qua API chat. Mỗi câu là một **case**, gồm câu hỏi, các ý bắt buộc và trang PDF dùng làm căn cứ. Runner ghi lại câu trả lời và tìm trace tương ứng trong Phoenix. Trace cho biết các bước xử lý một request, giúp điều tra khi câu trả lời chậm hoặc thiếu căn cứ.

Khi đọc kết quả, hãy kiểm tra lần lượt hệ thống có trả lời được không, câu trả lời có đủ ý không, và trích dẫn có khớp trang chuẩn không. Smoke test kiểm tra HTTP và trace. Judge OpenAI tự kiểm tra đủ ý. Runner kiểm tra trích dẫn, còn Ragas chấm chất lượng câu trả lời và ngữ cảnh.

## Các file dùng để chạy

| File | Dùng khi nào |
| --- | --- |
| [`datasets/corpus_smoke_v1.json`](datasets/corpus_smoke_v1.json) | Xem danh sách ba PDF trong `mora-data/`, đường dẫn, số trang và SHA-256. Runner dùng mã băm này để xác nhận đúng bản PDF. |
| [`datasets/golden_smoke_v1.jsonl`](datasets/golden_smoke_v1.jsonl) | Xem câu hỏi, ý bắt buộc, đáp án tham chiếu và trang kỳ vọng. Mỗi dòng là một case. Khi thay câu hỏi hoặc đáp án chuẩn, ghi lại phiên bản dataset để so sánh đúng. |
| [`run_benchmark.py`](run_benchmark.py) | Chạy các lệnh từ kiểm tra dữ liệu đến chấm điểm. Mở mã khi cần kiểm tra chính xác một điều kiện chấm hoặc một trạng thái lỗi. |
| [`compose.phoenix.yml`](compose.phoenix.yml) | Khởi động Phoenix local để nhận và xem trace. |
| [`requirements-ragas.txt`](requirements-ragas.txt) | Cài thư viện để chạy lệnh `ragas`. File này ghi phiên bản Ragas dùng cho dự án. |
| [`tests/test_ragas.py`](tests/test_ragas.py) | Kiểm thử logic xử lý điểm và lỗi khi sửa runner. Chạy `python -m unittest discover -s eval/tests -v` từ thư mục gốc. Unit test này chạy được khi chưa đặt API key. |
| [`README.md`](README.md) | Tra cách thiết lập dịch vụ, xử lý lỗi và khôi phục bước chuẩn bị. Các lệnh trong hướng dẫn này dùng tên thư mục `eval` của workspace hiện tại. |

## Chạy lần đầu trên PowerShell

Chạy các lệnh dưới đây từ thư mục gốc Mora. Đặt ba PDF gốc vào `mora-data/`. Khởi động PostgreSQL, Qdrant và backend Spring theo cấu hình local. FastAPI cũng cần chạy để xử lý PDF ở bước chuẩn bị. Xem [phần thiết lập local](README.md#1-chuẩn-bị-môi-trường-local) để cấu hình model, kho tệp và khóa nội bộ giữa backend với AI.

```powershell
cd D:\Desktop\mora
python eval/run_benchmark.py validate
docker compose -f eval/compose.phoenix.yml up -d
.\mora-ai\venv\Scripts\python.exe -m pip install -r mora-ai/requirements-eval.txt
```

### Chuẩn bị Space benchmark

Lấy access token của tài khoản Mora local có quyền tạo Space và tải PDF. Có thể lấy phần sau `Bearer` từ header `Authorization` của một request local trong DevTools. Nhập token vào terminal chạy runner và giữ token ngoài mã nguồn.

```powershell
$evalToken = Read-Host 'Nhập access token Mora local' -AsSecureString
$env:MORA_EVAL_TOKEN = [System.Net.NetworkCredential]::new('', $evalToken).Password
Remove-Variable evalToken
python eval/run_benchmark.py prepare
```

`prepare` tạo Space riêng, tải PDF và chờ đến khi chúng ở trạng thái `READY`. Giữ `eval/results/prepared.json` để tái sử dụng Space và các PDF đã lập chỉ mục. Nếu runner dừng lúc đang chờ, dùng `prepare --resume`. Nếu PDF đã báo `FAILED`, sửa nguyên nhân rồi dùng `prepare --retry-failed` để tải lại riêng các PDF lỗi.

### Bật capture và chạy

AI tính đường dẫn capture tương đối từ thư mục gốc chứa cả `eval` và `mora-ai`. Nếu đã đổi vị trí dự án, sửa dòng `Set-Location` đầu tiên. Trong terminal của AI, dừng tiến trình FastAPI đang chạy. Từ thư mục gốc, đặt các biến sau rồi khởi động lại AI trong cùng terminal. Biến `EVAL_SPACE_ID` lấy từ file vừa tạo.

```powershell
Set-Location 'D:\Desktop\mora'
$env:EVAL_SPACE_ID = [string]((Get-Content eval/results/prepared.json -Raw | ConvertFrom-Json).spaceId)
$env:EVAL_CAPTURE_DIR = 'eval/captures'
$env:EVAL_OTLP_ENDPOINT = 'http://127.0.0.1:6006/v1/traces'
$env:RETRIEVAL_ENABLED = 'true'
Set-Location mora-ai
.\venv\Scripts\python.exe -m uvicorn app.main:app --port 8000
```

Quay lại terminal runner có `MORA_EVAL_TOKEN`. Runner mặc định gọi Spring ở cổng 8080. Nếu dùng cổng khác, đặt `--backend <URL>` trước lệnh con trong cả bước `prepare` và `run`.

```powershell
$judgeKey = Read-Host 'Nhập OpenAI API key' -AsSecureString
$env:OPENAI_API_KEY = [System.Net.NetworkCredential]::new('', $judgeKey).Password
Remove-Variable judgeKey
python eval/run_benchmark.py run
```

Mỗi lượt chạy tạo thư mục riêng ở `eval/results/<run-id>/` (ví dụ `0001`, `0002`, …, số lớn nhất là lượt bắt đầu gần nhất) và in đường dẫn báo cáo. **Lệnh `run` xóa lịch sử chat trong Space lưu ở `prepared.json` trước khi gửi các câu hỏi.** Dùng Space benchmark riêng.

### Chấm tự động và chạy Ragas

`run` tự chấm từng `expected.required_points` bằng OpenAI. Judge mặc định là `gpt-4o-mini`. Dùng `--judge-model MODEL` để chọn model khác. Judge nhận câu hỏi, câu trả lời, đáp án tham chiếu và các ý bắt buộc. Bước này có thể phát sinh chi phí API.

Xem `judge.points` trong `samples.jsonl` để đọc điểm và lý do từng ý. Câu báo thiếu căn cứ tính là trượt. Lỗi judge được ghi trong `judgeErrors`, giữ điểm câu ở `null` và làm runner thoát với mã 1.

Để chấm lại từ kết quả đã lưu, thay `RUN_ID` bằng tên thư mục của lượt chạy:

```powershell
$runDir = 'eval/results/RUN_ID'
python eval/run_benchmark.py judge $runDir
```

Lệnh cập nhật `samples.jsonl` và `report.json` của lượt đó.

Nếu cần điểm Ragas, dùng môi trường Python riêng. Sau khi đặt `OPENAI_API_KEY` trong terminal, chạy các lệnh sau từ thư mục gốc. Bỏ qua bước tạo venv nếu đã có `eval/.venv`.

```powershell
python -m venv eval/.venv
.\eval\.venv\Scripts\python.exe -m pip install -r eval/requirements-ragas.txt
.\eval\.venv\Scripts\python.exe eval/run_benchmark.py ragas $runDir --judge-model gpt-4o-mini
```

Ragas dùng câu hỏi, câu trả lời và context từ capture để chấm qua OpenAI. Bước này có thể phát sinh chi phí. Dùng tài liệu được phép gửi cho nhà cung cấp.

## Đọc kết quả theo thứ tự

| File sinh ra | Xem gì trong file |
| --- | --- |
| `results/prepared.json` | Space ID, ID tài liệu và hash corpus. Giữ file để chạy lại trên Space đã chuẩn bị. |
| `results/<run-id>/report.json` | Smoke pass, số trace khớp, số câu có trích dẫn đúng và điểm đủ ý. |
| `results/<run-id>/samples.jsonl` | Câu trả lời, trang kỳ vọng, citations, `sourcePages`, `latencyMs` và các ID để tra từng case. Đây là file dùng khi xem điểm từng ý. |
| `results/<run-id>/captures/<caseId>.json` | Dữ liệu pipeline của từng câu, dùng để xem ngữ cảnh tổng hợp và chấm lại Ragas. Tra file bằng `captureFile` trong mẫu. |
| `results/<run-id>/ragas_report.json` | Điểm trung bình, số case được chấm, bị bỏ qua và gặp lỗi. Đọc số mẫu trước khi diễn giải điểm. |
| `results/<run-id>/ragas_samples.jsonl` | Điểm và trạng thái theo từng case. Mở khi cần tìm câu kéo điểm trung bình xuống hoặc lý do một câu bị bỏ qua. |

Trong lượt `36d4c980e4974fe1bad3ebfc765a4f92`, smoke đạt và trace khớp **5/5**. Chỉ **3/5** case có `answerFound: true`. Chỉ số `correctCitationCases` là **0/5** vì ba câu có trả lời đều trích đúng trang chuẩn kèm thêm trang ngoài tập chuẩn. Runner yêu cầu tập cặp tài liệu–trang khớp chính xác. `correctAnswerAndCitationCases` vẫn là `null` vì đây là lượt cũ chưa có điểm đủ ý.

Ragas chỉ chấm ba câu có trả lời trong lượt này. Hai câu PEACH1602 bị bỏ qua với lý do `no_answer`.

| Chỉ số | Điểm | Cách đọc |
| --- | ---: | --- |
| Faithfulness | 0,845 | Mức độ các phát biểu trong câu trả lời được ngữ cảnh hỗ trợ. |
| Answer Relevancy | 0,348 | Mức độ câu trả lời bám câu hỏi theo cách Ragas chấm. Đối chiếu với câu trả lời thực tế và các ý bắt buộc. |
| Context Precision | 0,652 | Mức độ các đoạn liên quan được xếp trước trong ngữ cảnh truy xuất. |
| Context Recall | 1,000 | Mức độ ngữ cảnh bao phủ đáp án tham chiếu trên ba câu được chấm. |

Khi gặp câu báo thiếu căn cứ, so trang chuẩn với `sourcePages` rồi mở capture hoặc tra Phoenix bằng `traceId`. Lượt `eec4c881453a4209b04c812c187e29d7` cho hai ví dụ sau.

- **`tech-size-01`** cần trang PDF 5. Trang này vắng trong các trang được giữ ở bước truy xuất và tổng hợp. Kiểm tra ứng viên truy xuất và bước giữ trang chứa dòng dài áo yếm trước, cột L và dung sai **24 cm ±1 cm**.
- **`tech-material-01`** cần trang PDF 8. Bước tổng hợp có trang 9 về cân đối nguyên phụ liệu, còn trang 8 chứa đúng hai hàng định mức **0,53 m vải kaki trắng** và **74,0 m chỉ cotton trắng 60/3** vắng trong danh sách trang đã giữ.

### Xem đường đi của trang trong Phoenix

Khởi động lại AI sau khi cập nhật mã rồi chạy một lượt benchmark mới. Trong Phoenix, mở project `mora-smoke` và tìm trace bằng `traceId` trong `samples.jsonl`. Các trace cũ giữ dữ liệu đã ghi ở thời điểm chạy.

| Span | Xem gì |
| --- | --- |
| `chat` | Thời lượng toàn bộ xử lý ở AI và `mora.synthesis_attempts`, số lần đã gọi bước tổng hợp. |
| `retrieval` | Thời lượng tìm hoặc đọc căn cứ và `mora.retrieved_pages`, các trang do tác vụ tìm hoặc đọc trả về trước khi gộp vào ngữ cảnh. |
| `synthesis` | Thời lượng tạo câu trả lời, `mora.attempt` và `mora.source_pages`, các trang thực sự đưa vào lần gọi đó. |

Các trang có dạng `documentId:pageNumber`. Với `tech-material-01`, nếu trang 8 vắng ngay trong `retrieval`, kiểm tra dữ liệu tìm kiếm và đọc trang. Với `tech-size-01`, nếu trang 5 có trong `retrieval` nhưng vắng trong `synthesis`, kiểm tra cách chọn ngữ cảnh. Nếu trang 5 đã vào `synthesis`, mở capture để xem đoạn trích có đủ giá trị cỡ L và dung sai không. Các bước router và kiểm tra chất lượng vẫn thuộc thời lượng `chat`. Khi chưa bật Phoenix, có thể xem thời lượng và danh sách trang trong `steps` của capture.

## Thực hành tốt khi so sánh các lượt

- **Tạo một lượt gốc để đối chiếu.** Giữ cùng câu hỏi, PDF, cấu hình đánh giá và judge. So `datasetHash` và `corpusHash` trong báo cáo. Ghi lại phiên bản code, model và cấu hình retrieval, rồi đổi một yếu tố mỗi lần khi muốn xác định nguyên nhân.
- **Đọc cả số lượng lẫn điểm.** Báo cáo tỷ lệ có câu trả lời, số case Ragas thực sự chấm, số câu đủ ý, số câu khớp trích dẫn và độ trễ. Khi điểm trung bình đổi, so từng `caseId` và xem hai lượt có chấm cùng tập câu không.
- **Giữ cùng tiêu chí chấm.** Giữ phiên bản dataset và judge khi so sánh. Dùng 5 câu smoke để phát hiện hồi quy nhanh. Khi cần đánh giá chất lượng chung, bổ sung bộ câu hỏi đại diện cho nhiều dạng tài liệu và nhu cầu thực tế.
- **Giữ dữ liệu đủ để điều tra.** Lưu kết quả cùng capture tương ứng nếu còn cần đối chiếu hoặc chấm lại. Có thể dọn `__pycache__/` vì Python sẽ tạo lại. [`.gitignore`](.gitignore) đã bỏ qua cache, venv, capture và kết quả local.

## Vòng đời capture

AI ghi file tạm theo request ID trong `eval/captures/`. Sau khi lưu báo cáo, nếu lượt `run` thành công và Judge không gặp lỗi, runner tự dọn các file tạm của lượt đó. Mỗi file phải khớp với bản chính thức trong `results/<run-id>/captures/` về nội dung, request ID và Space ID. Runner giữ lại file nếu thiếu bản chính thức, trace chưa khớp hoặc nội dung khác nhau. Chấm lại RAGAS sử dụng bản chính thức.

## Tính lại benchmark từ capture đã lưu

Chạy từ thư mục gốc. Lệnh `copy-run` tạo thư mục số tiếp theo và tính lại thống kê offline. Hai lệnh cuối cần `OPENAI_API_KEY` và có tính phí. Nếu đã có bản sao, đặt `$runDir` trỏ tới bản sao đó rồi chạy hai lệnh cuối.

```powershell
$python = '.\eval\.venv\Scripts\python.exe'
$runDir = & $python eval/run_benchmark.py copy-run eval/results/27862c33e7234597a0c9dd905d2e6103
& $python eval/run_benchmark.py judge $runDir --judge-model gpt-4o-mini
& $python eval/run_benchmark.py ragas $runDir --judge-model gpt-4o-mini
```

- `copy-run` giữ điểm Judge cũ, sao chép capture và lưu `sourceRunId`. Với lượt cũ, chỉ lấy mapping tài liệu từ prepared.json khi Space và hash corpus khớp. Điểm RAGAS cần chấm lại.
- Trong `quality`, `byCategory` và `bySelectedDocument`, `pageHitRate` yêu cầu ít nhất một cặp tài liệu và trang đúng cho từng nhóm bằng chứng, loại ca chưa đo được trang. Từ P2.6, `answerRate`, `falseRefusalRate` và `unnecessaryClarificationRate` chia cho toàn bộ câu có đáp án, gồm cả ca chưa xác định. Câu có đáp án nhưng hệ thống hỏi lại được đếm là làm rõ không cần thiết theo nhãn benchmark. Mẫu số bằng 0 cho kết quả null.
- Xem `failureAnalysis.pipelineByStage` cho các lỗi phân loại được và `incorrectAnswersAfterQc` cho ca QC chấp nhận nhưng Judge bác. `ragas_report.json` ghi `eligible` là số câu có đáp án và `coverage` là tỷ lệ chấm được trên mẫu số đó cho từng metric.
- `failureAnalysis` nhóm các lần từ chối sai theo lý do finalize và bước thất bại. Đúng trang vẫn có thể sai đoạn. Xem lỗi thực thi, trace và `judgeErrors` riêng.
- Judge thử lại một lần khi đầu ra sai định dạng. Xem `judge.validationErrors` trong samples.jsonl. Nếu vẫn lỗi, `requiredPointsPass` là null.
- RAGAS chấm Context Precision và Recall khi có tham chiếu và context, kể cả khi Mora từ chối. Answer Relevancy cần câu trả lời, Faithfulness cần thêm context. Bỏ qua ca được thiết kế để thiếu căn cứ. Capture lỗi chỉ ảnh hưởng metric cần context. Một ca có lỗi được tính vào errors, nếu không có lỗi và có ít nhất một điểm thì tính vào scored, còn lại vào skipped.

Lệnh `ragas` chấm song song `answerRelevancy` và `answerRelevancyVi` khi có câu trả lời hợp lệ. Bản tiếng Việt thêm yêu cầu sinh câu hỏi bằng tiếng Việt, dùng cùng embedding và phát sinh thêm chi phí API. Mỗi bản mặc định sinh ba câu hỏi. Xem `relevancyConfig` trong `ragas_report.json` và `questions` (câu hỏi, noncommittal, cosine), `unique`, `allNoncommittal` trong `ragas_samples.jsonl`. Dùng điểm mặc định khi so với các lượt cũ. Chạy trên thư mục mới hoặc bản sao để giữ báo cáo gốc.

