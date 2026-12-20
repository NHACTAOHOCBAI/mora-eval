# Hướng dẫn đánh giá benchmark

Xem [README](README.md) để chuẩn bị và chạy bộ defense. Các kết quả mới nằm trong `results/<run-id>`. `last-run-id.txt` lưu số thứ tự. Có thể chấm lại báo cáo đã lưu bằng dữ liệu trong thư mục lượt chạy.

| File | Mục đích |
|---|---|
| report.json | Điểm Judge, trạng thái trả lời, trích dẫn, Page Hit, độ trễ, lỗi và cấu hình. |
| samples.jsonl | Câu hỏi, kết quả, tiêu chí và trace status theo từng case. |
| captures/ | Nguồn và các bước pipeline theo từng case. |
| ragas_report.json | Điểm RAGAS, số case được chấm, bỏ qua và lỗi. |
| ragas_samples.jsonl | Điểm từng câu và metric. |

Judge đánh giá từng ý bắt buộc và xác minh nội dung từ chối. Citation Pass và Page Hit yêu cầu đủ nhóm trang trong nhãn. Faithfulness và Answer Relevancy chỉ chấm câu có trả lời; Context Precision và Recall chấm trên câu có đáp án tham chiếu khi có capture. Tách lỗi Judge với lỗi pipeline. Không so sánh trực tiếp mốc mới với kết quả archive do corpus, parser và tiêu chí chấm đã thay đổi.

Dùng `run_benchmark.py judge <directory>` để chấm Judge lại, `ragas <directory>` để chấm RAGAS, `copy-run <directory>` để tạo bản sao trước khi chấm lại. `review_latency.py` so sánh các lượt dùng cùng dataset, corpus và cấu hình. Báo cáo cùng capture của các bộ thử nghiệm trước vẫn nằm trong `results/`.
