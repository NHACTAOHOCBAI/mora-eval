# Checklist khắc phục benchmark và pipeline RAG

**Ưu tiên hiện tại là giữ đúng hàng và cột khi tổng hợp hai bảng.** Mốc test mới 0046 đạt 9/12 theo báo cáo tự động và 10/12 sau khi rà lại ca DMA bị Judge bác nhầm. Ca bảng cân đối mất đúng chunk chứa hàng cần tìm dù Page Hit đạt; một ca từ chối còn chung chung. [Báo cáo 0046](results/0046/report.json)

## Đánh giá pipeline hiện tại

| Hạng mục | Làm tốt | Chưa làm tốt hoặc cần kiểm chứng |
|---|---|---|
| Truy xuất | 0018 có trang bằng chứng cho 36/37 câu có đáp án. 0022 và 0024 dẫn đúng trang 21 ở ca phân tầng lưu trữ. | Trang 21 từng bị loại sau reranking. Trace 0023 và 0030 xác nhận `rrf_text_coverage` giữ đoạn chữ ở ca thiếu thời lượng; còn cần kiểm tra ca trả lời có trích dẫn. |
| Đọc bảng | 0024 ghi `verified_value` cho hàng Nắp túi trước, cột Số lượng, giá trị 2. Kiểm thử hồi quy phát hiện giá trị 1 bị lấy nhầm từ hàng gần tên. | Cần kiểm tra thêm câu hỏi nhiều hàng và cách diễn đạt mơ hồ giữa số lượng của một hàng với tổng số dòng. |
| Tổng hợp và trích dẫn | 0018 có 32/37 câu đạt cả nội dung và trích dẫn. 0024 trả lời đủ hai vế so sánh ACK. | 0018 có ca đủ nguồn nhưng bỏ sót vế Selective Repeat. 0024 dẫn trang 19 trong khi nhãn yêu cầu trang 17. Cần xác minh hai trang có hỗ trợ cùng kết luận hay không. |
| Thiếu bằng chứng | 0019 và 0020 đều trả đúng trạng thái và để trống trích dẫn ở 3/3 ca. Nội dung từ chối đạt Judge tăng từ 0/3 lên 2/3. Rà soát thủ công chấp nhận ca 5XL còn lại. | 0018 chỉ đạt Judge ở 2/8 ca thiếu căn cứ. Cần kiểm tra thêm lời từ chối cụ thể, trạng thái phản hồi và nguy cơ từ chối sai. |
| Độ trễ và QC | Trace phân rã được thời gian truy xuất, sinh và QC. 0023 đạt 3/3, mỗi ca sinh một lần. | P95 của 0018 là 31,36 giây. Cả truy xuất nhiều vòng và retry có thể làm chậm phản hồi. Các ca 0023 chưa kích hoạt retry để đo lợi ích của lần sinh thứ hai. |
| Đánh giá tự động | 0018 đạt 34/45 theo Judge, có 45/45 trace và độ phủ riêng cho mỗi metric RAGAS. | Rà soát phát hiện lỗi chấm phép tính ở 0018 và lỗi khớp chủ đề từ chối ở 0020. Hiệu chỉnh riêng phép tính cho kết quả rà soát 35/45 ở 0018. |

Nguồn đối chiếu gồm [test 0018](results/0018/report.json), [dev 0019](results/0019/report.json), [dev 0020](results/0020/report.json), [dev 0022](results/0022/report.json), [dev 0023](results/0023/report.json) và [dev 0024](results/0024/report.json).

## Thứ tự cải thiện và tiêu chí đạt

### Ưu tiên hiện tại — Đánh giá trên câu hỏi mới

- [x] Chốt `golden_holdout_v2.jsonl` trước khi chạy, gồm 3 ca tổng hợp nhiều nguồn hoặc trang, 3 ca bảng, 2 ca thiếu một phần, 3 ca thiếu toàn phần và 1 ca trực tiếp. Rà câu hỏi với các bộ hiện có, đối chiếu đáp án và từng nhóm trang với 3 PDF. `validate` đạt 12 ca. SHA-256 `539fe856ee55c050564c01cc33fbc64dbecffeca0d8133cab01d5aa3d6491f01`. [Bộ test](datasets/golden_holdout_v2.jsonl)
- [x] Ghi mốc 0046 trên bộ test v2 đã chốt hash. Đủ 12/12 trace, 0 lỗi thực thi và 0 lỗi Judge. Có 9/9 câu có đáp án được trả lời, Page Hit 9/9, trích dẫn 8/9 và cả nội dung lẫn trích dẫn đạt 7/9 theo Judge. Trong 3 ca thiếu toàn phần, cả 3 từ chối đúng trạng thái, trích dẫn rỗng; 2/3 giải thích đúng dữ kiện thiếu. P50 6,38 giây và P95 15,16 giây. [Báo cáo 0046](results/0046/report.json)
- [x] Rà điểm theo từng ca. `holdout-dma-threshold` đã nêu DMA và nói rõ slide thiếu ngưỡng tính bằng byte, đúng tiêu chí; Judge bác nhầm vế thứ hai. Sau rà soát theo tiêu chí đã chốt, đạt 8/9 nội dung và trích dẫn ở ca có đáp án, 2/3 nội dung từ chối, tổng 10/12. Hai câu bảng vẫn qua tiêu chí số đo nhưng tự gắn cỡ M cho dòng không ghi cỡ riêng trong PDF; theo dõi riêng chất lượng bảng được index. [Mẫu 0046](results/0046/samples.jsonl) · [PDF trang 5](../mora-data/doc_tech.pdf)
- [ ] Ưu tiên truy xuất đúng chunk bảng. Ca khuyên chỉnh cữ dây cần trang 8 và hàng Thực nhận 28.710 ở trang 9. Bảng `doc_78_p9_tbl_25` có trong ứng viên nhưng tụt hạng 17 và 13 ở hai lượt rerank. Context chỉ giữ `doc_78_p9_chk_24` chứa thông tin hồ sơ, nên Page Hit vẫn đạt dù không có hàng cần tìm. Tạo ca dev riêng để kiểm tra giữ đủ nguồn theo từng vế và rà điều kiện planner dừng ở `enough_evidence`. [Trace khuyên chỉnh cữ dây](results/0046/captures/holdout-adjuster-stock.json)
- [ ] Cải thiện lời từ chối cho câu hỏi vị trí trường trong header. Ca Go-Back-N trả đúng trạng thái nhưng câu từ chối chung chung; trace ghi `ungrounded_topic`. Kiểm tra cách giữ cụm vị trí bit bắt đầu của trường số thứ tự, đồng thời bác đối chứng lấy độ dài k bit làm vị trí. [Trace vị trí bit](results/0046/captures/holdout-seq-field-physical-offset.json)
- [ ] Thêm replay Judge cho câu trả lời một phần về DMA và đối chứng đoán ngưỡng byte. Dùng ca dev để triển khai các bản sửa, giữ bộ test v2 và báo cáo 0046 làm mốc đối chiếu.

### 1. Tổng hợp đủ từng vế và kiểm tra trích dẫn

- [x] Bổ sung hướng dẫn QC và hai ca timeout. Ở 0028, cả hai ca đạt nội dung, ca trả lời một phần cũng đạt trích dẫn. [Kết quả 0028](results/0028/samples.jsonl)
- [x] Đối chiếu trang 13, 17 và 19 của PDF với trích dẫn 0028. Trang 19 ghi `pkt 2 timeout` và `send pkt2 (but not 3,4,5)`, trực tiếp minh họa phạm vi gửi lại của Selective Repeat. Chấp nhận trang 17 hoặc 19 trong nhóm Selective Repeat và vẫn yêu cầu trang 13 cho Go-Back-N. Áp dụng nhãn mới lên các trích dẫn đã lưu cho kết quả 5/5 trích dẫn. [PDF gốc](../mora-data/doc_table.pdf) · [Mẫu 0028](results/0028/samples.jsonl)
- [x] Chạy lại P3.4 ở 0029. Judge đạt 5/5 cả nội dung và trích dẫn, 0 lỗi; Page Hit và trace khớp 5/5. Ca timeout đủ hai vế dẫn trang 13, 17 và 19. Ca timeout một phần nêu hành động gửi lại, chỉ rõ tài liệu thiếu giá trị timeout cố định và phân biệt với 8 microgiây truyền gói. [Báo cáo](results/0029/report.json) · [Phản hồi](results/0029/samples.jsonl)

### 2. Xử lý thiếu bằng chứng nhất quán

- [x] Mở rộng bộ dev thiếu bằng chứng từ 6 lên 10 ca. Cặp phạm vi giữ nguyên câu hỏi về cỡ L và dung sai, chỉ đổi tài liệu từ bảng PEACH1602 sang slide mạng. Cặp kích thước đổi cỡ XL thành 5XL. Trang 5 có L = 24 cm, XL = 26 cm và 2XL = 28 cm; ca 5XL phải giữ số đo L và nêu phần thiếu. [Bộ dev](datasets/golden_missing_evidence_dev_v1.jsonl) · [Bảng gốc](../mora-data/doc_tech.pdf)
- [x] Rà 0030. Có 6/6 ca đạt nội dung và trích dẫn theo Judge, 4/4 ca thiếu căn cứ trả đúng trạng thái và để trống trích dẫn, 3/4 lời từ chối đạt yêu cầu nội dung, 10/10 trace khớp và 0 lỗi Judge. Cặp L/XL và L/5XL đạt; ca 5XL giữ số đo 24 cm cho L và nêu rõ bảng chỉ tới 2XL. `executionPassed=true`; cờ `smokePassed` chỉ áp dụng cho bộ 5 ca. [Báo cáo](results/0030/report.json) · [Phản hồi](results/0030/samples.jsonl)
- [x] Sửa lời từ chối dự phòng cho yêu cầu trực tiếp hỏi số đo. Ca 0030 đi vào nhánh `unknown`; bộ trích cụm chủ đề trước đây bỏ qua câu có từ «và». Nhánh mới giữ nguyên cụm số đo, cỡ, mã sản phẩm và dung sai từ câu hỏi sau khi kiểm tra tính hợp lệ. 124 kiểm thử AI đạt, gồm ca tái hiện 0030 và các đầu vào mơ hồ hoặc không hợp lệ. [Trace 0030](results/0030/captures/p33-scope-size-missing.json)
- [x] Rà 0031. Giữ 6/6 ca đạt nội dung và trích dẫn, 4/4 ca từ chối đúng trạng thái, 10/10 trace và 0 lỗi Judge. Nội dung từ chối đạt 2/4 theo Judge. Ca 5XL vẫn nêu đúng số đo thiếu; Judge lại đánh dấu sai chủ đề dù câu trả lời giữ nguyên cụm đã đạt ở 0030. Đưa ca này vào kiểm tra hồi quy Judge. [Báo cáo](results/0031/report.json) · [Phản hồi](results/0031/samples.jsonl)
- [x] Ca sai phạm vi 0031 vẫn dùng lời từ chối chung với `topicError=unsafe_topic`. Mở rộng bước trích lại chủ đề từ câu hỏi khi cụm do mô hình đưa ra không hợp lệ, kể cả với lý do ngoài phạm vi hoặc bằng chứng mơ hồ. Giữ lý do đã nhận diện và bỏ cụm bị bác. 124 kiểm thử AI đạt. [Trace](results/0031/captures/p33-scope-size-missing.json)
- [x] Chạy lại bộ dev ở 0032. Đạt 6/6 câu trả lời đúng nội dung và trích dẫn, 4/4 lời từ chối đúng nội dung theo Judge, 10/10 trace khớp và 0 lỗi Judge. Ca sai phạm vi nêu chiều dài áo yếm trước cỡ L và dung sai, có `answerFound=false`, trích dẫn rỗng và trace `out_of_scope`. Ca 5XL đạt ngay theo Judge. [Báo cáo](results/0032/report.json) · [Mẫu](results/0032/samples.jsonl)
- [ ] Kiểm tra giữ mã sản phẩm khi câu hỏi phân biệt nhiều mã. 0032 có lời từ chối cụ thể nhưng hai ca L và 5XL vẫn lược PEACH1602. Trace ghi `fallbackUsed=false` cho cả hai; lượt này kiểm chứng đường phản hồi thông thường, còn nhánh lấy lại chủ đề từ câu hỏi đã được kiểm thử cục bộ. [Trace ca sai phạm vi](results/0032/captures/p33-scope-size-missing.json)

### 3. Tăng độ tin cậy của Judge và kiểm tra bảng

- [x] Kiểm tra hồi quy lời từ chối 5XL từ 0031. Khi Judge báo sai chủ đề, bộ chấm xác minh cụm trích dẫn, đúng số đo, cỡ, mã sản phẩm và cấu trúc câu nêu giới hạn nguồn. Đối chứng sai cỡ, sai mã, sai số đo và ngoại suy đều bị bác. Kiểm tra lại phản hồi lưu sẵn cho 3/4 lời từ chối đạt, báo cáo 0031 vẫn ghi 2/4. 30 kiểm thử eval đạt. [Phản hồi 0031](results/0031/samples.jsonl)
- [x] Thêm chế độ `verify_judge.py --answers` để chấm lại nguyên văn phản hồi phép tính 0018 và ca phân tầng lưu trữ 0028, kèm phương án đúng tương đương và đối chứng sai kết quả, sai đơn vị, thiếu hoặc thay sai tiêu chí lưu trữ. Chế độ mặc định vẫn kiểm tra lời từ chối. [Script](verify_judge.py)
- [x] Chạy Judge thực trên 8 biến thể, mỗi biến thể 5 lần. Replay đạt 30/40, không có lỗi Judge hay lỗi định dạng. Ca lưu trữ đạt 20/20. Ca diện tích đạt 10/20: bác đúng cả 10 lượt sai kết quả hoặc đơn vị, nhưng bác nhầm cả 10 lượt đúng, gồm dạng 1.085 cm² và 1085 cm². [Tổng hợp](results/replays/judge-answers-20261219-122615-939144/review.json) · [Chi tiết](results/replays/judge-answers-20261219-122615-939144/controls.jsonl)
- [x] Kiểm tra trực tiếp tiêu chí đơn là phép nhân số nguyên tính diện tích khi phản hồi có phương trình rõ ràng. Đối chiếu toán hạng, tích và đơn vị, hỗ trợ dấu chấm phân cách hàng nghìn và chữ đậm Markdown. Các câu ngoài mẫu tiếp tục qua Judge. Kiểm tra lại ca diện tích đã lưu đạt 20/20 qua đúng đường chấm benchmark, không gọi API. 32 kiểm thử eval đạt. [Bộ chấm](run_benchmark.py)
- [x] Replay mới đạt 40/40, tăng từ 30/40. Phép tính diện tích đạt 20/20 bằng kiểm tra trực tiếp, ca phân tầng lưu trữ đạt 20/20 qua Judge. Cả 40 lượt không có lỗi Judge hoặc lỗi định dạng. [Tổng hợp](results/replays/judge-answers-20261219-123051-745322/review.json) · [Chi tiết](results/replays/judge-answers-20261219-123051-745322/controls.jsonl)
- [x] Sửa nhận diện yêu cầu đếm dòng trước khi xác thực từng ô. Câu đếm có thể nhắc đủ tên hàng và cột nhưng cần đếm trên bảng, nên được chuyển sang QC thông thường. 125 kiểm thử AI đạt, gồm kiểm thử luồng đếm và ca tên hàng lồng nhau. [Bộ xác thực](../mora-ai/app/services/table_validation.py) · [Kiểm thử](../mora-ai/tests/test_table_validation.py)
- [x] Chạy bộ dev bảng ở 0033. Đạt 3/3 nội dung và trích dẫn trang 14, 3/3 trace, 0 lỗi Judge. Ca một hàng xác thực đúng ô Nắp túi trước = 2 (`verified_value`). Ca hai hàng trả 1 và 2 (`ambiguous_target`), ca đếm trả 7 dòng (`derived_or_comparison`). Cả hai ca tổng hợp chuyển qua QC và đạt ngay lần đầu. [Báo cáo](results/0033/report.json) · [Trace](results/0033/captures/)

### 4. Kiểm chứng truy xuất và giảm độ trễ

- [x] Ghi mốc độ trễ P3.4. P50 tăng từ 9,69 giây ở 0028 lên 10,31 giây ở 0029 và P95 tăng từ 11,05 lên 16,86 giây. Mỗi lượt chỉ có 5 ca, cần thêm lượt đo và đối chiếu trace trước khi kết luận nguyên nhân. [0028](results/0028/report.json) · [0029](results/0029/report.json)

- [x] Tái hiện ca lưu trữ 0018 từ thứ hạng trong trace. Quy tắc giữ nguồn đưa trang 21 từ hạng rerank 8 vào context, đồng thời giữ trang 22. Trong trace thật của 0023 và 0030, 4/5 kết quả đầu là sơ đồ và `rrf_text_coverage` giữ đoạn trang 6 ở hạng 8 cho ca thiếu thời lượng rdt3.0. Đoạn này có trong nguồn cuối; hai ca thiếu giá trị vẫn từ chối đúng và để trống trích dẫn. [Trace 0018](results/0018/captures/test-storage-criteria.json) · [Trace 0023](results/0023/captures/p35-rdt-missing.json) · [Trace 0030](results/0030/captures/p33-rdt-missing.json)
- [x] Chạy P3.5 ở 0034. Hai ca trả lời đúng nội dung và trích dẫn, một ca từ chối đúng, một ca từ chối sai; Page Hit 3/3, trace khớp 4/4, Judge không lỗi. Ca ACK đến muộn đạt và dẫn trang 6. Đoạn chữ trang 6 đứng hạng 2 sau rerank và được giữ theo thứ hạng. Ca thiếu thời lượng mới kích hoạt `rrf_text_coverage` và giữ đoạn trang 6 trong context. [Báo cáo](results/0034/report.json) · [Trace ACK muộn](results/0034/captures/p35-rdt-delayed-ack.json)
- [ ] Tìm ca có đáp án kích hoạt `rrf_text_coverage`. Xác nhận đoạn được giữ có trong nguồn cuối và được dùng để trả lời với trích dẫn phù hợp.
- [x] Sửa phạm vi QC và hướng dẫn sinh câu trả lời. 0034 đã lấy đủ đoạn I/O trang 15 và Selective Repeat trang 19, nhưng QC yêu cầu thêm bộ định thời bên gửi và bác hai lần. Hướng dẫn mới chỉ bắt buộc cơ chế hoặc điều kiện liên quan trực tiếp đến chủ thể và hành động của vế được hỏi. Ca lịch sử mất 13,05 giây cho lần sinh/QC thứ hai và vẫn bị từ chối. 126 kiểm thử AI đạt, gồm kiểm tra luồng với QC giả lập cho câu đủ ý, thiếu vế và thiếu trích dẫn. [Trace bộ đệm 0034](results/0034/captures/p35-buffer-comparison.json) · [Kiểm thử](../mora-ai/tests/test_evaluator_scope.py)
- [x] Chạy lại P3.5 với QC thực ở 0035. Đạt 4/4: 3/3 câu có đáp án đúng nội dung và trích dẫn, 1/1 từ chối đúng, 4/4 trace và 0 lỗi Judge. Ca bộ đệm dẫn đúng hai tài liệu, đặt sự kiện nhận pkt2 ở đúng vế bên nhận, QC chấp nhận ngay lần đầu. Độ trễ ca bộ đệm từ 27,19 giây xuống 11,41 giây giữa hai lượt. P95 của bộ 4 ca từ 27,19 xuống 22,77 giây. [Báo cáo](results/0035/report.json) · [Trace bộ đệm](results/0035/captures/p35-buffer-comparison.json)
- [x] Rà ca ACK muộn 0035: trang 4 đã có yêu cầu bộ định thời, trang 6 có ví dụ gửi lại pkt1 và phát hiện trùng. Lần đầu QC yêu cầu nêu hoặc dẫn trực tiếp bộ định thời; lần sinh và QC thứ hai tốn 6,94 giây. Hướng dẫn lần sinh đầu giờ yêu cầu gọi tên phương tiện thiết yếu của đúng vế và dẫn chính dòng yêu cầu cùng đoạn mô tả hành động. Câu chỉ hỏi bên nhận vẫn bám sự kiện bên nhận. 127 kiểm thử AI đạt, gồm kiểm thử đầu vào lần sinh đầu và hai trích dẫn với mô hình giả lập. [Trace ACK muộn](results/0035/captures/p35-rdt-delayed-ack.json) · [Kiểm thử](../mora-ai/tests/test_evaluator_scope.py)
- [x] Xác nhận lượt đầu sau bản sửa ở 0036. Giữ 4/4 chất lượng, 4/4 trace và 0 lỗi Judge. Ca ACK muộn nêu bộ định thời và dẫn trang 4, 6 ngay lần sinh đầu; thời gian phản hồi từ 22,77 giây ở 0035 xuống 11,58 giây. Cả 4 ca chỉ sinh một lần. P95 của bộ 4 ca từ 22,77 xuống 11,77 giây. [Báo cáo 0036](results/0036/report.json) · [Trace ACK muộn](results/0036/captures/p35-rdt-delayed-ack.json)
- [x] Thêm so sánh nhiều lượt vào `review_latency.py`. Công cụ đối chiếu nội dung, nguồn và độ trễ từng ca, đánh dấu thay đổi context theo danh sách chunk có thứ tự và kiểm tra bộ dữ liệu, corpus cùng cấu hình ghi trong báo cáo. Chạy đối chiếu 0034–0036 cho thấy số ca qua QC lần đầu là 0/3, 2/3 và 3/3; tổng số lần sinh lại là 3, 1 và 0. Đây là ba phiên bản khác nhau của pipeline. [Công cụ](review_latency.py)
- [x] Lặp P3.5 ở 0037 và 0038. So với 0036, các lượt có cùng hash bộ dữ liệu, corpus và cấu hình ghi trong báo cáo; danh sách chunk thay đổi nhưng cả ba lượt vẫn có Page Hit 3/3. Theo thứ tự 0036–0038, chất lượng là 4/4, 3/4, 4/4; QC qua lần đầu 3/3, 2/3, 3/3; retry 0, 1, 0; P95 11,77, 25,33, 14,38 giây. Ca ACK muộn qua ngay lần đầu cả ba lượt và dẫn trang 4, 6, với độ trễ 11,58, 10,08 và 10,53 giây. [0036](results/0036/report.json) · [0037](results/0037/report.json) · [0038](results/0038/report.json)
- [x] Sửa cách tạo và sửa lại trích dẫn sau lỗi 0037. Khi hai đoạn rời hỗ trợ một vế, hướng dẫn sinh hai mục trích riêng dù cùng sourceId. Khi retry, giữ đoạn đã xác thực nếu vẫn hỗ trợ câu trả lời và thêm mục mới cho phần thiếu. Phản hồi retry giữ nguyên văn các trích dẫn ngắn thay vì cắt dở câu. Kiểm thử tái hiện trích dẫn ghép bị bác và hai đoạn nguyên văn được chuyển tiếp đến QC; 129 kiểm thử AI đạt. [Trace 0037](results/0037/captures/p35-buffer-comparison.json) · [Kiểm thử](../mora-ai/tests/test_citation_validation.py)
- [x] Chạy lượt đầu sau bản sửa trích dẫn ở 0039. Đạt 4/4, khớp 4/4 trace và 0 lỗi Judge; cả 4 ca chỉ sinh một lần. Ca bộ đệm có 3/3 đoạn trích được xác thực ngay lần đầu, gồm hai đoạn riêng ở trang 15 và một đoạn nguyên văn đủ ý ở trang 19. QC chấp nhận, thời gian phản hồi 10,28 giây so với 25,33 giây ở 0037 và 14,38 giây ở 0038. Ca ACK muộn tiếp tục đạt ngay lần đầu. [Báo cáo 0039](results/0039/report.json) · [Trace bộ đệm](results/0039/captures/p35-buffer-comparison.json)
- [x] Lặp sau bản sửa trích dẫn ở 0040 và 0041. Cả hai lượt đạt 4/4, đủ trace và 0 lỗi Judge. Ca bộ đệm dẫn đúng trang 15 và 19 cả hai lượt. 0040 qua ngay lần đầu trong 10,31 giây; 0041 qua sau retry trong 17,52 giây. Ca ACK muộn tiếp tục đạt ngay lần đầu ở cả hai lượt. [0040](results/0040/report.json) · [0041](results/0041/report.json)
- [x] Sửa lỗi viết hoa đầu đoạn trích ở 0041. Bộ xác thực ưu tiên khớp nguyên văn; nếu khác duy nhất chữ hoa/thường đầu một từ văn xuôi, khớp cả phần còn lại và trả lại cách viết đúng từ nguồn. Kiểm tra lại đoạn bị bác ở lần hai trong trace 0041 thành công. Các đối chứng đoạn ghép, sai số gói, sai chữ bên trong và sai nguồn vẫn bị bác. 130 kiểm thử AI đạt. [Bộ xác thực](../mora-ai/app/services/document_context.py) · [Trace 0041](results/0041/captures/p35-buffer-comparison.json)
- [x] Chạy P3.5 với bản sửa viết hoa ở 0042. Đạt 4/4, đủ 4 trace và 0 lỗi Judge. Ca bộ đệm trả đúng và dẫn trang 15, 19 sau hai lần sinh, mất 28,23 giây. Lần đầu chỉ 2/4 trích dẫn qua xác thực, QC bác vì thiếu bằng chứng trực tiếp; lần hai 5/5 đoạn được xác thực và QC chấp nhận. [Báo cáo 0042](results/0042/report.json) · [Trace bộ đệm](results/0042/captures/p35-buffer-comparison.json)
- [x] Hồi quy hai lỗi định dạng 0042. Bộ xác thực chỉ bỏ qua một tiền tố dấu gạch đầu dòng thêm vào trước chữ khi phần còn lại là đoạn liên tiếp khớp nguyên văn trong đúng nguồn. Phát lại hai đoạn bị bác ở lần đầu cho thấy S6 trang 19 được khôi phục, còn S2 trang 15 ghép hai dòng rời vẫn bị bác. Giữ hướng dẫn tách dòng rời thành các mục trích dẫn riêng và không xử lý dấu âm như dấu đầu dòng. 131 kiểm thử AI đạt. [Bộ xác thực](../mora-ai/app/services/document_context.py) · [Trace 0042](results/0042/captures/p35-buffer-comparison.json)
- [x] Chạy P3.5 ở 0043 và 0044. Cả hai đạt 4/4, đủ trace và 0 lỗi Judge. Ca bộ đệm dẫn trang 15 và 19 trong cả hai lượt. 0043 qua ngay lần đầu trong 12,81 giây. 0044 sinh lại một lần và hoàn tất trong 17,89 giây: trang 19 hợp lệ ngay lần đầu, nhưng đoạn trang 15 ghép hai dòng không liền nhau, khiến thiếu tài liệu bắt buộc và dừng trước QC. Lần hai cả 4 đoạn đều hợp lệ. [0043](results/0043/report.json) · [0044](results/0044/report.json) · [Trace 0044](results/0044/captures/p35-buffer-comparison.json)
- [x] Tách đoạn ghép ở 0044 theo dấu phân cách gạch đầu dòng khi mỗi phần khớp trọn một dòng trong cùng đoạn nguồn, đúng thứ tự và có sourceId rõ ràng. Chuyển các đoạn riêng cho QC kiểm tra nội dung; nếu có phần sai, rút ngắn hoặc đảo thứ tự thì bác cả mục trích dẫn. Phát lại đoạn S1 ở 0044 đã tách thành hai trích dẫn hợp lệ trang 15. Trace ghi `split_fragments_added` để nhận diện trường hợp này. 132 kiểm thử AI đạt. [Bộ xác thực](../mora-ai/app/services/document_context.py) · [Trace 0044](results/0044/captures/p35-buffer-comparison.json)
- [x] Chạy lại P3.5 ở 0045. Đạt 4/4, đủ 4 trace và 0 lỗi Judge; cả bốn ca chỉ sinh một lần. Ca bộ đệm dẫn trang 15 và 19, trace ghi `split_fragments_added=1`, 3 mục đề xuất thành 4 đoạn hợp lệ và 0 đoạn bị bác. QC chấp nhận ngay lần đầu. Ca bộ đệm mất 11,05 giây ở 0045 so với 17,89 giây ở 0044. [Báo cáo 0045](results/0045/report.json) · [Trace bộ đệm](results/0045/captures/p35-buffer-comparison.json)
- [x] Ghi chi phí retry ở 0034. Lần sinh và QC thứ hai mất 6,82 giây ở câu so sánh ACK và 5,66 giây ở câu ACK muộn, cả hai được QC chấp nhận ở lần hai. Không có vòng truy xuất bổ sung trong 0034. [Trace](results/0034/captures/)
- [x] Mở rộng công cụ đọc trace để thấy số sơ đồ trong top rerank, đoạn được cứu có vào nguồn cuối hay không, trang trích dẫn, thời gian từng vòng và từng lần sinh/QC. Trace 0018 đo lần sinh và QC thứ hai của ca lưu trữ là 12,82 giây, vẫn thiếu ý theo Judge. Ca đối chiếu bộ đệm có vòng truy xuất thứ hai 7,95 giây. Đây là mốc lịch sử theo từng ca. [Công cụ](review_latency.py)
- [ ] Đo riêng lần sinh thứ hai và vòng truy xuất bổ sung. Với ca có retry, lưu cả hai phản hồi trong trace đánh giá, chấm cùng tiêu chí và ghi số ý hoặc trích dẫn được khôi phục cùng thời gian phát sinh. So sánh phiên bản trên cùng bộ ca trước khi chỉnh chính sách retry. Tiêu chí cải thiện là giảm độ trễ mà vẫn giữ kết quả nội dung, trích dẫn và trạng thái trong kiểm tra hồi quy.

## Cách xác nhận sau cải tiến

- Với mỗi đợt sửa, chạy các ca dev nhắm đúng lỗi rồi chạy lại bộ 15 câu dev. Đối chiếu từng thay đổi với trace và ghi mọi bất đồng Judge cần rà soát.
- Dùng 0018 làm mốc test độc lập đầu tiên. Sau khi chốt cấu hình mới, dùng tập câu hỏi chưa tham gia phát triển để đánh giá độc lập.

## Mốc dev sau P2.6

| Chỉ số | [0016](results/0016/report.json) | [0017](results/0017/report.json) |
|---|---:|---:|
| Judge | 15/15 | 15/15 |
| Đúng cả nội dung và trích dẫn | 12/12 | 12/12 |
| Từ chối đạt Judge | 3/3 | 3/3 |
| Page Hit / Answer Rate | 100% / 100% | 100% / 100% |
| Hỏi lại không cần thiết | 0/12 | 0/12 |
| Trace khớp | 15/15 | 15/15 |
| Mẫu được chấm cho mỗi metric RAGAS | 12/12 | 12/12 |
| Faithfulness | 82,64% | 84,17% |
| Answer Relevancy | 50,54% | 46,17% |
| Answer Relevancy Vi | 65,71% | 66,50% |
| Context Precision | 87,77% | 91,19% |
| Context Recall | 100% | 100% |
| P50 / P95 (giây) | 9,593 / 13,906 | 8,953 / 12,797 |

[RAGAS 0016](results/0016/ragas_report.json) và [RAGAS 0017](results/0017/ragas_report.json) cùng đo trên 15 câu dev lặp lại. Faithfulness cả hai lượt dưới mốc theo dõi 85%. Đối chiếu riêng hai phiên bản Answer Relevancy. Dùng 0017 làm mốc dev gần nhất khi so với test.

## Kiểm tra độ ổn định trước P2.6

| Chỉ số | 0013 | 0014 | 0015 |
|---|---:|---:|---:|
| Đúng cả nội dung và trích dẫn | 12/12 | 12/12 | 9/12 |
| Page Hit | 12/12 | 12/12 | 9/12 |
| Trả lời trên toàn bộ câu có đáp án | 12/12 | 12/12 | 10/12 |
| Chấm RAGAS trên câu có đáp án | 12/12 | 12/12 | 10/12 |
| Faithfulness | 74,31% | 87,64% | 83,33% |
| Answer Relevancy Vi | 70,87% | 71,19% | 68,16% |
| Context Precision | 86,03% | 87,36% | 82,26% |
| Context Recall | 100% | 100% | 100% |
| P50 / P95 (giây) | 7,750 / 11,109 | 8,657 / 11,750 | 7,656 / 19,625 |

0015 có hai câu yêu cầu làm rõ trước truy xuất. Báo cáo gốc loại chúng khỏi mẫu số Answer Rate. Bảng trên tính lại từ samples.jsonl. RAGAS bỏ qua hai câu này ở cả 5 metric. Trên 10 câu chấm chung, trung bình ± độ lệch chuẩn mẫu qua ba lượt là Faithfulness 82,22 ± 7,56%, Answer Relevancy 51,16 ± 1,67%, bản tiếng Việt 70,26 ± 1,82%, Context Precision 84,43 ± 2,58% và Context Recall 100 ± 0%.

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
- [x] [0010](results/0010/samples.jsonl) đạt 15/15 theo Judge, 12/12 đúng nội dung và trích dẫn, 3/3 từ chối đúng, 15/15 trace. Cả 15 câu sinh một lần. rdt2.2 trả ACK0, trích nhánh phải trang 2 trong 6,859 giây, giảm từ hai lần sinh và 19,235 giây ở 0009.

## P2 — Kiểm chứng và cải thiện RAGAS

### P2.1 — Kiểm chứng độ ổn định RAGAS

- [x] [Điểm 0010](results/0010/ragas_samples.jsonl) cho thấy chỉ rdt2.2 mất Recall (0), Faithfulness cũng bằng 0. Capture có S6 trái ACK1 và S7 phải ACK0. Runner cũ chỉ gửi text, làm mất vị trí. Chưa xác định mức ảnh hưởng tới điểm.
- [x] Giữ diagramPosition cho cả hai nhánh trong context RAGAS, giữ nguyên thứ tự và nội dung nguồn. Báo cáo mới ghi contextFormat. [verify_ragas.py](verify_ragas.py) đã tạo thử 6 bộ đầu vào. Kiểm thử offline đạt 23/23 với phản hồi LLM mô phỏng.
- [x] [Replay 0010](results/replays/ragas-0010-20261214-191924-288367/summary.json) bằng `eval/verify_ragas.py` có 60/60 phép chấm hợp lệ. Điểm từng cấu hình giống nhau cả 5 lần. Context Recall đều 1, kể cả rdt2.2 bản gốc từng nhận 0 trong 0010. Thêm nhãn vị trí không đổi điểm.
- [x] Đối chiếu [lý do](results/replays/ragas-0010-20261214-191924-288367/scores.jsonl) với [đầu vào](results/replays/ragas-0010-20261214-191924-288367/inputs.json). Faithfulness rdt2.2 bằng 0 ở cả hai dạng. Lượt đầu viện dẫn mất gói và timeout dù S7 ghi nhận pkt1 lỗi rồi gửi ACK0. Recall xét câu tham chiếu ngắn hơn, chỉ nêu ACK0.
- [x] Faithfulness của tech-material-01 đạt 0,50 và dev-material-compare đạt 0,667. Dòng cotton 74,0 m và mã PEACH1602 cùng có trong S1 và S5 tương ứng. Lượt đầu Judge bỏ qua liên hệ mã hàng hoặc nhầm bảng. dev-calc-cloth đạt 0,75 do điều kiện chưa cộng tỷ lệ cấp phát đến từ câu hỏi. dev-follow-size đạt 1.
- [x] Triển khai `--diagnose` trong [verify_ragas.py](verify_ragas.py). Đã kiểm tra [8 đầu vào](results/replays/diagnostic-0010-20261214-192721-530698/inputs.json) và chạy 25/25 test thành công. Mỗi cặp giữ nguyên câu hỏi, câu trả lời và đáp án tham chiếu của 0010. Bản gốc dùng text như lần chạy 0010.
  - rdt2.2 bỏ riêng S3 trang 5 để kiểm tra ảnh hưởng của nguồn chứa mô tả mất gói. Giữ cả hai nhánh trang 2. Thay đổi điểm chỉ phản ánh tác động của cả đoạn S3.
  - tech-material-01 và dev-material-compare giữ đủ nguồn, thêm mã tài liệu, trang và lặp lại hàng tên cột. Capture không có tiêu đề bảng riêng.
  - dev-calc-cloth thêm câu hỏi có nhãn riêng vào context để kiểm tra nhận định về tỷ lệ cấp phát. Đây là phép thử chẩn đoán, câu hỏi không phải bằng chứng tài liệu.
- [x] [Đối chứng](results/replays/diagnostic-0010-20261214-192911-972574/comparison.json) có 40/40 điểm Faithfulness hợp lệ. Đã kiểm tra [từng phán quyết](results/replays/diagnostic-0010-20261214-192911-972574/scores.jsonl).
  - rdt2.2 vẫn 0/5 sau khi bỏ S3. Cả 5 lượt viện dẫn ACK1. Phát biểu đem chấm thiếu điều kiện “hình bên phải”. Hai nhánh S6 và S7 vẫn cùng xuất hiện. Chưa thể quy lỗi cho S3.
  - tech-material-01 giữ 50%. Thêm tiêu đề cột chưa giải quyết liên hệ giữa định mức và mỗi sản phẩm. dev-material-compare từ 70% xuống 66,67% do duy nhất lượt 3 bản gốc chấp nhận tên chỉ cotton. Cả 10 lượt bác phát biểu hai bảng cùng ghi 74 m. Chưa có bằng chứng nên đổi định dạng bảng.
  - dev-calc-cloth từ 75% lên 100%. Cả 5 lượt gốc bác điều kiện chưa cộng tỷ lệ cấp phát. Giữ câu hỏi ngoài nguồn trong phép đo chính thức, ghi nhận riêng điều kiện do người dùng cung cấp.
- [x] [Công cụ đối chứng](verify_relevance.py) cố định phát biểu gốc và bản ghi rõ “trong hình rdt2.2 bên phải”. Mỗi bản được kiểm tra 3 lần trên từng nhóm nguồn có nhãn gồm S7, S6/S7 và toàn bộ context. Dùng riêng bước kiểm chứng phát biểu của RAGAS 0.4.4.
- [x] [18 phán quyết](results/replays/relevance-0010-20261214-194109-260118/scores.jsonl) cho thấy phát biểu gốc đạt 0/3 ở từng nhóm nguồn. Thêm điều kiện bên phải đạt 3/3 trên S7, 3/3 trên S6/S7 và 0/3 trên toàn bộ nguồn. Ghi nhận độ nhạy với cách diễn đạt và ngữ cảnh. Chốt đối chứng trên 0010, không thay điểm Faithfulness chính thức.

<details>
<summary>Các quan sát cũ để tham khảo khi điều tra hồi quy</summary>

- [Điểm 0009](results/0009/ragas_samples.jsonl) của rdt2.2 có Context Recall 1, Faithfulness 0,60 và Answer Relevancy 0. So sánh cùng đầu ra sau khi sửa vị trí. Phân tích riêng Context Precision giảm từ 61,56% xuống 54,13%.

- [Điểm 0007](results/0007/ragas_samples.jsonl) cho thấy Faithfulness giảm từ 84,03% xuống 73,61%. Riêng XL giảm từ 1 xuống 0, đóng góp 8,33 điểm phần trăm. Chấm lặp cùng câu trả lời và context để phân biệt biến động Judge với thiếu đơn vị. Sơ đồ rdt2.2 vẫn có Context Recall 0.

- Đối chiếu [điểm 0006](results/0006/ragas_samples.jsonl) với nguồn sơ đồ `dev-diagram-rdt22`. Đây là câu duy nhất có Context Recall 0, Faithfulness 0,50 dù Judge và citation đạt. Chấm lặp cùng dữ liệu trước khi kết luận retrieval giảm.

- So sánh Faithfulness và Answer Relevancy của [0004](results/0004/ragas_samples.jsonl) và [0005](results/0005/ragas_samples.jsonl) trên cùng 11 câu có phản hồi.
- Kiểm tra [điểm từng câu 0003](results/0003/ragas_samples.jsonl). Context Recall giảm từ 100% xuống 87,5% do `dev-diagram-rdt22` (0) và `dev-material-compare` (0,5). Cả hai vẫn đạt Judge và citation. So sánh context và chấm lặp trên cùng dữ liệu trước khi kết luận retrieval suy giảm.
- Đối chiếu [điểm 0004](results/0004/ragas_samples.jsonl) với các phát biểu trong câu trả lời. Ưu tiên `tech-material-01` (Faithfulness 0,50, Answer Relevancy 0) và `dev-material-compare` (Answer Relevancy 0,113). Kiểm tra mã hàng, đơn vị, thông tin ngoài câu hỏi và chạy chấm lặp trên bản sao trước khi thay đổi retrieval hoặc prompt.
- Kiểm tra cách giữ liên kết giữa tiêu đề bảng, đơn vị và dòng dữ liệu trên cùng trang. Nếu xác nhận thiếu căn cứ, sửa riêng rồi đo lại Faithfulness với mục tiêu ≥ 85%.

</details>

### P2.2 — Kiểm tra Answer Relevancy tiếng Việt

- [x] Đã tạo đầu vào từ 12 câu có đáp án của 0010, kiểm tra offline 27/27 test với API mô phỏng. Giữ nguyên embedding text-embedding-3-small và câu trả lời. So sánh prompt mặc định với bản yêu cầu sinh câu hỏi bằng tiếng Việt. Mỗi cấu hình sinh 3 câu hỏi cho mỗi câu trả lời.
- [x] [Đối chứng 12 cặp](results/replays/relevance-0010-20261214-194109-260118/summary.json) không lỗi. Điểm lưu 46,05%, chạy lại mặc định 45,67%, yêu cầu sinh câu hỏi tiếng Việt 66,57% (+20,89 điểm phần trăm trên số chưa làm tròn). 11/12 câu tăng, rdt-timeout-01 giảm 4,59 điểm. Đây là thay đổi cách đo trên cùng câu trả lời.
- [x] Câu so sánh chỉ còn 35,60% ở bản tiếng Việt vì câu hỏi sinh ngược chỉ đề cập một bảng. Câu nối tiếp đạt 51,46%. Nhiều bộ ba câu hỏi bị trùng. Không có trường hợp cả ba đều bị đánh dấu né tránh. Chưa thể tách tác động của ngôn ngữ khỏi thay đổi nội dung câu hỏi.

### P2.2.1 — Chấm song song từ lần chạy mới

- [x] Runner và công cụ replay dùng chung [relevance_metrics.py](relevance_metrics.py). Giữ answerRelevancy mặc định, bổ sung answerRelevancyVi, ghi câu hỏi ngược, cosine, cờ né tránh và cấu hình. Kiểm thử offline với RAGAS 0.4.4 và phản hồi mô phỏng.
- [x] [RAGAS 0012](results/0012/ragas_report.json) chấm riêng 5 metric, mỗi metric chấm 12 câu, bỏ qua 3 câu thiếu căn cứ, không lỗi. Không lấy điểm cao hơn giữa hai cấu hình.

### P2.3 — Kiểm tra độ ổn định toàn pipeline

- [x] [0016](results/0016/samples.jsonl) và [0017](results/0017/samples.jsonl) đạt hai lượt liên tiếp cùng cấu hình ghi nhận. Không đổi kết quả đạt/trượt hoặc trang trích dẫn giữa hai lượt. Mỗi câu sinh một lần. Không có lỗi thực thi, Judge, RAGAS hay trace.
- [x] Chuyển sang đánh giá độc lập. Giữ tập test ngoài quá trình tinh chỉnh.

### P2.4 — Kiểm tra Context Precision

- [x] Đối chiếu chunkId trong context_selection với sources của [0010](results/0010/samples.jsonl). Cả 7 đoạn bảng dưới đây đều được đánh dấu table_match. Cơ chế select_evidence thay phần tử cuối chưa được bảo vệ khi đoạn bảng nằm ngoài top k. Điều này giữ bằng chứng nhưng thường xếp sau các đoạn mô tả hình.

| Ca | Trang | Hạng sau reranking theo truy vấn con | Vị trí cuối |
|---|---:|---:|---|
| tech-size-01 | 5 | 6 | S5 |
| tech-material-01 | 8 | 1 | S1 |
| dev-table-hook | 8 | 9 | S5 |
| dev-calc-cloth | 8 | 6 | S5 |
| dev-material-compare | 8 | 10 | S5 |
| dev-material-compare | 9 | 17 | S7 |
| dev-follow-size | 5 | 6 | S5 |

- [x] Mô phỏng offline trên 15 capture bằng cách đưa các đoạn table_match đã chọn lên trước sau khi gộp truy vấn, giữ thứ tự tương đối trong từng nhóm. Giữ nguyên toàn bộ nguồn ở 15/15 ca. Có 5 ca đổi thứ tự, trong đó dev-material-compare đưa S5 và S7 lên hai vị trí đầu. Không dùng đáp án, trang kỳ vọng hoặc trích dẫn để xếp hạng. Chưa đo tác động lên điểm RAGAS hay câu trả lời.
- [x] Pipeline đánh dấu đoạn table_match trên bản sao, gộp theo tài liệu và chunkId, ưu tiên bảng khớp sau khi áp dụng giới hạn ngữ cảnh và trước khi gán mã trích dẫn. Giữ thứ tự trong từng nhóm và nhận cả kết quả khớp ở truy vấn con sau. 113/113 test AI đạt.
- [x] [0012](results/0012/samples.jsonl) có bảng đúng ở S1 trên 6/6 câu, câu so sánh có cả S1 trang 9 và S2 trang 8. Context Precision nhóm bảng tăng từ 42,38% lên 91,67%. Page Hit 12/12, từ chối đúng 3/3, ACK0 đúng trang 2. Đã thay đổi nhãn vị trí sơ đồ và một số câu trả lời nên chưa thể quy toàn bộ mức tăng cho thứ tự nguồn.

### P2.5 — Phân biệt tra cứu bảng và đọc đề mục

- [x] Trace dev-material-compare cho thấy hai task search lần lượt tải trang, chuyển sang hybrid_search và ghi limited. Không có dấu hiệu hết ngân sách. Nhánh không tìm thấy tiêu đề đánh dấu partial_coverage. Hai bảng có đủ tên chỉ, nhưng phần trả lời bổ sung gán mét cho 107, 108 và 1 dù dòng có ghi chú Cuộn. Judge chỉ yêu cầu so sánh tên.
- [x] [Điểm chi tiết](results/0012/ragas_samples.jsonl) cho thấy cả hai cấu hình đánh dấu noncommittal ở 3/3 câu hỏi ngược, khiến điểm bằng 0. Chưa xác định nguyên nhân là câu cảnh báo.
- [x] Yêu cầu search giữ tên bảng trong query, chỉ dùng section khi thật sự giới hạn đề mục. Ghi section_heading_not_found khi phải tìm thay thế. Giữ cảnh báo cho trường hợp thiếu phạm vi. Hướng dẫn sinh câu trả lời và QC kiểm tra ghi chú, không tự suy đơn vị giao nhận từ định mức, giới hạn câu hỏi tên ở tên từng bảng. 115 test AI và 28 test benchmark đạt.
- [x] [Đối chứng cảnh báo](results/replays/coverage-0012-20261214-202622-810999/summary.json) trên dev-material-compare đạt 12/12 phép chấm hợp lệ. Bỏ riêng cảnh báo cuối làm điểm trung bình tăng từ 0 lên 31,37% (mặc định) và 60,73% (tiếng Việt). [Chi tiết](results/replays/coverage-0012-20261214-202622-810999/scores.jsonl) cho thấy cả 18/18 câu hỏi sinh ngược ở bản gốc bị đánh dấu noncommittal, so với 0/18 khi bỏ cảnh báo. Cosine tiếng Việt vẫn xấp xỉ 0,607 ở cả hai bản. Chỉ kết luận cho câu này. Giữ nguyên cảnh báo khi thiếu căn cứ và điểm chính thức 0012.
- [x] 0013 trả lời đúng tên và dẫn trang 8, 9, không thừa số liệu hay cảnh báo. 0014 và 0015 cũng trả lời và dẫn đúng hai trang. Chưa đạt độ ổn định toàn pipeline do ba lỗi khác ở 0015.

### P2.6 — Xử lý ba lỗi phát hiện ở 0015

- [x] P2.6.1. Với câu hỏi tính toán hoặc đối chiếu đủ cụ thể trong một tài liệu, tìm căn cứ rồi dùng vòng kiểm tra bổ sung để quyết định có cần làm rõ. Giữ câu hỏi làm rõ nếu không tìm thấy nguồn, kiểm tra lỗi hoặc đối tượng còn mơ hồ.
- [x] P2.6.2. Giữ tối đa một đoạn TEXT đầu RRF nếu cả hai nhánh xếp trong top k, ít nhất một nhánh xếp đầu, không có bảng được bảo vệ và vị trí cuối là TEXT. Mô phỏng trên trace 0013–0015 đưa trang 19 trở lại cho os-interrupt-01 ở 0015. Hai lượt dev-diagram-lost-data đổi đoạn phụ nhưng giữ nguồn trang 5. Chưa đo phản hồi mới.
- [x] P2.6.3. Hướng dẫn QC bác câu trả lời chuyển chủ đề khi thiếu bằng chứng chính. Khi thử lại, yêu cầu báo thiếu căn cứ nếu vẫn không trả lời được.
- [x] P2.6.4. Dùng toàn bộ câu có đáp án làm mẫu số, tách clarification, ghi tỷ lệ chấm theo metric, phân loại routing và reranking, ghi ca QC chấp nhận nhưng Judge đánh trượt. Kiểm tra offline 0015 cho kết quả 10/12 trả lời, 2/12 làm rõ, một lỗi reranking. Giữ nguyên báo cáo gốc. 118 test AI và 29 test benchmark đạt.
- [x] Cả 0016 và 0017 đều trả lời đúng ba ca từng lỗi ở 0015. dev-calc-cloth tính 5,3 m từ trang 8, dev-io-timing dẫn trang 25 và 27, os-interrupt-01 dẫn trang 19. Hai lượt đều dẫn đúng trang 5 ở dev-diagram-lost-data.
- [x] Ba ca hồi quy đi đúng luồng ngay từ đầu. Chưa quan sát cơ chế dự phòng kích hoạt trên chính ba ca này. 0017 có quyết định rrf_consensus ở hai câu sơ đồ, cả hai đạt Judge.

<a id="p3"></a>
## P3 — Đánh giá độc lập trên 45 câu test

### P3.1 — Lưu kết quả ban đầu

- [x] [0018](results/0018/report.json) chạy golden_defense_v1.jsonl với split test, cùng hash dataset và corpus với 0017. Có 45/45 trace, không lỗi thực thi hoặc Judge. P50 đạt 8,406 giây, P95 đạt 31,359 giây.
- [x] Đối chiếu [kết quả từng câu](results/0018/samples.jsonl). Các số dưới đây thuộc báo cáo runner và Judge. Điểm RAGAS sẽ được bổ sung riêng.

| Chỉ số | Kết quả 0018 |
|---|---:|
| Đạt đủ ý theo Judge | 34/45 (75,56%) |
| Page Hit | 36/37 (97,30%) |
| Có trả lời | 36/37 (97,30%) |
| Nội dung đúng | 32/37 (86,49%) |
| Trích dẫn đúng | 34/37 (91,89%) |
| Đúng cả nội dung và trích dẫn | 32/37 (86,49%) |
| Từ chối sai / hỏi lại không cần thiết | 1/37 / 0/37 |
| Đạt Judge ở nhóm thiếu bằng chứng | 2/8 (25%) |

- [x] Kiểm tra [báo cáo RAGAS](results/0018/ragas_report.json) và [điểm từng câu](results/0018/ragas_samples.jsonl). Có 37/45 ca được chấm ít nhất một chỉ số. Tám ca thiếu bằng chứng được bỏ qua theo thiết kế. Riêng `test-gbn-vs-sr` bị từ chối nên chỉ chấm được hai chỉ số truy xuất.

| Chỉ số | Dev 0017 | Test 0018 | Chấm / đủ điều kiện | Độ phủ | Bỏ qua / 45 | Lỗi |
|---|---:|---:|---:|---:|---:|---:|
| Faithfulness | 84,17% | 88,41% | 36/37 | 97,30% | 9 | 0 |
| Answer Relevancy | 46,17% | 36,35% | 36/37 | 97,30% | 9 | 0 |
| Answer Relevancy Vi | 66,50% | 61,47% | 36/37 | 97,30% | 9 | 0 |
| Context Precision | 91,19% | 80,86% | 37/37 | 100,00% | 8 | 0 |
| Context Recall | 100,00% | 89,64% | 37/37 | 100,00% | 8 | 0 |

**Kết quả Judge theo nhóm.** Hội thoại nối tiếp và sơ đồ cùng đạt 5/5. Tra cứu trực tiếp và đọc bảng cùng đạt 7/8. Tính toán đạt 3/4, tổng hợp và so sánh đạt 5/7, thiếu bằng chứng đạt 2/8. Hai tập khác nhau về số lượng và phân bố câu hỏi. Chênh lệch với dev chưa đủ để kết luận về nguyên nhân hay mức độ khái quát hóa.

### P3.2 — Rà soát 11 ca chưa đạt trước khi sửa pipeline

- [x] Đối chiếu sơ bộ [phản hồi, phán quyết và trích dẫn](results/0018/samples.jsonl) với [trace](results/0018/captures/). Bảng sau phân biệt hành vi quan sát được với nội dung cần xác minh.
- [x] Codex rà soát 11 ca từ câu hỏi, phản hồi, tiêu chí chấm, trích dẫn và trace lưu trong 0018. Cột cuối ghi kết luận và mức độ chắc chắn theo bằng chứng hiện có.
- [x] Xác nhận bằng phép nhân và trích dẫn trang 27 rằng 35 × 31 = 1.085 cm². Nếu chỉ hiệu chỉnh ca này thì kết quả là 35/45 (77,78%). Điểm tự động của lượt 0018 là 34/45 (75,56%).

| Ca | Quan sát ở 0018 | Kết luận rà soát |
|---|---|---|
| `test-packing-area` | Judge bác kết quả trùng đáp án 35 × 31 = 1.085 cm². | Lỗi Judge đã xác nhận. Chưa rõ vì sao Judge bác giá trị chính nó nêu. |
| `test-cut-pocket` | Trả lời 9 chi tiết. Dòng túi sau ở trang 14 ghi số lượng 2. | Phản hồi lệch ý định theo nhãn. Cụm “bảng liệt kê mấy chi tiết” có thể được hiểu là hỏi tổng số dòng. |
| `test-missing-rdt-timeout` | Từ chối chung chung. | Thiếu giải thích rằng dữ kiện cần tìm là giá trị timeout cố định tính theo mili giây. |
| `test-scope-rdt` | Từ chối chung chung. | Thiếu giải thích về giới hạn của tài liệu đã chọn đối với ACK tích lũy của Go-Back-N. |
| `test-missing-tech-machine-id` | QC bác hai lần rồi trả thông báo chung. | Phản hồi cuối bỏ mất phân biệt giữa mã loại VS5C và số sê-ri của máy cụ thể. |
| `test-missing-cross-retail` | Từ chối chung chung. | Phản hồi chưa chỉ rõ dữ kiện thiếu là tỷ giá dùng cho đơn hàng PEACH1602. |
| `test-missing-plus-size` | Nêu thiếu cỡ 3XL, dẫn cỡ 2XL và trả trạng thái answered. | Nhận diện đúng dữ kiện thiếu. Trạng thái lệch quy ước và số đo 2XL nằm ngoài yêu cầu. |
| `test-missing-gbn-header` | Nêu không xác định được số bit nhưng trả trạng thái answered. | Nhận diện đúng dữ kiện thiếu. Trạng thái lệch quy ước, phản hồi không suy số bit từ N=4. |
| `test-storage-criteria` | Thiếu trang 21, dẫn trang 23 và bỏ sót tốc độ, chi phí. | Trang 21 tụt từ hạng 2 sau RRF xuống hạng 8 sau rerank và bị loại khỏi context cuối. QC chấp nhận lần sinh thứ hai. |
| `test-gbn-vs-sr` | Có nguồn cả hai giao thức, QC bác hai lần vì thiếu vế Selective Repeat. | Mất vế so sánh ở bước tổng hợp. QC phát hiện cả hai lần và kết thúc bằng từ chối. |
| `test-packing-procedure` | Có trang 27 trong context nhưng dẫn trang 26, 8, 18. | Các đoạn trang 27 được đưa vào context không có dòng bước 7. Page Hit chỉ xác nhận đúng trang. Judge còn yêu cầu gài miệng túi dù câu hỏi chỉ hỏi loại túi. |

### P3.3 — Ưu tiên xử lý thiếu bằng chứng

- [x] Cập nhật hướng dẫn sinh phản hồi để phân biệt dữ kiện liên quan với bằng chứng trả lời đúng đối tượng hoặc thuộc tính được hỏi. Giữ phản hồi một phần khi nguồn trả lời được ít nhất một vế. Luồng thiếu căn cứ xóa trích dẫn và đặt answerFound=false.
- [x] Dùng cùng bộ tạo thông báo khi thiếu context hoặc QC bác. Khi thiếu chi tiết có cấu trúc, lấy tên thuộc tính từ câu hỏi nếu nhận dạng được. Bổ sung ca kiểm thử mới về timeout, số sê-ri và tỷ giá. 119 test AI đạt. Hiệu quả trên model thật đang chờ đánh giá dev.

- [x] Tạo [bộ dev bổ sung](datasets/golden_missing_evidence_dev_v1.jsonl) gồm ba cặp câu hỏi về RDT, kích thước và I/O. Mỗi cặp có một câu được tài liệu hỗ trợ và một câu yêu cầu dữ kiện cụ thể còn thiếu. Runner validate đã kiểm tra cấu trúc, 3 PDF và 6 ca.
- [x] Chạy model thật trên bộ dev bổ sung. 0019 đạt 3/6 theo Judge, có 6/6 trace và 0 lỗi Judge. Cả 3 ca đủ bằng chứng trả lời và dẫn nguồn đúng. Cả 3 ca thiếu dữ kiện có answerFound=false, trạng thái insufficient_evidence và trích dẫn rỗng, nhưng 0/3 đạt yêu cầu về nội dung từ chối. [Báo cáo 0019](results/0019/report.json) · [Điểm từng ca](results/0019/samples.jsonl)
- [x] Bổ sung nhận diện dữ kiện thiếu từ câu hỏi. Giữ mã giao thức và đơn vị thời gian cho bộ định thời, cỡ và mã hàng cho số đo, đơn vị thời gian cho độ trễ. Kiểm thử hồi quy ba câu 0019 và một câu số đo mới. 120/120 test AI đạt.
- [x] 0020 đạt 5/6 theo Judge, tăng từ 3/6 ở 0019. Ba câu đủ bằng chứng tiếp tục đúng nội dung và trích dẫn. Ba câu thiếu dữ kiện đều trả đúng trạng thái, trong đó RDT và I/O đạt phần giải thích. Có 6/6 trace và không có lỗi Judge. [Báo cáo 0020](results/0020/report.json)
- [x] Rà soát p33-size-missing từ [mẫu 0020](results/0020/samples.jsonl) và bảng trang 5 trong [capture](results/0020/captures/). Bảng chỉ có S, M, L, XL và 2XL. Phản hồi nêu đúng chiều dài áo yếm trước cỡ 5XL của PEACH1602 và không đưa số đo suy diễn. Judge trích đúng cụm này, ghi explainsLimit=true và suppliesFact=false nhưng đánh matchesTopic=false. Rà soát thủ công chấp nhận cách diễn đạt thận trọng “chưa tìm thấy” trong phạm vi đã tra cứu. Kết quả là 5/6 tự động và 6/6 khi tính ca đã rà soát.
- [ ] Ghi ca 5XL làm ví dụ hồi quy cho Judge khi rà lại tiêu chí khớp chủ đề của lời từ chối. Ưu tiên P3.4 cho các lỗi pipeline còn lại, gồm mất trang khi rerank, nhầm giá trị hàng và thiếu một vế tổng hợp.

```powershell
python eval/run_benchmark.py run --dataset eval/datasets/golden_missing_evidence_dev_v1.jsonl --split dev
```

### P3.4 — Truy xuất, đọc bảng và tổng hợp

- [x] Rà trích dẫn ACK ở 0024. Sơ đồ trang 19 cho thấy bên nhận gửi ACK riêng cho pkt3, pkt4 và pkt5 trước khi gửi ack2. Đây là bằng chứng trực tiếp cho cách xác nhận từng gói trong ví dụ. Hai bộ dev dùng chung câu hỏi ACK nay yêu cầu trang 13 cho Go-Back-N và chấp nhận một trong hai trang 17 hoặc 19 cho Selective Repeat. Điểm gốc 0024 được lưu theo nhãn tại thời điểm chạy.
- [x] Bổ sung hai ca dev phỏng theo lỗi đã quan sát gồm p34-timeout-both có bằng chứng cho hai vế và p34-timeout-partial có bằng chứng về hành động nhưng thiếu giá trị timeout cố định. QC được hướng dẫn dùng context để xác định vế nào có thể trả lời. Khi context có căn cứ cho một vế bị bỏ sót, QC yêu cầu bổ sung nội dung và trích dẫn. Khi context thiếu dữ kiện, QC có thể chấp nhận phần đã trả lời kèm giới hạn cụ thể. Runner validate xác nhận 5 ca P3.4 và 3 ca P3.5. 122 test AI đạt.
- [x] [0025](results/0025/report.json) đạt Judge 4/5, đúng đồng thời nội dung và trích dẫn 3/5, Page Hit 5/5, trace 5/5 và không lỗi Judge. Ba ca cũ đạt cả nội dung và trích dẫn, gồm ca nắp túi được verified_value.
- [x] Rà ca p34-timeout-both. Sau hai lần QC bác ở 0025, đầu ra 0028 dùng sơ đồ trang 19 để minh họa đúng quy tắc và được QC chấp nhận ngay lần đầu. Kiểm chứng riêng lượt retry vẫn thuộc P3.5.
- [x] Rà nguồn ở p34-timeout-partial. Sơ đồ trang 5 ghi rõ timeout và truyền lại pkt1, đủ để minh họa hành động được hỏi. Nhãn dev chấp nhận trang 4 hoặc 5 cho vế này. Trang 8 minh họa D_trans và không được tính vào nhóm bằng chứng truyền lại. [Mẫu 0025](results/0025/samples.jsonl)
- [x] Điều chỉnh phản hồi QC để nêu sourceId và sự kiện liên quan ở đầu ý còn thiếu. Chuyển tối đa 420 ký tự mỗi ý sang lần sinh lại. Hướng dẫn lần sinh lại phối hợp quy tắc và tình huống cụ thể trong sơ đồ, giữ ý đã đủ căn cứ và kiểm tra nguồn được chỉ ra. Runner xác thực 5 ca. 122/122 test AI đạt.
- [x] [0028](results/0028/report.json) sau khi chấm lại có 0 lỗi Judge, đạt nội dung 4/5, trích dẫn 4/5 và cả hai 3/5. Cả 5 ca được QC chấp nhận ngay lần đầu. Ca timeout-both đạt cả hai ý nhưng dẫn trang 19 thay cho trang 17. Ca timeout-partial đạt cả nội dung và trích dẫn. Vì không có lần sinh thứ hai, lượt này xác nhận đầu ra nhưng chưa kiểm chứng riêng thay đổi retry.
- [x] Xác nhận Judge chấm sai ca lưu trữ 0028. Câu trả lời nêu đủ tốc độ, chi phí và khả năng giữ dữ liệu khi không có nguồn điện. Khi tính lại theo rà soát nội dung và nhãn trích dẫn đã hiệu chỉnh, 0028 đạt 5/5 cả hai. Báo cáo tự động gốc vẫn ghi 3/5. Cần thêm ca hồi quy Judge có đối chứng thiếu ý.

- [x] Tái hiện lỗi mất trang 21 từ trace lưu trữ. FlashRank chọn bốn đoạn sơ đồ và một đoạn chữ, trong khi hai đoạn chữ đứng đầu RRF cùng xuất hiện trong top k của Dense Search và BM25. Với truy vấn không nhắc đến sơ đồ và context có ít nhất năm đoạn, trong đó ít nhất bốn đoạn là sơ đồ, giữ tối đa hai đoạn chữ có đồng thuận này. Giữ hạng đầu sau rerank, số lượng đoạn và cơ chế bảo vệ bảng.
- [x] Mô phỏng trên trace 0018. Danh sách trang đổi từ 2, 20, 24, 23, 35 sang 2, 20, 21, 23, 22. 120 test AI đạt. Chưa đo kết quả sinh câu trả lời với thứ tự mới.

- [x] Giữ các hàng hợp lệ có ô ghi chú trống. Với câu hỏi nêu rõ một chi tiết và hỏi cần, dùng hoặc cắt bao nhiêu, đối chiếu giá trị với cột Số lượng của hàng đó. Câu hỏi đếm dòng đi qua luồng đánh giá thông thường.
- [x] Bổ sung hướng dẫn tổng hợp và thử lại khi thiếu một vế so sánh. Ghép từng đối tượng với bằng chứng và trích dẫn tương ứng. Khi nguồn thiếu một vế, yêu cầu nêu giới hạn cụ thể. 121 test AI đạt.
- [x] Kiểm tra hồi quy trên [0021](results/0021/report.json) bằng cùng 15 câu dev và cấu hình ghi nhận của 0017. Judge đạt 15/15, đúng nội dung và trích dẫn 12/12, từ chối đúng 3/3 và trace khớp 15/15. Kiểm tra số liệu xác nhận giá trị ở ba ca bảng. Hai câu so sánh dẫn đủ trang 8/9 và 25/27. Một ca định mức sinh hai lần. P50/P95 là 7,594/13,688 giây.
- [x] Tạo [bộ dev P3.4](datasets/golden_retrieval_synthesis_dev_v1.jsonl) gồm ba ca chẩn đoán. Runner validate xác nhận 3 PDF và 3 ca. Bộ câu hỏi được xây dựng dựa trên lỗi đã quan sát trong 0018.
- [x] [0022](results/0022/report.json) đạt 3/3 về Judge, trang bằng chứng, trích dẫn và trace, không có lỗi Judge. Ca lưu trữ trả đủ ba tiêu chí và dẫn trang 21, được giữ qua rrf_consensus. Ca số lượng trả 2 chi tiết ở trang 14, còn kiểm tra số tự động bỏ qua do ambiguous_target. Ca so sánh ACK trả đủ hai vế và dẫn trang 13, 14 và 17.
- [x] Xử lý ambiguous_target khi tên một hàng nằm bên trong tên hàng khác. Kiểm thử ca Nắp túi trước xác nhận 2, bác 1 và giữ trạng thái mơ hồ khi câu hỏi nhắc riêng cả hai hàng. 122 test AI đạt.
- [x] [0024](results/0024/report.json) xác nhận bộ kiểm tra đọc đúng hàng Nắp túi trước, cột Số lượng, giá trị 2 với verified_value. Cả ba ca đạt Judge, hai ca đạt trích dẫn theo nhãn. Ca ACK dẫn trang 13 và 19 thay cho 13 và 17. Trang 17 đứng đầu Dense Search, vắng ở BM25 và bị loại sau rerank ở hạng 7. Đoạn trang 19 minh họa ACK từng gói. Cần rà lại phạm vi bằng chứng tương đương trước khi sửa retrieval hoặc tiêu chí chấm. Bằng chứng trực tiếp cho rrf_text_coverage hiện đến từ mô phỏng trace 0018.

```powershell
python eval/run_benchmark.py run --dataset eval/datasets/golden_retrieval_synthesis_dev_v1.jsonl --split dev
```

### P3.5 — Độ trễ và số lần thử lại

- [x] P50 từ 8,953 giây ở 0017 xuống 8,406 giây ở 0018. P95 từ 12,797 lên 31,359 giây. Ba trong bốn ca chậm nhất sinh hai lần.
- [x] Phân rã bốn trace chậm nhất. Cột Sinh và QC cộng thời gian của các lần thử. Cột Lần 2 là phần đã nằm trong hai cột đó. Các số tính bằng giây và lấy từ span cấp bước để tránh cộng trùng span con. Tổng lấy từ độ trễ phía runner. [Mẫu 0018](results/0018/samples.jsonl)

| Ca | Router | Truy xuất | Sinh | QC | Sinh và QC lần 2 | Tổng |
|---|---:|---:|---:|---:|---:|---:|
| test-gbn-vs-sr | 2,71 | 0,40 | 14,37 | 20,34 | 19,69 | 37,98 |
| test-missing-tech-machine-id | 3,41 | 0,58 | 13,10 | 15,97 | 12,73 | 33,20 |
| test-buffer-two-domains | 6,42 | 14,08 | 6,44 | 4,31 | — | 31,36 |
| test-storage-criteria | 3,07 | 0,70 | 11,25 | 13,02 | 12,82 | 28,20 |

- [x] 7/45 ca sinh hai lần, trung vị 15,34 giây. Nhóm sinh một lần có 38 ca, trung vị 7,91 giây. Hai ca sinh hai lần đạt Judge. Các nhóm khác nhau về độ khó, nên dùng thời gian bước thứ hai để xác định chi phí đã quan sát của retry.
- [x] Ca buffer sinh một lần. Truy xuất tốn 14,08 giây, gồm 5,03 giây lập kế hoạch bổ sung và 7,02 giây cho tác vụ đọc ở vòng hai. Hai bước này nằm trong tổng truy xuất. [Trace 0018](results/0018/captures/)
- [x] Chuẩn bị [bộ dev P3.5](datasets/golden_latency_dev_v1.jsonl) gồm câu so sánh ACK, câu thiếu thời lượng bộ định thời và câu đối chiếu bộ đệm giữa hai PDF. Ca bộ đệm được diễn đạt lại từ lỗi độ trễ đã quan sát ở 0018. Runner xác thực 3 PDF và 3 ca. [Công cụ đọc trace](review_latency.py) đã kiểm tra trên 0018 và ghi thời gian sinh, QC, lập kế hoạch bổ sung, đọc tài liệu và lý do retry.
- [x] [0023](results/0023/report.json) đạt 3/3 Judge và 3/3 trace, không lỗi Judge. Cả ba chỉ sinh một lần và không mở vòng truy xuất bổ sung. Tổng thời gian của ca ACK, RDT thiếu dữ kiện và ca bộ đệm lần lượt là 16,33, 5,23 và 14,89 giây. Truy xuất lần lượt mất 1,86, 0,70 và 1,06 giây. Ca RDT thiếu dữ kiện kết thúc đúng trạng thái trước bước QC. [Trace](results/0023/captures/)
- [ ] Chạy dev với model thật và đọc trace. Nếu có retry, đối chiếu lý do QC bác với kết quả Judge cuối và thời gian các bước sau lần sinh đầu. Trace hiện lưu phán quyết QC từng lần và Judge của phản hồi cuối. Muốn so sánh điểm Judge giữa hai lần sinh cần lưu và chấm cả phản hồi đầu. Nếu ca bộ đệm mở vòng bổ sung, xem thời gian lập kế hoạch và đọc trong tổng truy xuất.

```powershell
python eval/run_benchmark.py run --dataset eval/datasets/golden_latency_dev_v1.jsonl --split dev
python eval/review_latency.py eval/results/<RUN_ID>
```

## P4 — Báo cáo thực nghiệm chương 4

- [x] Điền chương 4 trong [bản thảo khóa luận](../mora-backend/mora-docs/bao_cao_khoa_luan_mora.md). Bổ sung cấu hình ghi nhận, mẫu số, điểm tự động, kết quả rà soát, phân nhóm, độ trễ và các lượt dev 0019–0023.
- [ ] Bổ sung hình kết quả theo nhóm, phân bố độ trễ và trace minh họa từ 0018 khi dàn trang.
- [ ] Không dùng 0018 để tinh chỉnh. Tách kết quả sau cải tiến khỏi mốc ban đầu. Nếu cần đánh giá độc lập phiên bản mới, dùng tập chưa tham gia quá trình phát triển.

## Lịch sử dev 0001–0010

| Chỉ số | 0001 | 0002 | 0003 | 0004 | 0005 | 0006 | 0007 | 0008 | 0009 | 0010 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:| ---: |
| Page Hit | 9/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 |
| Trả lời câu có đáp án | 6/12 | 11/12 | 12/12 | 12/12 | 11/12 | 12/12 | 12/12 | 12/12 | 12/12 | 12/12 |
| Đúng nội dung | 5/12 | 10/12 | 10/12 | 12/12 | 11/12 | 12/12 | 12/12 | 12/12 | 11/12 | 12/12 |
| Đúng trích dẫn | 4/12 | 10/12 | 12/12 | 12/12 | 11/12 | 12/12 | 12/12 | 11/12 | 12/12 | 12/12 |
| Đúng cả nội dung và trích dẫn | 4/12 | 9/12 | 10/12 | 12/12 | 11/12 | 12/12 | 12/12 | 11/12 | 11/12 | 12/12 |
| Từ chối sai | 6/12 | 1/12 | 0/12 | 0/12 | 1/12 | 0/12 | 0/12 | 0/12 | 0/12 | 0/12 |
| Từ chối đạt Judge | 1/3 | 1/3 | 1/3 | 1/3 | 2/3 | 3/3 | 2/3 | 3/3 | 3/3 | 3/3 |
| Đạt đủ ý theo Judge | 6/15 | 11/15 | 11/15 | 13/15 | 13/15 | 15/15 | 14/15 | 15/15 | 14/15 | 15/15 |
| Lỗi Judge | 0/15 | 0/15 | 0/15 | 0/15 | 0/15 | 0/15 | 0/15 | 0/15 | 0/15 | 0/15 |
| Context Precision | 55,02% | 59,67% | 64,77% | 61,52% | 62,59% | 60,68% | 58,03% | 61,56% | 54,13% | 61,95% |
| Context Recall | 54,17% | 100,00% | 87,50% | 95,83% | 100,00% | 91,67% | 91,67% | 100,00% | 100,00% | 91,67% |
| Faithfulness | 88,89% | 88,75% | 87,50% | 80,09% | 79,55% | 84,03% | 73,61% | 85,42% | 89,38% | 82,64% |
| Answer Relevancy | 33,57% | 45,73% | 44,29% | 43,38% | 39,34% | 39,78% | 42,18% | 46,85% | 42,48% | 46,05% |

Faithfulness và Answer Relevancy lần lượt chấm 6, 11, 12, 12, 11, 12, 12, 12, 12 và 12 câu. Context Precision và Context Recall đều chấm 12 câu ở mỗi lượt.
