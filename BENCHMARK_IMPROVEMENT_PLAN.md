# Checklist khắc phục benchmark và pipeline RAG

**P0.1 đã hoàn thành. Tiếp theo là P0.2 — Sửa retrieval dữ liệu bảng.**

Dùng [báo cáo 0001](results/0001/report.json) và [điểm RAGAS 0001](results/0001/ragas_report.json) làm mốc so sánh. Đây là kết quả chấm lại 15 câu dev từ [lần chạy gốc](results/27862c33e7234597a0c9dd905d2e6103/report.json) trên cùng câu trả lời và capture. Pipeline chưa thay đổi.

Làm theo thứ tự dưới đây. Sau mỗi nhóm thay đổi, chạy lại cùng 15 câu dev theo [hướng dẫn benchmark](BENCHMARK_GUIDE.md), giữ nguyên corpus và các model. Ghi lại mã lần chạy và những case đổi kết quả. Chỉ đánh dấu hoàn tất khi đã kiểm tra trace và báo cáo.

## P0 — Xử lý trước

### 1. Sửa cách đo benchmark — Đã hoàn thành

- [x] Trong `run_benchmark.py`, tách điều kiện chấm từng metric. Chấm Context Precision và Context Recall bằng đáp án tham chiếu cho cả 12 câu có đáp án, kể cả 6 câu `no_answer`. Chỉ chấm Faithfulness và Answer Relevancy khi có câu trả lời. Báo riêng số câu được chấm, bỏ qua và lỗi cho từng metric.
- [x] Bổ sung Page Hit Rate, Answer Rate và False Refusal Rate trên 12 câu có đáp án. Một câu đạt Page Hit khi có ít nhất một cặp tài liệu–trang đúng cho **mỗi** nhóm bằng chứng yêu cầu.
- [x] Dùng trace để phân loại lỗi theo bước tìm nguồn, sinh câu trả lời, kiểm tra trích dẫn và QC. Tách lỗi Judge khỏi lỗi pipeline. Kiểm tra lại 6 lần từ chối sai gồm 4 lần `insufficient_context` và 2 lần `qc_rejected`.
- [x] Với `dev-missing-os-date`, Judge ghi nhận `invalid_points_count` ở lần đầu (trả 2 ý thay vì 1) và chấm thành công ở lần thứ hai. Câu trả lời vẫn thiếu giải thích cụ thể, cần xử lý ở mục 5.

**Kết quả 0001.** Judge chấm đủ 15/15 câu, không còn lỗi. RAGAS chấm 12 câu, bỏ qua đúng 3 câu được thiết kế để thiếu căn cứ và không gặp lỗi.

| Metric RAGAS | Điểm trung bình | Số câu được chấm |
|---|---:|---:|
| Context Precision | 0,550 | 12 |
| Context Recall | 0,542 | 12 |
| Faithfulness | 0,889 | 6 |
| Answer Relevancy | 0,336 | 6 |

Page Hit đạt 9/12 (75%). Trong 6 lần từ chối sai, 3 câu thiếu trang, 1 câu lấy đúng trang nhưng thiếu đoạn cần thiết, 1 câu lỗi trích dẫn và 1 câu bị QC loại. Mora từ chối cả 3 câu thiếu căn cứ, nhưng chỉ 1/3 câu giải thích đủ ý theo Judge.

### 2. Sửa retrieval dữ liệu bảng — Ưu tiên tiếp theo

Theo [điểm từng câu](results/0001/ragas_samples.jsonl), Context Recall trung bình của 6 câu về bảng PEACH1602 là **25%**, so với **83,33%** ở 6 câu có đáp án còn lại. Bắt đầu bằng cách đối chiếu `dev-calc-cloth` với `tech-material-01` vì cả hai cùng cần định mức vải ở trang 8 nhưng chỉ một câu lấy được dòng đó.

- [ ] Đối chiếu PDF, dữ liệu đã index, kết quả Hybrid Search, thứ hạng sau reranking và context cuối. Xác định bước đầu tiên làm mất dòng cần tìm trước khi sửa.
- [ ] Với `tech-size-01` và `dev-follow-size`, kiểm tra trang 5 của `doc_tech.pdf` có giữ liên kết giữa dòng dài áo yếm trước, cột L/XL và dung sai.
- [ ] Với `dev-table-hook` và `dev-calc-cloth`, tìm đúng dòng khoen móc và vải kaki trắng ở trang 8. Case tính vải đã lấy được trang 8 nhưng chỉ có mô tả hình. Đối chiếu với `tech-material-01` đã lấy đúng định mức.
- [ ] Với `dev-material-compare`, lấy đủ hai dòng chỉ cotton ở trang 8 và Polyester ở trang 9. Nếu thiếu dòng, bổ sung chunk bảng liên quan cùng trang, giữ tiêu đề, đơn vị và tên cột.

**Đạt khi** context chứa đúng dòng cho cả 5 câu, phép tính cho kết quả 5,3 m và câu đối chiếu dẫn đủ hai trang.

### 3. Sửa trích dẫn và kiểm tra chất lượng (QC)

- [ ] Với `rdt-timeout-01`, ghi nguồn được chọn và lý do cụ thể của từng lần `invalid_citations`. Đối chiếu đoạn trích với chunk gốc trang 4 chứa cả điều kiện truyền lại và timer.
- [ ] Với `dev-diagram-lost-data`, ưu tiên sơ đồ trang 5 thể hiện mất và gửi lại pkt1. Cả hai lần thử trước đều dẫn trang 4.
- [ ] Với `dev-diagram-rdt22`, giữ đáp án ACK0 và dẫn hình trang 2 thay cho phần lý thuyết trang 1.
- [ ] Khi thử lại, truyền lý do bị loại và phần bằng chứng còn thiếu để mô hình chọn lại nguồn. Giữ ngưỡng QC hiện tại.

**Đạt khi** cả 3 câu đúng nội dung, dẫn đúng trang và qua QC.

## P1 — Sau khi hoàn thành P0

### 4. Kiểm tra truy vấn hội thoại

- [ ] Chạy lại `dev-follow-size` sau khi sửa retrieval bảng. So sánh truy vấn viết lại từ “Còn XL thì sao?” với câu hỏi đầy đủ về dài áo yếm trước PEACH1602 cỡ XL và dung sai. Chỉ sửa bước viết lại nếu thiếu thông tin hoặc giữ nhầm cỡ L.

### 5. Cải thiện phản hồi khi thiếu căn cứ

- [ ] Với `dev-scope-os`, giải thích tài liệu đang chọn thiếu thông tin về gom cụm đối xứng.
- [ ] Với `dev-missing-os-date` và `dev-missing-tech-price`, nêu rõ ngày phát hành hoặc giá vật tư còn thiếu. Kiểm tra cả 3 câu vẫn từ chối đúng và không suy đoán.

### 6. Kiểm chứng RAGAS tiếng Việt

- [ ] Đối chiếu câu hỏi sinh ngược, ngôn ngữ, embedding và điểm Judge cho `os-interrupt-01` (đúng nhưng Answer Relevancy 0,26) và `dev-material-compare` (thiếu ý, điểm 0). Ghi nhận nguyên nhân trước khi thay model hoặc điều chỉnh cách chấm.

## Mục tiêu nghiệm thu trên tập dev

| Chỉ số | Mốc 0001 | Mục tiêu |
|---|---:|---:|
| Trả lời câu có đáp án | 6/12 | ≥ 10/12 |
| Đúng nội dung | 5/12 | ≥ 9/12 |
| Đúng cả nội dung và trích dẫn | 4/12 | ≥ 9/12 |
| Từ chối sai | 6/12 | ≤ 2/12 |
| Từ chối đúng khi thiếu căn cứ | 3/3 | 3/3 |
| Lỗi Judge | 0/15 | 0/15 |
