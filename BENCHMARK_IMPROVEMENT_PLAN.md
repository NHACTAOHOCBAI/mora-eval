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
- [ ] Chạy generalization v1 trên Space 18 sau lượt defense để đo khả năng tổng quát hóa. Defense v1 đã được dùng trong các lần tinh chỉnh trước đây, cần trình bày rõ lịch sử này khi báo cáo.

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
- [ ] Tạo bộ development với tài liệu khác, cải tiến theo nguyên nhân tổng quát.
- [ ] Dùng generalization v1 làm regression khi đã sử dụng kết quả để tinh chỉnh.
- [ ] Xác nhận trên holdout độc lập mới trước khi kết luận chất lượng.

## Đánh giá kiến trúc hiện tại

Hybrid Search, RRF, reranking, kiểm tra nguồn, lập kế hoạch, QC và retry là nền tảng đang sử dụng. Khả năng xử lý bảng nhiều cấp, hình đa dạng, phân biệt điều kiện và phát hiện thiếu bằng chứng cần được đo bằng baseline mới. Điểm cũ có thể giảm sau khi bỏ quy tắc đặc thù. Chưa có số liệu chứng minh khả năng tổng quát hóa của phiên bản mới.
