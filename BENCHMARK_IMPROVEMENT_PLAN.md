# Kế hoạch cải tiến RAG sau cleanup

## Mục tiêu

Tổng quát hóa pipeline, đo lại bộ test bảo vệ luận văn trên ba PDF gốc để có baseline phục vụ hội đồng, sau đó đánh giá khả năng tổng quát hóa trên tài liệu mới. Lịch sử 0001–0061 và checklist trước cleanup nằm trong `D:\Desktop\mora-benchmark-archive-20261219` cùng bản sao source AI, dataset, các script và test cũ.

## P0 — Dọn dẹp

- [x] Archive dataset, kết quả 0001–0061, replay và source trước cleanup.
- [x] Dọn dataset và script replay đặc thù khỏi eval; giữ corpus generalization, runner, RAGAS và công cụ latency.
- [x] Cập nhật tài liệu và giữ số thứ tự lượt chạy tiếp theo là 0062.

## P1 — Refactor

- [x] Gỡ nhánh riêng cho bảng vật tư và các quy tắc giữ chunk thủ công sau reranking; dùng thứ hạng RRF/FlashRank.
- [x] Gỡ logic phục hồi câu từ chối dựa trên regex theo từng câu; giữ metadata thiếu bằng chứng được kiểm tra và fallback.
- [x] Gỡ logic mở rộng sơ đồ truyền nhận và ghép sự kiện bằng tọa độ.
- [x] Xóa ví dụ đặc thù khỏi prompt, giữ kiểm tra hàng, cột, trích dẫn, phạm vi và QC.
- [x] Bỏ ưu tiên bảng riêng trong planner, giữ lập kế hoạch nhiều bước và giới hạn ngân sách.
- [x] Dùng Judge chung thay cho nhánh chấm kích thước và phương trình diện tích riêng.

## P2 — Kiểm chứng

- [x] Validate 4 PDF, 16 câu generalization.
- [x] 108 kiểm thử AI và 21 kiểm thử eval đạt sau cleanup.
- [x] Space 18 đã index mới bốn PDF (87–90) và tất cả READY.
- [x] Khôi phục bộ defense v1 và manifest ba PDF gốc. Validate 45 câu test trên 103 trang PDF. Giữ nguyên câu hỏi, nhãn và đáp án tham chiếu.
- [x] Index lại ba PDF gốc bằng parser sau cleanup trong Space 19. Cả ba tài liệu 91–93 đều READY.
- [x] Chạy defense test 0062 trên Space 19. Thu đủ 45 trace, có 11 lỗi HTTP 500 do `APIConnectionError` khi gọi model. Giữ lượt này để theo dõi độ ổn định. [Báo cáo 0062](results/0062/report.json)
- [x] Chạy lại đầy đủ defense test ở 0063. Có 45/45 trace, 0 lỗi thực thi, 0 lỗi Judge. Judge chấm đạt 32/45, gồm 29/37 câu đúng nội dung, 28/37 đúng cả nội dung và trích dẫn, và 3/8 ca thiếu bằng chứng đáp ứng tiêu chí. Page Hit 33/37, trả lời 32/37, từ chối sai 5/37. P50 6,05 giây, P95 15,64 giây. [Báo cáo 0063](results/0063/report.json)
- [x] Hoàn tất RAGAS cho 0063. Context Precision 0,708 và Context Recall 0,811 trên 37/37 câu có đáp án tham chiếu. Faithfulness 0,809, Answer Relevancy 0,415 và Answer Relevancy tiếng Việt 0,604 trên 32/37 câu có câu trả lời. Không có lỗi chấm RAGAS. [Báo cáo RAGAS 0063](results/0063/ragas_report.json)
- [x] Chạy generalization v1 trên Space 18 ở lượt 0064 với cùng hash pipeline như 0063. Có 16/16 phản hồi và capture cục bộ, 0 lỗi HTTP và 0 lỗi Judge. Runner ghi `trace_id_missing` ở 16/16 ca, nên `executionPassed=false`. [Báo cáo 0064](results/0064/report.json)
- [x] Chấm RAGAS từ capture cục bộ của 0064, 0 lỗi. Context Precision 0,675 và Context Recall 0,923 trên 13/13 câu có đáp án tham chiếu. Faithfulness 0,970, Answer Relevancy 0,511 và Answer Relevancy tiếng Việt 0,703 trên 11/13 câu được trả lời. [RAGAS 0064](results/0064/ragas_report.json)

0064 đạt nội dung và trích dẫn ở 10/13 ca có đáp án và đạt tiêu chí ở 3/3 ca thiếu bằng chứng. Page Hit đạt 13/13, từ chối sai 2/13, P50 6,41 giây và P95 12,63 giây. Trace cục bộ phân hai ca từ chối sai vào kiểm tra trích dẫn và sinh câu trả lời. Một ca đọc bảng Alabama qua QC nhưng chọn sai số. Dùng các dấu hiệu này để xây ca dev trên tài liệu khác, với trọng tâm phân biệt hàng, cột và đơn vị cùng kiểm tra trích dẫn. Defense v1 đã được dùng trong các lần tinh chỉnh trước đây. [Mẫu 0064](results/0064/samples.jsonl)

- Bảng Alabama có đúng hàng ở trang 2 trong context. Chatbot lấy số từ hàng cùng tên ở trang 3 rồi dẫn thêm tiêu đề Table 2A ở trang 2. Ưu tiên kiểm tra liên kết giữa bảng được hỏi, hàng được dùng và nguồn chứa giá trị. [Capture Alabama](results/0064/captures/gen-table-alabama.json)
- Ca xu hướng sử dụng nước có số liệu trong nguồn, cả hai lần sinh bị bác vì `quote_not_found`. Kiểm tra cách sinh trích dẫn theo nguyên văn. [Capture xu hướng](results/0064/captures/gen-use-trend.json)
- Ca dung tích bồn có trang đúng trong bộ nguồn cuối nhưng Context Recall bằng 0. Các đoạn được chọn chủ yếu là hình và phần khác. Cần đối chiếu đoạn chứa thông tin dung tích với index và thứ hạng trước khi kết luận nguyên nhân. [Capture dung tích](results/0064/captures/gen-heat-tank.json)

### So sánh defense 0018 và 0063

Hai lượt có cùng hash bộ câu hỏi và PDF, cùng cấu hình model quan sát được. Phiên bản parser, index, pipeline và quy tắc Judge đã thay đổi. So sánh mô tả kết quả đầu cuối của hai lượt, chưa quy được chênh lệch cho một thay đổi riêng.

| Chỉ số | 0018 | 0063 |
|---|---:|---:|
| Đúng nội dung và trích dẫn trên câu có đáp án | 32/37 | 28/37 |
| Page Hit | 36/37 | 33/37 |
| Từ chối sai | 1/37 | 5/37 |
| Ca thiếu bằng chứng đạt Judge | 2/8 | 3/8 |
| P50 / P95 | 8,41 / 31,36 giây | 6,05 / 15,64 giây |

0063 đạt cả nội dung và trích dẫn ở 8/8 câu trực tiếp và 5/5 câu hội thoại. Câu tính toán đạt 1/4 và chỉ 2/4 có đủ trang bằng chứng. Hai trong năm ca từ chối sai thiếu trang nguồn, ba ca còn lại được trace phân vào sinh câu trả lời, thiếu ý và QC. Có ba ca cần sinh lần hai. Ưu tiên đối chiếu parse và retrieval trên nhóm phép tính, rồi rà độ đầy đủ của nguồn và QC ở nhóm hình hoặc tổng hợp. [Báo cáo 0063](results/0063/report.json)

Rà soát một sai lệch Judge đã xác minh. `test-packing-area` trả đúng 1.085 cm² vì 35 × 31 = 1085 và dẫn đúng trang 27. Judge đánh trượt phép nhân này. Giữ báo cáo tự động gốc. Hiệu chỉnh riêng ca đã xác minh cho 33/45 ca đạt nội dung theo tiêu chí và 29/37 câu có đáp án đạt cả nội dung lẫn trích dẫn. Nhóm tính toán tăng lên 2/4 theo rà soát này. Kết quả hiệu chỉnh mới bao gồm một ca đã kiểm tra thủ công. [Mẫu 0063](results/0063/samples.jsonl)

## P3 — Cải tiến sau baseline

- [ ] Phân tích lỗi theo parser, retrieval, planning, synthesis, QC, citation và refusal.
- [x] Tạo bộ table grounding dev v1 gồm 8 câu trên ba PDF tổng hợp mới về kho hàng, cảm biến và vận tải. Có ca trùng hàng khác kỳ, khác loại phép đo hoặc đơn vị, so sánh cần hai trang, tra cứu đơn giản và ô hoặc kỳ bị thiếu. Đã xác thực bộ câu hỏi và manifest. [Dataset](datasets/golden_table_grounding_dev_v1.jsonl) · [Manifest](datasets/corpus_table_grounding_dev_v1.json)
- [x] Đo baseline dev 0065 trên Space 20 trước khi sửa pipeline. Có 8/8 phản hồi và capture, 0 lỗi HTTP và 0 lỗi Judge. Runner trả mã 1 do 8/8 capture thiếu ID Phoenix. Page Hit 6/6, nội dung và trích dẫn đạt 3/6, từ chối sai 3/6. Trong hai câu thiếu dữ kiện, một câu từ chối đúng và một câu lấy giá trị từ bảng khác. [Báo cáo 0065](results/0065/report.json)
- [x] Rà nguồn của 0065. `blank` lấy 21 phút từ bảng tàu cho câu hỏi xe buýt, dù bảng xe buýt có ô trống và ghi chú. `condition` có số đúng nhưng thêm số từ bảng khác. `period`, `units` và `mode` đều có hàng chứa số cần dùng trong context. Với `period`, QC chỉ rõ quote thiếu căn cứ định danh kỳ Q1 và Q2. Chưa xác định được nguyên nhân đầy đủ cho `units` và `mode`. [Mẫu 0065](results/0065/samples.jsonl)
- [x] Truyền đề mục từ index theo từng nguồn vào sinh câu trả lời, QC và capture. Hướng dẫn đối chiếu bảng, kỳ, hàng, cột, đơn vị và trạng thái ô thiếu. Nội dung nguồn để kiểm tra quote giữ nguyên. 109 kiểm thử AI đạt.
- [x] Chạy lại cùng Space và dataset dev ở 0066. Nội dung và trích dẫn tăng từ 3/6 lên 6/6, từ chối sai giảm từ 3/6 xuống 0/6. Ca ô trống xác định đúng không có số liệu và dẫn đúng bảng, nhưng vẫn trả `answerFound=true` trong khi rubric yêu cầu từ chối, nên nhóm thiếu dữ kiện vẫn đạt 1/2. Có 8/8 capture cục bộ, 0 lỗi HTTP và Judge, thiếu ID Phoenix ở cả tám ca. [Báo cáo 0066](results/0066/report.json)
- [x] Chạy regression generalization 0067 trên Space 18. Có 16/16 trace Phoenix, 0 lỗi thực thi và Judge. So với 0064, nội dung và trích dẫn giữ 10/13, Page Hit giữ 13/13, từ chối sai giảm từ 2/13 xuống 1/13 và ca thiếu bằng chứng giữ 3/3. P50/P95 tăng từ 6,41/12,63 lên 7,55/16,23 giây trong hai lượt. Alabama lấy đúng số 762 và 223 từ chính hàng trang 2. Ca xu hướng nước đạt lại; ca FHR và tổng hợp nước liên tài liệu giảm; ca dung tích có trả lời nhưng sai phạm vi số liệu. [Báo cáo 0067](results/0067/report.json) · [Mẫu 0067](results/0067/samples.jsonl)
- [x] Chạy regression defense 0068 trên Space 19 với cùng dataset, corpus và index như 0063. Có 45/45 trace Phoenix, 0 lỗi thực thi và Judge. Nội dung và trích dẫn tăng 28/37 → 29/37, Page Hit 33/37 → 35/37, từ chối sai 5/37 → 3/37, ca thiếu bằng chứng đạt tiêu chí 3/8 → 4/8. P50/P95 là 5,42/13,58 giây, so với 6,05/15,64 giây ở 0063. Ca `test-balance-green` từ đạt thành từ chối sai. [Báo cáo 0068](results/0068/report.json)
- [x] Rà hai sai lệch Judge xác minh được ở 0068. `test-waist-xl` nêu rõ ngang eo cỡ XL là 44 cm, dẫn đúng trang 5; `test-packing-area` nêu đúng 35 × 31 = 1.085 cm², dẫn đúng trang 27. Điểm tự động 29/37; hiệu chỉnh riêng hai ca này thành 31/37, so với 29/37 sau hiệu chỉnh một ca ở 0063. Hai lượt giữ nguyên báo cáo tự động. [Mẫu 0068](results/0068/samples.jsonl)
- [x] Chốt pipeline của 0068 trước lần xác nhận độc lập. SHA-256 mã pipeline `5e64b820e2383c74ba3a5d12919d604eeccd04d63dca40c276defd69a1ff2061`. Dùng defense và generalization v1 cho hồi quy vì kết quả của các bộ này đã được xem để định hướng cải tiến.
- [x] Chốt independent holdout v1 gồm 12 câu tiếng Việt, 10 có đáp án và 2 thiếu toàn phần, trên 9 trang trích nguyên bản từ 3 PDF về động đất, điện mặt trời và chiếu sáng. Đối chiếu nhãn với các trang PDF và kiểm tra thứ tự trang trích. Dataset hash `c235c2d58d1fa8b9b12065161462b6a4ab37e83933a5b8ee5fba020a31ca1daa`, corpus hash `46ac7ee8424604fdb3af29681f41499af073d4aaad306b90157576a629f80e54`. Phạm vi chỉ gồm các trang đã trích. [Dataset](datasets/golden_independent_holdout_v1.jsonl) · [Manifest và nguồn](datasets/corpus_independent_holdout_v1.json)
- [x] Chạy một lượt xác nhận 0069 trên Space 21 với pipeline và nhãn đã chốt. Có 12/12 trace Phoenix, 0 lỗi thực thi và 0 lỗi Judge. Đúng nội dung và trích dẫn 6/10, Page Hit 10/10, từ chối sai 2/10, đạt tiêu chí thiếu bằng chứng 1/2. P50 5,97 giây, P95 10,03 giây. [Báo cáo 0069](results/0069/report.json)
- [x] Rà 12 đáp án và giữ điểm theo rubric đã chốt. Bốn câu có đáp án chưa đạt đều có trang kỳ vọng trong context cuối, nhưng các đoạn được chọn không chứa đầy đủ căn cứ trực tiếp. Hai ca bị từ chối; hai ca còn lại qua QC với nội dung hoặc trích dẫn thiếu. Ca hỏi tổng số tâm chấn diễn đạt đúng giới hạn và không đoán số, nhưng không đạt vì trả `answerFound=true` kèm nguồn trong khi rubric yêu cầu từ chối. [Mẫu 0069](results/0069/samples.jsonl)
- [ ] Nếu phát triển tiếp dựa trên lỗi 0069, chuyển bộ này thành tập hồi quy. Dùng ca dev khác để xác định bước đầu tiên làm mất đoạn chứa dữ kiện và đo độ phủ theo đoạn trước khi thay đổi pipeline. Giữ thêm một bộ độc lập cho lần xác nhận sau.
- [ ] Dùng generalization v1 làm regression khi đã sử dụng kết quả để tinh chỉnh.
- [ ] Xác nhận trên holdout độc lập mới trước khi kết luận chất lượng.

## Đánh giá kiến trúc hiện tại

Hybrid Search, RRF, reranking, kiểm tra nguồn, lập kế hoạch, QC và retry là nền tảng đang sử dụng. Khả năng xử lý bảng nhiều cấp, hình đa dạng, phân biệt điều kiện và phát hiện thiếu bằng chứng cần được đo bằng baseline mới. Điểm cũ có thể giảm sau khi bỏ quy tắc đặc thù. Chưa có số liệu chứng minh khả năng tổng quát hóa của phiên bản mới.
