# Checklist khắc phục benchmark và pipeline RAG

**P0.1 và P0.2 đã hoàn thành trên tập dev. Tiếp theo là P0.3 — Sửa trích dẫn và độ đầy đủ của câu trả lời.**

Dùng [báo cáo 0002](results/0002/report.json) và [RAGAS 0002](results/0002/ragas_report.json) làm mốc cho các thay đổi tiếp theo. [0001](results/0001/report.json) là lần chấm lại [dữ liệu gốc](results/27862c33e7234597a0c9dd905d2e6103/report.json) trước khi sửa retrieval.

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

### 2. Sửa retrieval dữ liệu bảng — Đã hoàn thành

Mốc [0001](results/0001/ragas_samples.jsonl) có Context Recall trung bình 25% cho 6 câu bảng, 83,33% cho 6 câu có đáp án còn lại. Trace cũ cho thấy trang 5 và 8 có trong RRF nhưng biến mất sau rerank ở ba câu. Trace cũ chỉ ghi trang, nên chưa xác nhận được thứ hạng từng chunk khi có dense search.

- [x] Đối chiếu PDF và Qdrant. Các bảng trang 5, 8 và 9 đã có đủ dòng và cột. Giữ nguyên index.
- [x] Thử lại truy vấn từ capture bằng BM25 và FlashRank. Trước khi sửa, bảng trang 5 đứng hạng 3 và 1 ở BM25 rồi bị loại khỏi top 5. Với `dev-calc-cloth`, FlashRank giữ hình trang 8 và bỏ bảng cùng trang.
- [x] Rerank bằng tối đa ba dòng khớp truy vấn cùng tiêu đề và cột. Giữ nguyên bảng gốc cho trích dẫn. Bổ sung thứ hạng và quyết định chọn chunk vào trace.
- [x] Kiểm tra context sau khi hợp nhất truy vấn con. Cả 6 câu bảng có dòng cần thiết, gồm cỡ L/XL và dung sai, khoen móc, vải kaki, chỉ cotton và Polyester. Không có bảng nào được ưu tiên thêm ở 9 câu còn lại. Chưa cần truy vấn Qdrant bổ sung trong lần thử này.
- [x] Chạy đủ 15 câu dev, khớp 15/15 trace sau khi phục hồi capture. Judge và RAGAS không gặp lỗi. RAGAS bỏ qua đúng 3 câu được thiết kế để thiếu căn cứ.
- [x] Cả 6 câu bảng đạt nội dung và trích dẫn. Hai cỡ L/XL lấy đúng trang 5, khoen móc và phép tính 0,53 × 10 = 5,3 m dùng trang 8. Câu đối chiếu dẫn đủ trang 8 và 9. Giữ kết quả đúng của `tech-material-01`.

| Chỉ số | [0001](results/0001/ragas_report.json) | [0002](results/0002/ragas_report.json) |
|---|---:|---:|
| Context Recall nhóm bảng (6 câu) | 25% | 100% |
| Context Recall (12 câu) | 54,17% | 100% |
| Context Precision (12 câu) | 55,02% | 59,67% |
| Faithfulness | 88,89% | 88,75% |
| Answer Relevancy | 33,57% | 45,73% |

Hai chỉ số cuối được chấm trên 6 câu ở 0001 và 11 câu ở 0002. Khi so sánh, xem thêm [điểm từng câu](results/0002/ragas_samples.jsonl).

### 3. Sửa trích dẫn và kiểm tra chất lượng (QC) — Ưu tiên tiếp theo

Cả ba câu dưới đây đều có Context Recall 1,0 trong 0002. Giữ nguyên retrieval và ngưỡng QC khi điều tra để đo riêng tác động của thay đổi.

1. [ ] [dev-diagram-lost-data](results/0002/captures/dev-diagram-lost-data.json) bị `invalid_citations` cả hai lần. Ghi lý do cụ thể mỗi lần kiểm tra, gồm nguồn được chọn và lỗi đối chiếu đoạn trích. Truyền lý do vào lần thử lại. Xác minh đáp án nêu pkt1 bị mất và được gửi lại sau timeout, có bằng chứng trực tiếp ở trang 5.
2. [ ] [dev-diagram-rdt22](results/0002/captures/dev-diagram-rdt22.json) trả lời đúng ACK0 nhưng dẫn trang 1. Khi câu hỏi chỉ rõ hình, ưu tiên đoạn mô tả trực tiếp tình huống trong hình ở trang 2.
3. [ ] [rdt-timeout-01](results/0002/captures/rdt-timeout-01.json) đã dẫn đúng trang 4 và nêu truyền lại gói tin. Kiểm tra cách tổng hợp câu trả lời để giữ cả ý sử dụng bộ định thời (timer).
4. [ ] Thêm kiểm thử cho ba tình huống trên. Chạy lại 15 câu dev và RAGAS theo [hướng dẫn](BENCHMARK_GUIDE.md), so sánh từng câu với [0002](results/0002/samples.jsonl).

**Đạt khi** cả 3 câu đúng nội dung, dẫn đúng trang và qua QC. Giữ 9 câu đã đạt cả nội dung lẫn nguồn, đồng thời tiếp tục từ chối đúng 3 câu thiếu căn cứ.

## P1 — Sau khi hoàn thành P0

### 4. Kiểm tra truy vấn hội thoại — Đã xác minh trên tập dev

- [x] [dev-follow-size](results/0002/captures/dev-follow-size.json) đã viết lại “Còn XL thì sao?” thành “Chiều dài áo yếm trước PEACH1602 cỡ XL và dung sai”. Đáp án 26 cm ±1 cm và trích dẫn trang 5 đều đạt. Giữ nguyên bước viết lại và dùng câu này để kiểm tra hồi quy.

### 5. Cải thiện phản hồi khi thiếu căn cứ

- [ ] Với `dev-scope-os`, giải thích tài liệu đang chọn thiếu thông tin về gom cụm đối xứng.
- [ ] Với `dev-missing-os-date` và `dev-missing-tech-price`, nêu rõ ngày phát hành hoặc giá vật tư còn thiếu. Kiểm tra cả 3 câu vẫn từ chối đúng và không suy đoán.

### 6. Kiểm chứng RAGAS tiếng Việt

- [ ] Đối chiếu câu hỏi sinh ngược, ngôn ngữ, embedding và điểm Judge cho `os-interrupt-01` (đúng nhưng Answer Relevancy 0,26) và `dev-material-compare` (đủ ý và đúng nguồn ở 0002, điểm vẫn bằng 0). Ghi nhận nguyên nhân trước khi thay model hoặc điều chỉnh cách chấm.

## Mục tiêu nghiệm thu trên tập dev

| Chỉ số | 0001 | 0002 | Mục tiêu ban đầu |
|---|---:|---:|---:|
| Page Hit | 9/12 | 12/12 | 12/12 |
| Trả lời câu có đáp án | 6/12 | 11/12 | ≥ 10/12 |
| Đúng nội dung | 5/12 | 10/12 | ≥ 9/12 |
| Đúng cả nội dung và trích dẫn | 4/12 | 9/12 | ≥ 9/12 |
| Từ chối sai | 6/12 | 1/12 | ≤ 2/12 |
| Từ chối đúng hành vi khi thiếu căn cứ | 3/3 | 3/3 | 3/3 |
| Lỗi Judge | 0/15 | 0/15 | 0/15 |

Cả hai lượt chỉ có 1/3 câu từ chối giải thích đủ ý theo Judge. Mục 5 xử lý phần này.
