# Theo dõi đánh giá MoRA

> **Nguyên tắc bắt buộc cho mọi kế hoạch và thay đổi MoRA. Không bao giờ tinh chỉnh hệ thống để khớp với bộ test hoặc tăng điểm benchmark bằng cách khai thác đặc điểm riêng của bộ test.**
>
> - Dùng dev và tài liệu phát triển riêng để chọn prompt, retrieval, ngưỡng, cách chia chunk và phiên bản hệ thống. Cấm hard-code theo ID câu, tên PDF, số trang, cụm từ hoặc đáp án test. Giữ câu hỏi, đáp án và rubric test ngoài dữ liệu mà hệ thống sử dụng để trả lời.
> - Chốt phiên bản MoRA, rubric và tiêu chí đo trước khi xem kết quả test. Khi so sánh các phiên bản, giữ cùng corpus, câu hỏi và cấu hình chấm. Cấm bỏ ca khó, đổi mẫu số hoặc nới rubric để đạt chỉ tiêu.
> - Nếu đã dùng lỗi test để chọn hoặc thiết kế bản sửa, ghi lại việc đó và dùng một corpus độc lập mới để kiểm chứng khả năng tổng quát hóa. Nếu phát hiện lỗi nhãn thật, ghi bằng chứng, tăng phiên bản dataset và chấm lại tất cả các bản đem so sánh.

## Trạng thái hiện tại

Cập nhật ngày 22/12/2026. Bộ dev dùng để phân tích lỗi và tinh chỉnh. Bộ test v1 dùng để lấy số liệu chính cho hội đồng sau khi chốt phiên bản MoRA.

| Bộ | PDF | Có đáp án | Thiếu bằng chứng | Tổng |
| --- | ---: | ---: | ---: | ---: |
| Dev | 3 | 29 | 6 | 35 |
| Test v1 | 6 | 58 | 12 | 70 |

Đã rà đáp án, rubric, phép tính và trang nguồn. Hai corpus tách biệt theo đường dẫn và SHA-256. Hai lệnh `validate` và 22 unit test đã pass. Kết quả benchmark thực tế đang chờ lượt chạy đầu tiên.

- [Câu hỏi dev](datasets/dev/questions.jsonl) và [manifest dev](datasets/dev/corpus.json).
- [Câu hỏi test](datasets/test/questions.jsonl) và [manifest test](datasets/test/corpus.json).
- [Lệnh chạy và cấu hình trace](README.md).

## Mốc trước buổi báo cáo

- [x] Chốt hai corpus riêng, soạn và rà dataset.
- [ ] Chạy dev từ `prepare` đến `ragas`. Xác nhận PDF ở trạng thái READY, trace gắn đúng Space và judge chấm đủ ca.
- [ ] Rà lỗi lặp lại trên dev và chốt phiên bản MoRA dùng để đánh giá. Nếu so sánh cải tiến, ghi phiên bản baseline và phiên bản mới.
- [ ] Chạy test v1 với cấu hình đã chốt. Khi so sánh hai phiên bản, dùng cùng corpus, câu hỏi và cấu hình chấm.
- [ ] Đối chiếu kết quả judge với PDF ở các ca bất đồng hoặc tiêu biểu. Chọn ví dụ trả lời đúng có dẫn trang, từ chối đúng và thất bại có nguyên nhân kiểm chứng được.
- [ ] Điền bảng số liệu, chốt slide và tập demo.

## Nhật ký lượt chạy

Thêm một dòng sau mỗi lượt. Ghi phiên bản MoRA, model chat và judge, cấu hình retrieval và hash corpus/dataset từ báo cáo. Lưu run ID cùng các artifact cần đối chiếu như `report.json`, `samples.jsonl` và `ragas_report.json`.

| Ngày | Run ID | Bộ | Phiên bản và cấu hình | Ca chạy / tổng | Trace khớp | Lỗi judge | Phát hiện và quyết định |
| --- | --- | --- | --- | --- | --- | --- | --- |
| — | — | Dev | — | — / 35 | — | — | Chờ lượt chạy đầu tiên |
| — | — | Test v1 | — | — / 70 | — | — | Chờ phiên bản MoRA đã chốt |

## Số liệu cho hội đồng

### Mục tiêu đề xuất cho test v1

| Chỉ số | Mục tiêu |
| --- | ---: |
| Trả lời đủ ý và dẫn đúng trang | Ít nhất **47/58** câu (81,0%) |
| Từ chối đúng khi thiếu bằng chứng | Ít nhất **10/12** ca (83,3%) |
| Từ chối nhầm ở câu có đáp án | Tối đa **3/58** câu (5,2%) |
| Độ phủ của lượt chạy | **70/70** ca thực thi thành công, **70/70** trace khớp, **0** lỗi judge |

Đây là mục tiêu nội bộ cho kỳ báo cáo. Dùng lượt baseline để xác định mức cải thiện và ghi p95 cùng số mẫu hợp lệ, cấu hình và điều kiện chạy. So sánh p95 trên cùng điều kiện và giải thích nếu độ trễ tăng. Trình bày kết quả thực tế kể cả khi thấp hơn mục tiêu. Báo cáo số ca theo từng nhóm vì mẫu số nhỏ, đặc biệt mỗi ca thiếu bằng chứng tương ứng khoảng 8,3 điểm phần trăm.

### Kết quả thực tế

| Chỉ số trên test v1 | Baseline | Bản báo cáo |
| --- | ---: | ---: |
| Trả lời đủ ý và dẫn đúng trang | — / 58 | — / 58 |
| Từ chối đúng khi thiếu bằng chứng | — / 12 | — / 12 |
| Từ chối nhầm với câu có đáp án | — / 58 | — / 58 |
| Độ trễ p95 và số mẫu hợp lệ | — | — |

Ghi số ca thực thi lỗi, thiếu trace hoặc chưa được chấm cạnh bảng. Nếu có chấm tay, lưu lý do và trang nguồn cho mỗi ca có kết quả khác judge.

## Duy trì sau báo cáo

- Dùng dev để tái hiện lỗi và thử thay đổi. Ghi phát hiện, nguyên nhân đã kiểm chứng và run dùng để kiểm tra lại.
- Giữ cố định PDF, câu hỏi và rubric của test v1 khi đo hồi quy. Nếu sửa nhãn hoặc thay tài liệu, tăng phiên bản test, ghi thay đổi và chạy lại các bản cần so sánh.
- Nếu kết quả test v1 được dùng để quyết định cách sửa hệ thống, ghi rõ vai trò của test v1 trong lịch sử và chuẩn bị bộ PDF độc lập cho lần đánh giá khả năng tổng quát hóa tiếp theo.
