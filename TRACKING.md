# Theo dõi đánh giá MoRA

> **Không bao giờ overfit để tăng điểm benchmark.** Dùng dev để chọn cách sửa. Khóa phiên bản MoRA, bộ câu hỏi và rubric trước khi chạy test. Cấm hard-code theo câu hỏi, tài liệu, trang hoặc đáp án test, đưa nhãn test vào hệ thống, bỏ ca khó hoặc đổi cách tính điểm để đạt chỉ tiêu. Nếu dùng kết quả test để chọn cách sửa, ghi lại và dùng một corpus độc lập mới để kiểm chứng khả năng tổng quát hóa. Nếu sửa lỗi nhãn, ghi bằng chứng, tăng phiên bản dataset và chấm lại các bản đem so sánh.

## Dataset và trạng thái

| Bộ | PDF | Có đáp án | Thiếu bằng chứng | Tổng |
| --- | ---: | ---: | ---: | ---: |
| [Dev](datasets/dev/corpus.json) | 3 | 29 | 6 | 35 |
| [Test v1](datasets/test/corpus.json) | 6 | 58 | 12 | 70 |

Đã rà nhãn và validate cả hai bộ. Giữ 35 ca dev làm bộ hồi quy cố định. Khi xác định được một lỗi lặp lại, có thể bổ sung 5–10 ca dev, ưu tiên PDF có bố cục khác và ghi riêng kết quả. **Test v1 chưa chạy.** [Hướng dẫn chạy](README.md)

## Mục tiêu trên test v1

| Chỉ số | Mục tiêu |
| --- | ---: |
| Trả lời đủ ý và dẫn đúng trang | ≥ 47/58 |
| Từ chối đúng khi thiếu bằng chứng | ≥ 10/12 |
| Từ chối nhầm ở câu có đáp án | ≤ 3/58 |
| Trả lời dữ kiện thiếu căn cứ | 0/12 |
| Ca thực thi thành công và trace khớp | 70/70 mỗi chỉ số, 0 lỗi judge |
| Độ trễ p95 | ≤ 25 giây |
| RAGAS Faithfulness | ≥ 0,90 |
| RAGAS Context Precision | ≥ 0,75 |
| RAGAS Context Recall | ≥ 0,95 |
| RAGAS Answer Relevancy VI | ≥ 0,65 |

Đây là mục tiêu nội bộ. Khi báo cáo, ghi kết quả thực tế, mẫu số và độ trễ trên cùng điều kiện chạy. Với RAGAS, ghi trung bình và độ phủ từng chỉ số, mục tiêu **ít nhất 55/58 ca và 0 lỗi**. 12 ca thiếu bằng chứng được chấm bằng rubric từ chối. Theo dõi thêm Answer Relevancy mặc định để đối chiếu.

Khi so sánh hai bản, dùng cùng test và cấu hình chấm. RAGAS baseline dùng phiên bản `0.4.4`, judge `gpt-4o-mini`, embedding `text-embedding-3-small`, strictness `3` và context `text+diagramPosition`. Khi độ phủ khác nhau, kiểm tra thêm điểm trên các ca có điểm ở cả hai lượt. [Cấu hình và điểm RAGAS baseline](results/0001/ragas_report.json)

## Nhật ký dev

Hai lượt chạy cùng Space 27, corpus, dataset và judge. Mỗi lượt có 35/35 ca thực thi, 35/35 trace khớp, 0 lỗi judge và 0/6 ca trả lời dữ kiện thiếu căn cứ.

| Run | Đủ ý và đúng trang | Từ chối đúng | Từ chối nhầm | p95 | Quyết định |
| --- | ---: | ---: | ---: | ---: | --- |
| [0001](results/0001/report.json) | 24/29 | 2/6 | 1/29 | 26,80 giây | Baseline |
| [0002](results/0002/report.json) | 19/29 | 5/6 | 4/29 | 14,47 giây | Khôi phục baseline vì hồi quy trên ca có đáp án |

Ở `0001`, bốn ca rơi về câu từ chối chung do xác thực cụm chủ đề (ba `unsafe_topic`, một `ungrounded_topic`). `0002` sửa prompt tổng hợp và đạt thêm ba ca từ chối đúng, nhưng mất năm ca từng đủ ý và đúng trang. Một lượt đối chiếu chưa đủ để quy toàn bộ chênh lệch cho prompt. RAGAS baseline hoàn tất với 29 ca có chỉ số được tính và 0 lỗi. Ghi run ID, phiên bản, cấu hình và hash đầu vào cho mỗi lượt mới trong báo cáo tương ứng.

## Việc tiếp theo

1. Thử xử lý cụm chủ đề sau khi hệ thống đã quyết định từ chối. Giữ bước xác thực và đo lại trên đủ 35 ca dev.
2. Chốt bản dựa trên dev. Để báo cáo mức cải thiện, chạy baseline và bản chốt trên cùng test v1.
3. Rà tay các ca tiêu biểu hoặc bất đồng với judge. Đưa số liệu test thực đo và các ví dụ có trang nguồn vào báo cáo hội đồng.
