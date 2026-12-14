# Checklist khắc phục benchmark và pipeline RAG

**P1.9.1 đã triển khai, chờ benchmark 0010.** [0009](results/0009/report.json) đạt 14/15 theo Judge, 12/12 đúng trang nhưng chỉ 11/12 đúng cả nội dung và nguồn. [RAGAS](results/0009/ragas_report.json) ghi nhận Faithfulness 89,38% và Context Recall 100%. Dùng 0009 làm mốc. Giữ nguyên báo cáo cũ.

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

### 3. Sửa trích dẫn và kiểm tra chất lượng (QC) — Đã kiểm tra trên 0003

Mốc [0002](results/0002/report.json) có 9/12 câu đạt cả nội dung và trích dẫn. Giữ nguyên retrieval, tối đa hai lần sinh câu trả lời và điều kiện QC `is_faithful` với điểm tối thiểu 0,7.

- [x] Gắn `sourceId` theo từng đoạn. Xác minh tài liệu, trang và quote, chuẩn hóa Unicode và khoảng trắng. Phân biệt mô tả hình với văn bản gốc. API trả về frontend giữ nguyên.
- [x] Ghi số lượng và mã lỗi ở bước `citation_validation`. Xem `citationDetails` trong capture cục bộ để tìm đoạn trích bị loại. Không xuất nội dung này sang Phoenix.
- [x] Truyền lỗi và câu trả lời trước vào lần thử lại. Evaluator nhận câu hỏi, trích dẫn đã xác minh, nguồn được dẫn và phần context còn lại.
- [x] Chạy 84 unit test AI, 2 test trình bày và 13 test runner. Kiểm tra lại 13 đoạn trích từ 11 câu đã trả lời của 0002. Tất cả đều qua bước đối chiếu văn bản.

**Kết quả [0003](results/0003/samples.jsonl)**

- [x] Khớp 15/15 trace, không có lỗi Judge hoặc RAGAS. Cả 12 câu có đáp án đều được trả lời và đạt tiêu chí trích dẫn. Có 10/12 câu đúng cả nội dung lẫn nguồn, tăng từ 9/12 ở 0002.
- [x] [dev-diagram-lost-data](results/0003/captures/dev-diagram-lost-data.json) trả lời đúng ngay lần đầu, nêu pkt1 bị mất và được gửi lại sau timeout, dẫn trang 5.
- [x] [dev-diagram-rdt22](results/0003/captures/dev-diagram-rdt22.json) trả lời ACK0, dẫn hình trang 2 và nguyên lý trang 1.

### P0.3.1 — Kiểm tra giá trị trong bảng và độ đầy đủ của câu trả lời

Cả hai câu sai đều có bằng chứng trong context và được evaluator nội bộ chấm 1,0. Tăng ngưỡng QC sẽ không bắt được hai lỗi này. Giữ nguyên retrieval, model và ngưỡng trong lượt thử tiếp theo.

- [x] Ghép tiêu đề cột và giá trị cho tối đa ba dòng liên quan. Generation và evaluator nhận cùng dữ liệu hỗ trợ. Citation vẫn được kiểm tra trên Markdown gốc.
- [x] Kiểm tra bằng Python khi xác định được một ô duy nhất. Phát hiện đúng lỗi `table_value_mismatch` trong [tech-size-01](results/0003/captures/tech-size-01.json) khi cỡ L bị đọc thành 26 thay vì 24. Chuyển phép tính, so sánh và trường hợp mơ hồ cho evaluator.
- [x] Bổ sung kiểm tra độ đầy đủ, số liệu, phản hồi retry và trace. Với [rdt-timeout-01](results/0003/captures/rdt-timeout-01.json), câu hỏi tập trung vào hành động, còn tiêu chí Judge yêu cầu cả cơ chế định thời. Giữ nguyên dataset. Dùng các yêu cầu nêu rõ trong nguồn để kiểm tra cơ chế liên quan.
- [x] Chạy 89 unit test AI, 2 test trình bày và 14 test runner. Kiểm tra riêng với model thật trên context 0003, ba lượt mỗi câu, không chạy lại retrieval. [Lượt đầu](results/replays/0003-20261213-171132) chỉ 1/3 câu timeout có cơ chế định thời. [Lượt sau điều chỉnh](results/replays/0003-20261213-171300) có 3/3 câu timeout đủ hai ý và 6/6 câu kích thước đúng L = 24, XL = 26, dung sai ±1. Cả 9 câu dẫn đúng trang.
- [x] [Lượt 0004](results/0004/samples.jsonl) đã sửa hai lỗi mục tiêu. Cỡ L = 24 và XL = 26, dung sai ±1. Câu timeout nêu đủ bộ định thời và truyền lại. Cả hai câu sơ đồ vẫn đạt. Khớp 15/15 trace, Judge và RAGAS không gặp lỗi.
- [x] Xác minh đơn vị trên trang 5. PDF có dòng “Đơn vị đo: cm” nhưng hai capture kích thước thiếu dòng này. Câu L không nêu đơn vị, câu XL có ghi cm. Cần kiểm tra nguồn của đơn vị ở P1.8.

## P1 — Cải thiện phản hồi và kiểm chứng kết quả

### 4. Kiểm tra truy vấn hội thoại — Đã xác minh trên tập dev

- [x] [dev-follow-size](results/0002/captures/dev-follow-size.json) đã viết lại “Còn XL thì sao?” thành “Chiều dài áo yếm trước PEACH1602 cỡ XL và dung sai”. Đáp án 26 cm ±1 cm và trích dẫn trang 5 đều đạt. Giữ nguyên bước viết lại và dùng câu này để kiểm tra hồi quy.

### 5. Cải thiện phản hồi khi thiếu căn cứ — 0007 đạt 3/3 phản hồi cụ thể

Cả ba trace của 0004 đều kết thúc với `insufficient_context`. Mora từ chối đúng nhưng dùng cùng một câu chung cho cả ba. Chỉ thay đổi cách giải thích trong nhánh này. Giữ nguyên retrieval, ngưỡng QC và cách chấm.

- [x] Lấy cụm thông tin còn thiếu từ câu hỏi hoặc mục tiêu truy xuất trong lần sinh hiện có. Kiểm tra cụm từ trước khi ghép vào mẫu phản hồi. Nếu thiếu dữ liệu hoặc kiểm tra thất bại, dùng câu dự phòng. Giữ nguyên phản hồi làm rõ phạm vi và không hiển thị nội dung bị QC loại.
- [x] Kiểm tra `refusal_response` và `finalize`. Chỉ capture cục bộ lưu `missingInformation`. Phoenix nhận mã lý do, chế độ phản hồi và trạng thái dự phòng.
- [x] [Kiểm tra lặp với model thật trên context 0004](results/replays/0004-20261213-173644) cho cả ba câu, mỗi câu 3 lần. Cả 9 lần đều nêu đúng chủ đề còn thiếu, giữ `answerFound=false`, không có citation và chỉ sinh một lần. Chưa chấm Judge trên lượt thử này.
- [x] [0005](results/0005/samples.jsonl) khớp 15/15 trace, không có lỗi chấm cuối cùng. Cả ba câu thiếu căn cứ đều nêu thông tin còn thiếu, giữ `answerFound=false` và không có trích dẫn. Judge chấp nhận `dev-scope-os` và `dev-missing-tech-price`, đánh trượt `dev-missing-os-date`.
- [x] 0007 có 3/3 phản hồi thiếu căn cứ nêu đúng chủ đề và 12/12 câu có đáp án đạt cả nội dung lẫn nguồn. Kiểm tra riêng điểm Judge của nhóm từ chối ở P1.7.1.

### P1.6 — Khắc phục từ chối sai ở QC — Hoàn thành trên 0006

- [x] [Đối chứng trước sửa](results/replays/scope-0004-20261213-203346) giữ nguyên câu hỏi, nguồn, trích dẫn và câu trả lời. Chỉ đổi mục tiêu tìm kiếm từ [0004](results/0004/captures/rdt-timeout-01.json) sang [0005](results/0005/captures/rdt-timeout-01.json) khiến QC chuyển từ đạt 3/3 sang trượt 3/3 vì yêu cầu thêm xử lý ACK trùng.
- [x] [Chạy lại trước sửa](results/replays/pipeline-0004-20261213-203423) tái hiện cả hai lỗi trên context 0005. Bản nháp thêm hành động khi nhận ACK trùng nhưng thiếu trích dẫn nên QC bác. Khi bỏ ý đó, QC lại yêu cầu bổ sung. Capture gốc không lưu bản nháp nên chưa xác định được chính xác phát biểu bị bác lần đầu ở 0005.
- [x] QC dùng câu hỏi và lịch sử để hiểu câu hỏi tiếp nối. Bỏ mục tiêu do planner tạo khỏi đầu vào QC. Giữ kiểm tra cơ chế thiết yếu, nguồn, số liệu, ngưỡng 0,7 và tối đa hai lần sinh.
- [x] [Đối chứng sau sửa](results/replays/scope-0004-20261213-203524) chấp nhận cả hai câu đủ ý. QC loại đúng bốn trường hợp thiếu timer, thiếu hành động truyền lại, bịa thời gian 43 giây và bỏ sót xử lý ACK trùng khi được hỏi trực tiếp.
- [x] [Chạy lại sau sửa](results/replays/pipeline-0004-20261213-203643) đạt 6/6 câu timeout trên hai context, đều dẫn trang 4. Năm lần đạt ngay, một lần sửa phát biểu thiếu nguồn. Kiểm tra thêm hai cỡ, so sánh vật liệu, hai sơ đồ và ba câu thiếu căn cứ. Sau khi yêu cầu bỏ bản dịch trong cụm thông tin thiếu, `dev-scope-os` giải thích cụ thể 3/3 lần. Chưa chấm Judge trên các lượt này.
- [x] Đạt 98 unit test AI, 2 test trình bày và 14 test runner. Xác thực 3 PDF và 15 câu dev.
- [x] [Trace timeout 0006](results/0006/captures/rdt-timeout-01.json) đạt QC 1,0 ngay lần đầu, dẫn trang 4 trong 6,36 giây. 12/12 đúng nội dung và trích dẫn, 0/12 từ chối sai, 15/15 trace. P95 giảm từ 20,19 xuống 13,59 giây. Không có lỗi Judge hoặc RAGAS cuối cùng.

### P1.7 — Ổn định Judge và phản hồi thiếu căn cứ

- [x] Đối chiếu `dev-missing-os-date`. Judge bác phản hồi cụ thể của 0005 nhưng chấp nhận [câu dự phòng của 0006](results/0006/captures/dev-missing-os-date.json). Cả 0004–0006 gặp `invalid_points_count` lần đầu.
- [x] Dùng JSON Schema nghiêm ngặt với một khóa cho mỗi tiêu chí. Chấm các yêu cầu bắt buộc và điều kiện cấm trong cùng một kết quả, giữ cấu trúc báo cáo cũ. Tối đa một lần thử lại khi lỗi định dạng.
- [x] Trước sửa, trong 18 lượt trên [context 0005](results/replays/p17-0004-20261213-205700) và [context 0006](results/replays/p17-0004-20261213-205721), 14 lượt từ chối cụ thể, 3 lượt ngày phát hành dùng câu chung và 1 lượt giá bán trả lời một phần. Chỉ tính tệp có tiền tố 0005 và 0006. Cụm ngày phát hành trong replay 0006 bị loại vì thứ tự từ khác câu hỏi và truy vấn.
- [x] Ghi mã chẩn đoán `topicError`. Khôi phục chủ đề từ câu hỏi rõ nghĩa, giữ câu dự phòng nếu thiếu căn cứ. [Sau sửa](results/replays/p17-after-0004-20261213-205845) đạt 18/18 lượt từ chối cụ thể với model thật, mỗi lượt sinh một lần, không trích dẫn. Chưa chấm Judge trên replay.
- [x] 101 unit test AI, 2 test trình bày, 16 test runner đều đạt. Đã thử quy trình kiểm chứng 75 mẫu với HTTP mô phỏng.
- [x] [Lượt kiểm chứng đầu](results/replays/judge-20261213-210158-601870/review.json) đạt 20/30 đối chứng. [Lượt thứ hai](results/replays/judge-20261213-210534-959828/review.json) đạt 24/30, loại đúng 20/20 phản hồi sai nhưng bác 6/10 phản hồi đúng. Cả 9 phản hồi thiếu căn cứ lịch sử bị bác. Đã tách kiểm tra chủ đề, giới hạn nguồn và suy đoán, lưu `judge.refusalChecks` để kiểm tra từng kết luận.
- [ ] Đối chiếu riêng `tech-material-01` với nguồn trang 8. Cả ba lượt lịch sử nêu đúng số liệu nhưng chưa xác nhận được liên kết với PEACH1602. Không tự động đổi nhãn dựa vào điểm cũ.
- [x] [Lượt 3](results/replays/judge-20261213-210912-254512/review.json) đạt 26/30. Sau khi kiểm tra điều cấm và phản hồi chung chung, [lượt 4](results/replays/judge-20261213-211242-497910/review.json) đạt 30/30 trên 6 biến thể của một câu hỏi, không lỗi định dạng. Đã rà 6 thay đổi trên 45 đầu ra. Điểm chấm lại 0004–0006 lần lượt là 11/15, 12/15 và 14/15. Giữ nguyên báo cáo gốc.
- [x] Ba thay đổi về từ chối phù hợp tiêu chí. Loại câu chung về giá ở 0004 và ngày ở 0006, chấp nhận giải thích cụ thể về ngày ở 0005.
- [x] [0007](results/0007/samples.jsonl) khớp 15/15 trace, không từ chối sai, không fallback, không lỗi định dạng. P50 đạt 5,73 giây và P95 đạt 16,80 giây. Judge từ chối duy nhất `dev-missing-tech-price`. Cùng câu hỏi, câu trả lời và đoạn trích với [0006 chấm lại](results/replays/judge-20261213-211242-497910/0006.jsonl) nhưng `matchesTopic` đổi từ true sang false.

### P1.7.1 — Kiểm chứng Judge trên ba nhóm từ chối

- [x] Đối chiếu cụm thông tin và mã đối tượng với câu hỏi và tiêu chí khi Judge báo sai chủ đề. Chỉ dùng kết quả đối chiếu khi phản hồi nêu rõ giới hạn nguồn và không đưa đáp án thiếu căn cứ. Giữ lại nhận định gốc trong `refusalChecks`.
- [x] Chạy lại logic trên dữ liệu lưu sẵn. Câu giá bán lẻ 0007 đạt, câu chung về ngày ở 0006 vẫn trượt, 60/60 đối chứng cũ đúng. 21 test runner đạt. Kiểm tra luồng 150 mẫu bằng mô phỏng.
- [x] [Kiểm chứng Judge thật](results/replays/judge-20261213-213147-023384/review.json) đạt 30/30 từng nhóm ngày phát hành, giá bán lẻ và phạm vi tài liệu. Cả 150 mẫu đều được chấm, không lỗi định dạng. Đã rà 7 thay đổi trên 60 phản hồi lịch sử.
- [x] Bốn thay đổi về từ chối phù hợp. Loại câu chung về giá ở 0004 và ngày ở 0006. Chấp nhận phản hồi cụ thể về ngày ở 0005 và giá ở 0007. Điểm chấm lại 0004–0007 lần lượt là 11/15, 13/15, 13/15 và [15/15](results/replays/judge-20261213-213147-023384/0007.jsonl). Đây là chấm lại đầu ra đã lưu, không thay thế báo cáo gốc.
- [x] Ba thay đổi còn lại đều là `tech-material-01` ở 0004–0006. Judge trừ điểm vì chưa xác nhận mã hàng nhưng chấp nhận câu tương tự ở 0007 dựa vào hai định mức. Kiểm tra bằng chứng trực tiếp ở P1.8.

### P1.8 — Giữ bằng chứng của bảng

- [x] Đối chiếu PDF, Qdrant và [capture XL](results/0007/captures/dev-follow-size.json). Trang 5 có bảng ở đoạn 12 và đơn vị cm ở đoạn 13, cùng mục kích thước. Trang 8 có mã PEACH1602 ở đoạn 20 và bảng định mức ở đoạn 21. Trang 9 có mã ở đoạn 24 và bảng cân đối ở đoạn 25. Các đoạn này đã có trong index.
- [x] Sau khi chọn bảng, lấy mã hàng và đơn vị từ đoạn liền kề trong bộ nhớ BM25. Giới hạn theo space, tài liệu và trang có một bảng dữ liệu. Đơn vị phải thuộc cùng mục. Bỏ qua dữ liệu mâu thuẫn. Lưu mã đoạn nguồn trong `tableContext`, kiểm tra từng trích dẫn riêng và kiểm tra đơn vị dung sai.
- [x] Kiểm tra tìm kiếm trực tiếp với truy vấn đã lưu trên các trang 5, 8, 9. [Chạy lại 6 câu bảng × 2](results/replays/p18-0007-20261213-213919) dùng context 0007 bổ sung dữ liệu index và model thật. 12/12 qua QC ngay lần đầu. L 24 cm, XL 26 cm, dung sai ±1 cm. Định mức PEACH1602 là 0,53 m và 74,0 m, phép tính ra 5,3 m, đối chiếu dẫn trang 8 và 9. Chưa chấm Judge hoặc RAGAS trên replay.
- [x] Đạt 104 test AI, 2 test trình bày và 21 test runner. Kiểm tra lại trích dẫn của cả 12 lượt theo quy tắc mới.
- [x] [0008](results/0008/samples.jsonl) đạt 6/6 câu bảng về nội dung và trích dẫn. Cả hai cỡ nhận được đơn vị cm, định mức xác nhận PEACH1602. Cả 15 câu chỉ sinh một lượt. [Faithfulness](results/0008/ragas_report.json) tăng từ 73,61% lên 85,42%, Context Recall đạt 100%. Theo dõi riêng XL, khoen móc và so sánh hai loại chỉ ở P2.1 vì Faithfulness chỉ đạt 0,50 từng câu.

### P1.9 — Dẫn nguồn trực tiếp cho câu hỏi sơ đồ

- [x] Đối chiếu trang 2 PDF với chỉ mục và [trace 0008](results/0008/captures/dev-diagram-rdt22.json). Hình phải ghi ACK0 sau khi nhận pkt1 lỗi. Đoạn 5 chứa đúng chuỗi sự kiện nhưng top 5 chỉ có đoạn 3 ghi ACK1 ở nhánh khác và mô tả hình thiếu chi tiết. Câu trả lời chỉ dẫn nguyên lý ở trang 1.
- [x] Khi câu hỏi chỉ rõ hình và nhãn sự kiện, bổ sung đoạn chữ cùng space, tài liệu, trang, tiêu đề và vai trò từ chỉ mục đã tải. Giữ nguyên văn từng đoạn, không suy luận trái phải theo thứ tự. Nếu không xác định duy nhất trang phù hợp hoặc vượt ngân sách, giữ nguyên context.
- [x] Khi có nhóm đoạn trực tiếp, yêu cầu trích ít nhất một đoạn trong nhóm. Thiếu nguồn thì báo `missing_diagram_evidence` và dùng lượt thử lại hiện có. QC kiểm tra nhánh sự kiện.
- [x] [Replay trên context 0008 bổ sung từ chỉ mục](results/replays/p19-0008-20261213-215800) đạt 5/5 câu ACK0 trích đúng chuỗi sự kiện trang 2 ngay lần đầu. Ba câu hồi quy về mất gói, timeout và định mức đều đúng, định mức cần thử lại một lần. 107 test AI, 2 test trình bày và 21 test runner đạt.
- [x] [0009](results/0009/samples.jsonl) đạt mục tiêu dẫn nguồn. Trang 2 có ACK0 và ACK1, trang 5 có pkt1 bị mất và gửi lại. Cả 6 câu bảng và 3 câu thiếu căn cứ đều đạt. Khớp 15/15 trace, không có lỗi chấm.
- [x] [Trace rdt2.2](results/0009/captures/dev-diagram-rdt22.json) cho thấy QC không xác định được vị trí ở lượt đầu. Lượt hai liệt kê cả hai khả năng và trả `answerFound=true` dù chưa kết luận. P95 tăng từ 11,44 lên 19,24 giây.

### P1.9.1 — Giữ vị trí nhánh trong sơ đồ

- [x] Đọc tọa độ từ lớp chữ PDF, ghép sự kiện lặp với dòng kế tiếp nếu khoảng cách và hướng căn chỉnh đủ rõ. Phân biệt trái/phải và trên/dưới. Không gán nhãn khi chỉ có ảnh, trang xoay hoặc nhiều dòng kế tiếp mơ hồ. Yêu cầu parser giữ nhãn (a), (b) khi nhìn rõ.
- [x] Bổ sung trường `diagram_layout` cho một đoạn mô tả hình trang 2 của doc_table trong space benchmark sau khi kiểm tra hash PDF và đối chiếu nội dung. Không đổi vector. Cần khởi động lại AI để làm mới bộ nhớ BM25. Nếu tạo lại chỉ mục từ văn bản cũ, cần trích xuất lại bố cục từ PDF.
- [x] Đối chiếu cả hai chuỗi sự kiện với bố cục. Chỉ yêu cầu dẫn đúng nhánh khi xác minh được vị trí. Generation và QC nhận cùng nhãn. Nếu chỉ hỏi một nhánh mà không thể kết luận, yêu cầu báo thiếu bằng chứng.
- [x] [Thử đầu tiên](results/replays/branches-0009-20261213-222227) có một lượt bên trái bị QC bác vì nguyên lý chung. Đã chỉnh tiêu chí đọc nhãn của hình theo vị trí khi câu hỏi yêu cầu mô tả hình.
- [x] [Kiểm tra sau sửa](results/replays/verified-0009-20261213-222405) dùng model thật với context lưu sẵn và bố cục đã bổ sung. Bên phải 3/3 ACK0, bên trái 3/3 ACK1, cả 6 lượt dẫn trang 2 ngay lần đầu. Hai lượt cuối bỏ đoạn mô tả hình khỏi top kết quả để kiểm tra tra cứu từ đoạn chữ. Chưa chấm Judge hay RAGAS cho replay. Kiểm tra thêm PDF thật với phần OCR mô phỏng. 111 test AI, 2 test trình bày và 21 test runner đạt.
- [ ] Chạy 0010 và RAGAS trên dev. Yêu cầu 15/15 theo Judge, 12/12 đúng nội dung và trích dẫn, 3/3 từ chối cụ thể, 15/15 trace. Kiểm tra câu rdt2.2 trả ACK0 và trích nhánh phải trang 2. Đối chiếu số lần thử, P95 và kiểm tra lại nhánh trái riêng ngoài dataset.

## P2 — Kiểm chứng và cải thiện RAGAS

### P2.1 — Kiểm chứng độ ổn định RAGAS

- [ ] [Điểm 0009](results/0009/ragas_samples.jsonl) của rdt2.2 có Context Recall 1, Faithfulness 0,60 và Answer Relevancy 0. So sánh cùng đầu ra sau khi sửa vị trí. Phân tích riêng Context Precision giảm từ 61,56% xuống 54,13%.

- [ ] [Điểm 0007](results/0007/ragas_samples.jsonl) cho thấy Faithfulness giảm từ 84,03% xuống 73,61%. Riêng XL giảm từ 1 xuống 0, đóng góp 8,33 điểm phần trăm. Chấm lặp cùng câu trả lời và context để phân biệt biến động Judge với thiếu đơn vị. Sơ đồ rdt2.2 vẫn có Context Recall 0.

- [ ] Đối chiếu [điểm 0006](results/0006/ragas_samples.jsonl) với nguồn sơ đồ `dev-diagram-rdt22`. Đây là câu duy nhất có Context Recall 0, Faithfulness 0,50 dù Judge và citation đạt. Chấm lặp cùng dữ liệu trước khi kết luận retrieval giảm.

- [ ] So sánh Faithfulness và Answer Relevancy của [0004](results/0004/ragas_samples.jsonl) và [0005](results/0005/ragas_samples.jsonl) trên cùng 11 câu có phản hồi.
- [ ] Kiểm tra [điểm từng câu 0003](results/0003/ragas_samples.jsonl). Context Recall giảm từ 100% xuống 87,5% do `dev-diagram-rdt22` (0) và `dev-material-compare` (0,5). Cả hai vẫn đạt Judge và citation. So sánh context và chấm lặp trên cùng dữ liệu trước khi kết luận retrieval suy giảm.
- [ ] Đối chiếu [điểm 0004](results/0004/ragas_samples.jsonl) với các phát biểu trong câu trả lời. Ưu tiên `tech-material-01` (Faithfulness 0,50, Answer Relevancy 0) và `dev-material-compare` (Answer Relevancy 0,113). Kiểm tra mã hàng, đơn vị, thông tin ngoài câu hỏi và chạy chấm lặp trên bản sao trước khi thay đổi retrieval hoặc prompt.
- [ ] Kiểm tra cách giữ liên kết giữa tiêu đề bảng, đơn vị và dòng dữ liệu trên cùng trang. Nếu xác nhận thiếu căn cứ, sửa riêng rồi đo lại Faithfulness với mục tiêu ≥ 85%.

### P2.2 — Kiểm tra Answer Relevancy tiếng Việt

- [ ] Đối chiếu câu hỏi sinh ngược, ngôn ngữ, embedding và điểm Judge cho `os-interrupt-01` (đúng nhưng Answer Relevancy 0,26) và `dev-material-compare` (đủ ý và đúng nguồn ở 0002, điểm vẫn bằng 0). Ghi nhận nguyên nhân trước khi thay model hoặc điều chỉnh cách chấm.

### P2.3 — Kiểm tra độ ổn định toàn pipeline

- [ ] Chạy hai lượt dev liên tiếp cùng cấu hình. Mỗi lượt cần đạt 15/15 theo Judge, 12/12 đúng nội dung và trích dẫn, 3/3 từ chối đủ ý, 15/15 trace và không có lỗi chấm. Ghi lại các câu đổi kết quả và số lần thử lại.

Sau khi cố định cấu hình, đánh giá 45 câu test độc lập. Không dùng tập test để tinh chỉnh.

### P2.4 — Kiểm tra Context Precision

- [ ] Xem các đoạn đứng trước bằng chứng đúng ở câu có điểm thấp. Chỉ thử điều chỉnh thứ hạng khi xác nhận có đoạn dư thừa. Giữ Page Hit 12/12 và Context Recall 100% trên dev.

## Kết quả trên tập dev

| Chỉ số | 0001 | 0002 | 0003 | 0004 | 0005 | 0006 | 0007 | 0008 | 0009 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Page Hit | 9/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 |
| Trả lời câu có đáp án | 6/12 | 11/12 | 12/12 | 12/12 | 11/12 | 12/12 | 12/12 | 12/12 | 12/12 |
| Đúng nội dung | 5/12 | 10/12 | 10/12 | 12/12 | 11/12 | 12/12 | 12/12 | 12/12 | 11/12 |
| Đúng trích dẫn | 4/12 | 10/12 | 12/12 | 12/12 | 11/12 | 12/12 | 12/12 | 11/12 | 12/12 |
| Đúng cả nội dung và trích dẫn | 4/12 | 9/12 | 10/12 | 12/12 | 11/12 | 12/12 | 12/12 | 11/12 | 11/12 |
| Từ chối sai | 6/12 | 1/12 | 0/12 | 0/12 | 1/12 | 0/12 | 0/12 | 0/12 | 0/12 |
| Từ chối đạt Judge | 1/3 | 1/3 | 1/3 | 1/3 | 2/3 | 3/3 | 2/3 | 3/3 | 3/3 |
| Đạt đủ ý theo Judge | 6/15 | 11/15 | 11/15 | 13/15 | 13/15 | 15/15 | 14/15 | 15/15 | 14/15 |
| Lỗi Judge | 0/15 | 0/15 | 0/15 | 0/15 | 0/15 | 0/15 | 0/15 | 0/15 | 0/15 |
| Context Precision | 55,02% | 59,67% | 64,77% | 61,52% | 62,59% | 60,68% | 58,03% | 61,56% | 54,13% |
| Context Recall | 54,17% | 100,00% | 87,50% | 95,83% | 100,00% | 91,67% | 91,67% | 100,00% | 100,00% |
| Faithfulness | 88,89% | 88,75% | 87,50% | 80,09% | 79,55% | 84,03% | 73,61% | 85,42% | 89,38% |
| Answer Relevancy | 33,57% | 45,73% | 44,29% | 43,38% | 39,34% | 39,78% | 42,18% | 46,85% | 42,48% |

Faithfulness và Answer Relevancy lần lượt chấm 6, 11, 12, 12, 11, 12, 12, 12 và 12 câu. Context Precision và Context Recall đều chấm 12 câu ở mỗi lượt.
