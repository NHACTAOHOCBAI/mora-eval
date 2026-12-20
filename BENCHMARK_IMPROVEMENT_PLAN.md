# Kế hoạch cải tiến RAG sau cleanup

## Mục tiêu

Tổng quát hóa pipeline, đo lại bộ test bảo vệ luận văn trên ba PDF gốc để có baseline phục vụ hội đồng, sau đó đánh giá khả năng tổng quát hóa trên tài liệu mới. Lịch sử 0001–0061 và checklist trước cleanup nằm trong `D:\Desktop\mora-benchmark-archive-20261219` cùng bản sao source AI, dataset, các script và test cũ.

## Tình hình chatbot hiện tại sau lượt 0069

**Ưu tiên đang làm** là phân loại và xử lý câu thiếu dữ kiện. Đợt thử top 7 trên Space 23 dừng ở mốc 0075. Mặc định vẫn là top 5. Workspace chỉ giữ dataset defense và mapping Space 19. Đã xóa dataset và mapping local của generalization, independent holdout và ba bộ dev thử nghiệm. Các báo cáo và capture lịch sử vẫn nằm trong `results/`.

Mora trả lời tốt khi context có đoạn chứa dữ kiện trực tiếp và chỉ rõ bảng hoặc điều kiện áp dụng. Trên bộ PDF độc lập, chatbot lấy đủ trang nguồn cho 10/10 câu có đáp án, nhưng chỉ 6/10 câu đúng cả nội dung và trích dẫn. Chênh lệch này cho thấy cần kiểm tra bằng chứng ở cấp đoạn. [Báo cáo 0069](results/0069/report.json)

| Bộ đánh giá | Đúng nội dung và trích dẫn | Từ chối sai | Đạt tiêu chí khi thiếu bằng chứng |
|---|---:|---:|---:|
| [Defense 0068](results/0068/report.json), 45 câu trên 3 PDF gốc | 29/37 theo Judge, 31/37 sau khi xác minh hai lỗi chấm | 3/37 | 4/8 |
| [Generalization 0067](results/0067/report.json), 16 câu trên 4 PDF | 10/13 | 1/13 | 3/3 |
| [Holdout 0069](results/0069/report.json), 12 câu trên 3 PDF độc lập | 6/10 | 2/10 | 1/2 |

Cả ba lượt có đủ trace và 0 lỗi thực thi. Holdout có P50 5,97 giây và P95 10,03 giây. Defense và generalization được dùng để theo dõi hồi quy. Holdout được chạy sau khi chốt pipeline và nhãn, với phạm vi 12 câu trên ba PDF.

Trong 37 câu có đáp án của defense 0068, chatbot trả lời 34 câu. Sau hiệu chỉnh hai lỗi Judge, 31 câu đạt cả nội dung và trích dẫn, 3 câu trả lời chưa đạt và 3 câu từ chối sai. Các câu đã trả lời nhưng chưa đạt gồm `test-front-pocket` thiếu đơn vị theo Judge, `test-tech-operation` thiếu bậc thợ và lệch trang, `test-gbn-vs-sr` đúng nội dung nhưng thiếu trang theo nhãn. [Mẫu 0068](results/0068/samples.jsonl)

### Làm tốt

- **Tra cứu, đọc bảng, đọc hình và tính toán khi nguồn rõ.** Trên holdout, chatbot đọc đúng hai câu từ bảng chiếu sáng, tính đúng biên độ tăng gấp 100 lần và trích đúng mô tả bản đồ. [Mẫu 0069](results/0069/samples.jsonl)
- **Phân biệt các bảng có hàng trùng tên.** Khi truyền đề mục nguồn vào bước sinh và QC, bộ dev tăng từ 3/6 lên 6/6 câu đúng nội dung và trích dẫn. Ca Alabama lấy đúng hai số từ Table 2A trong lần chạy lại generalization; tổng điểm bộ này giữ ở 10/13. [Dev 0066](results/0066/report.json) · [Mẫu 0067](results/0067/samples.jsonl)
- **Dẫn nhiều đoạn cho câu hỏi có nhiều điều kiện.** Ca lắp pin mặt trời dẫn cả đoạn về hướng mái và đoạn về bóng râm. Trace lưu nguồn để rà lại từng kết luận. [Mẫu 0069](results/0069/samples.jsonl)

### Chưa làm tốt

- **Lấy đủ đoạn chứa dữ kiện.** Bốn câu có đáp án chưa đạt trong 0069 đều có đúng trang trong context cuối, nhưng thiếu đoạn cần thiết. Hai câu bị từ chối, gồm câu về chấn tiêu và câu tiếp nối về bộ điều khiển sạc. [Capture 0069](results/0069/captures/)
- **Tổng hợp đủ vế và phát hiện thiếu ý ở QC.** Trong câu tổng hợp điện mặt trời và chiếu sáng, chatbot giải thích DLC QPL nhưng bỏ vai trò của inverter. QC vẫn chấp nhận. [Mẫu 0069](results/0069/samples.jsonl)
- **Phân loại phản hồi thiếu dữ kiện.** Ca hỏi tổng số tâm chấn nêu đúng rằng PDF thiếu con số và không đoán, nhưng trả `answerFound=true` kèm nguồn nên trượt tiêu chí từ chối đã chốt. Cần theo dõi riêng lỗi trạng thái và lỗi cung cấp dữ kiện thiếu căn cứ. [Mẫu 0069](results/0069/samples.jsonl)

### Ưu tiên tiếp theo

Tách lỗi trạng thái thiếu dữ kiện khỏi lỗi trả lời sai đối tượng. Kiểm tra hành vi hiện tại trên bộ dev khác trước khi thay đổi pipeline. Nếu dùng kết quả đã xem để thiết kế bản sửa, dùng các bộ đó cho hồi quy và giữ PDF mới cho lần xác nhận sau.

- [x] Rà các ca thiếu căn cứ hiện có. Ở 0069, ca tổng số tâm chấn và ở 0070–0071, ca thời lượng tủ sấy đều diễn đạt đúng giới hạn nhưng trả `answerFound=true` kèm nguồn, trái rubric đã chốt. Ca giờ khách lên mái ở 0070 lại lấy giờ mở mái vòm để trả lời, đây là lỗi chọn sai đối tượng. [0069](results/0069/samples.jsonl) · [0070](results/0070/samples.jsonl) · [0071](results/0071/samples.jsonl)
- [ ] Chốt bộ dev nhỏ trên PDF khác gồm bốn hành vi: có dữ kiện trực tiếp, thiếu toàn phần, nguồn xác nhận giá trị không có hoặc không áp dụng, và thiếu một phần khi câu hỏi có nhiều vế. Định nghĩa kỳ vọng về nội dung, trạng thái và trích dẫn trước khi chạy. Thêm đối chứng có dữ kiện tương tự cho đối tượng khác.
- [ ] Đo riêng đúng nội dung, đúng trạng thái và nguy cơ cung cấp dữ kiện không được hỏi. Giữ kết quả lịch sử theo rubric cũ. Chỉ sửa cơ chế chung sau khi xác định lỗi lặp lại.

- [x] Chuẩn bị chunk coverage dev v1 gồm 6 câu trên 3 PDF tổng hợp mới về bảo quản phim, lấy mẫu và lịch đài quan sát. Có ca cần nhiều đoạn cùng trang, khác trang, ca một đoạn và ca thiếu dữ kiện. Nhãn gồm tài liệu, trang và cụm từ cùng xuất hiện trong đoạn. Đã xác minh cả 7 nhóm bằng chứng đều có chunk tương ứng trong index Space 22, cả ba PDF READY.
- [x] Thêm công cụ so khớp nhãn với nội dung index hiện tại, rank theo từng lượt tìm và nguồn cuối. Kết quả là đối chiếu cụm từ đã chuẩn hóa, cần đọc lại nguồn nếu parser diễn đạt tương đương hoặc tách dữ kiện qua nhiều chunk. [Công cụ rà soát](review_chunk_coverage.py)
- [x] Chạy baseline chunk coverage 0070 trên Space 22 với pipeline đã chốt. Đủ 6/6 trace Phoenix, 0 lỗi thực thi và 0 lỗi Judge. Page Hit 4/4, đúng nội dung và trích dẫn 2/4, từ chối sai 0/4. Hai câu thiếu dữ kiện đều chưa đạt. P50 5,31 giây và P95 12,05 giây. [Báo cáo 0070](results/0070/report.json)
- [x] Đối chiếu 7 nhóm dữ kiện. Cả 7 có trong index, 5 vào context cuối. Hai đoạn bị mất chứa nhiệt độ bảo quản phim và dung tích chai mẫu nước. Cả hai từng đứng hạng 1 sau RRF, tụt xuống hạng 6–7 sau reranking và bị loại khỏi top 5. Ca mẫu nước vẫn đạt Page Hit và Citation Pass vì đoạn về thời hạn giao mẫu nằm cùng trang. [Đối chiếu đoạn](results/0070/chunk_coverage.jsonl)
- [x] Rà hai ca thiếu dữ kiện. Ca tủ sấy nói đúng tài liệu không ghi thời lượng, nhưng trả `answerFound=true` nên trượt rubric. Ca hỏi giờ khách lên mái trả lịch mở vòm thay vì nêu giới hạn tiếp cận mái. [Mẫu 0070](results/0070/samples.jsonl)
- [ ] Thử thay đổi độc lập ở reranking hoặc mức cắt context. Đo độ phủ bằng chứng và độ trễ trên nhiều loại PDF, bảo đảm các ca đối chứng không đưa nhầm dữ kiện vào câu trả lời. Đánh giá riêng các lỗi trạng thái thiếu dữ kiện và nhầm đối tượng.
- [x] Mô phỏng thay ngưỡng top-k trên thứ hạng đã lưu của 0070. Top 5, 6, 7 và 8 giữ lần lượt 5/7, 6/7, 7/7 và 7/7 nhóm bằng chứng. Top 7 thêm 11 chunk duy nhất theo từng câu, tổng 517 ký tự nguồn. Trên trace 0069, cùng phép mô phỏng ước tính thêm 19 chunk và 17.126 ký tự nguồn cho cả 12 câu. Đây là số liệu ứng viên trước ngân sách cuối, chưa đo chất lượng câu trả lời hoặc độ trễ. [Đối chiếu đoạn 0070](results/0070/chunk_coverage.jsonl)
- [x] Chạy thử top 7 ở 0071 trên cùng Space 22. Trace xác nhận mức cắt 7. Độ phủ đoạn 5/7 → 7/7, nội dung và trích dẫn 2/4 → 4/4, đạt tiêu chí thiếu dữ kiện giữ 0/2. Ca mái chuyển từ trả lời nhầm sang từ chối, nhưng vẫn thiếu chi tiết chỉ dành cho nhân viên bảo trì. Tổng context 31 → 42 nguồn và 1.601 → 2.118 ký tự trên 6 câu. P50/P95 5,31/12,05 → 5,19/9,34 giây trong hai lượt đơn. Đủ 6/6 trace, 0 lỗi thực thi và Judge. [Báo cáo 0071](results/0071/report.json) · [Đối chiếu đoạn 0071](results/0071/chunk_coverage.jsonl)
- [x] Chạy top 7 trên bộ hồi quy PDF thật ở 0072. Trace xác nhận top 7 và cùng hash pipeline như 0069. Cả 12/12 trace khớp, 0 lỗi thực thi và Judge. Nội dung và trích dẫn 6/10 → 8/10, Page Hit giữ 10/10, từ chối sai giữ 2/10, ca thiếu dữ kiện đạt rubric 1/2 → 0/2. Tổng context 64 → 85 nguồn, 49.453 → 66.748 ký tự. P50/P95 5,97/10,03 → 5,28/12,70 giây giữa hai lượt đơn. [Báo cáo 0072](results/0072/report.json)
- [x] Rà các ca đổi kết quả ở 0072. Chấn tiêu, bộ điều khiển sạc và câu tổng hợp điện mặt trời–chiếu sáng đạt lại; câu phạm vi DLC bị từ chối dù trước đó đạt. Hai câu thiếu dữ kiện đều từ chối chung chung. Cần lặp lại để phân biệt ảnh hưởng của ngưỡng với dao động từng lượt. [Mẫu 0072](results/0072/samples.jsonl)
- [x] Lặp top 7 ở 0073 trên cùng bộ 0069/0072. Cùng 8/10 câu đạt cả nội dung và trích dẫn như 0072, cùng Page Hit 10/10. Từ chối sai 1/10 và thiếu bằng chứng đạt 1/2. P50/P95 6,36/18,92 giây, context 85 nguồn và 68.170 ký tự. Có 12/12 trace, 0 lỗi thực thi và Judge. Kết quả câu thiếu dữ kiện và độ trễ dao động giữa hai lượt. [Báo cáo 0073](results/0073/report.json)
- [x] Lặp top 5 ở 0074. Kết quả hai lượt top 5 là 6/10 và 6/10, hai lượt top 7 là 8/10 và 8/10. Cùng nhóm câu đạt trong mỗi ngưỡng. Top 7 khôi phục ca chấn tiêu, bộ điều khiển sạc và tổng hợp liên tài liệu, nhưng ca tra bảng phạm vi DLC trượt cả hai lượt. Từ chối sai top 5 là 2/10 và 3/10, top 7 là 2/10 và 1/10. Ca thiếu dữ kiện đạt lần lượt 1/2, 1/2 ở top 5 và 0/2, 1/2 ở top 7. Context top 7 lớn hơn khoảng 38% theo trung bình ký tự nguồn mỗi lượt. P95 top 5 là 10,03 và 13,06 giây; top 7 là 12,70 và 18,92 giây. Cả bốn lượt có đủ trace, không lỗi thực thi hay Judge, cùng hash mã và dataset. [Báo cáo 0074](results/0074/report.json)
- [x] Chuẩn bị context budget dev v1. Có 9 câu phân đều cho ba nhóm: nhiều vế, tra trực tiếp và thiếu dữ kiện. Ba PDF tổng hợp về vườn ươm, mượn thiết bị và đăng ký lớp thực hành đều READY ở Space 23. Khớp 12/12 nhóm bằng chứng với 27 chunk đã index. Chốt hash dataset `3ab063527e1a1e2773c9e07580bcd4d2e61ac736808ddd53f7d80127a9951342` và corpus `7526f01a6588c2d6c56d11c6c2742b360f531023ce4d9021ba3982a4b7feab73` trước lượt chạy.
- [x] Hoàn tất mốc top 5 ở 0075, 9/9 trace, 0 lỗi thực thi và Judge. Truy xuất đúng trang ở 6/6 câu có đáp án, giữ 8/12 nhóm đoạn. Đúng nội dung và trích dẫn 2/6, gồm tra trực tiếp 1/3 và nhiều vế 1/3. Hai ca trực tiếp từ chối sai; 3/3 ca thiếu dữ kiện đạt. Context 47 nguồn, 2.104 ký tự; P50/P95 4,02/10,86 giây. Bốn đoạn mất sau reranking có thứ hạng tốt nhất lần lượt là 9, 8, 7 và 9. [Báo cáo 0075](results/0075/report.json) · [Đối chiếu đoạn 0075](results/0075/chunk_coverage.jsonl)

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
- [x] Tạo bộ table grounding dev v1 gồm 8 câu trên ba PDF tổng hợp mới về kho hàng, cảm biến và vận tải. Có ca trùng hàng khác kỳ, khác loại phép đo hoặc đơn vị, so sánh cần hai trang, tra cứu đơn giản và ô hoặc kỳ bị thiếu. Đã xác thực bộ câu hỏi và manifest.
- [x] Đo baseline dev 0065 trên Space 20 trước khi sửa pipeline. Có 8/8 phản hồi và capture, 0 lỗi HTTP và 0 lỗi Judge. Runner trả mã 1 do 8/8 capture thiếu ID Phoenix. Page Hit 6/6, nội dung và trích dẫn đạt 3/6, từ chối sai 3/6. Trong hai câu thiếu dữ kiện, một câu từ chối đúng và một câu lấy giá trị từ bảng khác. [Báo cáo 0065](results/0065/report.json)
- [x] Rà nguồn của 0065. `blank` lấy 21 phút từ bảng tàu cho câu hỏi xe buýt, dù bảng xe buýt có ô trống và ghi chú. `condition` có số đúng nhưng thêm số từ bảng khác. `period`, `units` và `mode` đều có hàng chứa số cần dùng trong context. Với `period`, QC chỉ rõ quote thiếu căn cứ định danh kỳ Q1 và Q2. Chưa xác định được nguyên nhân đầy đủ cho `units` và `mode`. [Mẫu 0065](results/0065/samples.jsonl)
- [x] Truyền đề mục từ index theo từng nguồn vào sinh câu trả lời, QC và capture. Hướng dẫn đối chiếu bảng, kỳ, hàng, cột, đơn vị và trạng thái ô thiếu. Nội dung nguồn để kiểm tra quote giữ nguyên. 109 kiểm thử AI đạt.
- [x] Chạy lại cùng Space và dataset dev ở 0066. Nội dung và trích dẫn tăng từ 3/6 lên 6/6, từ chối sai giảm từ 3/6 xuống 0/6. Ca ô trống xác định đúng không có số liệu và dẫn đúng bảng, nhưng vẫn trả `answerFound=true` trong khi rubric yêu cầu từ chối, nên nhóm thiếu dữ kiện vẫn đạt 1/2. Có 8/8 capture cục bộ, 0 lỗi HTTP và Judge, thiếu ID Phoenix ở cả tám ca. [Báo cáo 0066](results/0066/report.json)
- [x] Chạy regression generalization 0067 trên Space 18. Có 16/16 trace Phoenix, 0 lỗi thực thi và Judge. So với 0064, nội dung và trích dẫn giữ 10/13, Page Hit giữ 13/13, từ chối sai giảm từ 2/13 xuống 1/13 và ca thiếu bằng chứng giữ 3/3. P50/P95 tăng từ 6,41/12,63 lên 7,55/16,23 giây trong hai lượt. Alabama lấy đúng số 762 và 223 từ chính hàng trang 2. Ca xu hướng nước đạt lại; ca FHR và tổng hợp nước liên tài liệu giảm; ca dung tích có trả lời nhưng sai phạm vi số liệu. [Báo cáo 0067](results/0067/report.json) · [Mẫu 0067](results/0067/samples.jsonl)
- [x] Chạy regression defense 0068 trên Space 19 với cùng dataset, corpus và index như 0063. Có 45/45 trace Phoenix, 0 lỗi thực thi và Judge. Nội dung và trích dẫn tăng 28/37 → 29/37, Page Hit 33/37 → 35/37, từ chối sai 5/37 → 3/37, ca thiếu bằng chứng đạt tiêu chí 3/8 → 4/8. P50/P95 là 5,42/13,58 giây, so với 6,05/15,64 giây ở 0063. Ca `test-balance-green` từ đạt thành từ chối sai. [Báo cáo 0068](results/0068/report.json)
- [x] Rà hai sai lệch Judge xác minh được ở 0068. `test-waist-xl` nêu rõ ngang eo cỡ XL là 44 cm, dẫn đúng trang 5; `test-packing-area` nêu đúng 35 × 31 = 1.085 cm², dẫn đúng trang 27. Điểm tự động 29/37; hiệu chỉnh riêng hai ca này thành 31/37, so với 29/37 sau hiệu chỉnh một ca ở 0063. Hai lượt giữ nguyên báo cáo tự động. [Mẫu 0068](results/0068/samples.jsonl)
- [x] Chốt pipeline của 0068 trước lần xác nhận độc lập. SHA-256 mã pipeline `5e64b820e2383c74ba3a5d12919d604eeccd04d63dca40c276defd69a1ff2061`. Dùng defense và generalization v1 cho hồi quy vì kết quả của các bộ này đã được xem để định hướng cải tiến.
- [x] Chốt independent holdout v1 gồm 12 câu tiếng Việt, 10 có đáp án và 2 thiếu toàn phần, trên 9 trang trích nguyên bản từ 3 PDF về động đất, điện mặt trời và chiếu sáng. Đối chiếu nhãn với các trang PDF và kiểm tra thứ tự trang trích. Dataset hash `c235c2d58d1fa8b9b12065161462b6a4ab37e83933a5b8ee5fba020a31ca1daa`, corpus hash `46ac7ee8424604fdb3af29681f41499af073d4aaad306b90157576a629f80e54`. Phạm vi chỉ gồm các trang đã trích.
- [x] Chạy một lượt xác nhận 0069 trên Space 21 với pipeline và nhãn đã chốt. Có 12/12 trace Phoenix, 0 lỗi thực thi và 0 lỗi Judge. Đúng nội dung và trích dẫn 6/10, Page Hit 10/10, từ chối sai 2/10, đạt tiêu chí thiếu bằng chứng 1/2. P50 5,97 giây, P95 10,03 giây. [Báo cáo 0069](results/0069/report.json)
- [x] Rà 12 đáp án và giữ điểm theo rubric đã chốt. Bốn câu có đáp án chưa đạt đều có trang kỳ vọng trong context cuối, nhưng các đoạn được chọn không chứa đầy đủ căn cứ trực tiếp. Hai ca bị từ chối; hai ca còn lại qua QC với nội dung hoặc trích dẫn thiếu. Ca hỏi tổng số tâm chấn diễn đạt đúng giới hạn và không đoán số, nhưng không đạt vì trả `answerFound=true` kèm nguồn trong khi rubric yêu cầu từ chối. [Mẫu 0069](results/0069/samples.jsonl)
- [ ] Nếu phát triển tiếp dựa trên lỗi 0069, dùng báo cáo cũ làm mốc tham khảo và tạo ca dev khác để xác định bước đầu tiên làm mất đoạn chứa dữ kiện và đo độ phủ theo đoạn trước khi thay đổi pipeline. Giữ thêm một bộ độc lập cho lần xác nhận sau.
- [x] Dùng generalization v1 làm bộ hồi quy sau khi phân tích lỗi và chạy lại ở 0067.
