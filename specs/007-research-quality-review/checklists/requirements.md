# Checklist chất lượng đặc tả — Đánh giá chất lượng báo cáo nghiên cứu

**Tài liệu** — [Đặc tả](../spec.md)  
**Ngày tạo** — 2026-12-27

## Nội dung

- [x] Không lộ chi tiết triển khai (không nêu tên framework, hàm, API hay thư viện cụ thể).
- [x] Tập trung vào giá trị người dùng (phát hiện nhận định vượt quá trích dẫn, đo lường chất lượng bằng bộ ca cố định).
- [x] Viết rõ ràng cho người không chuyên kỹ thuật.
- [x] Đầy đủ các mục bắt buộc (bối cảnh, kịch bản, trường hợp biên, yêu cầu, thực thể, tiêu chí thành công, giả định).

## Mức độ đầy đủ của yêu cầu

- [x] Không còn dấu `[NEEDS CLARIFICATION]`.
- [x] Mọi yêu cầu `FR-001`–`FR-008` đều kiểm thử được và không mơ hồ.
- [x] Tiêu chí thành công `SC-001`–`SC-005` có con số/tỷ lệ đo được.
- [x] Tiêu chí thành công độc lập với công nghệ triển khai.
- [x] Đầy đủ kịch bản cho luồng chính, kết hợp phiên đã lưu, bộ đánh giá hồi quy và ca lỗi.
- [x] Đã nêu trường hợp biên (ứng dụng cưỡng chế `needs_review`, dữ liệu không đáng tin, không lưu secrets).
- [x] Phạm vi khoanh vùng rõ (không gồm tự tìm web, không gồm vòng tự viết lại báo cáo, không gồm PDF).
- [x] Đã nêu rõ giả định và phụ thuộc.

## Mức sẵn sàng

- [x] Mỗi yêu cầu chức năng đều có tiêu chí kiểm chứng tương ứng.
- [x] Tách rõ phần đánh giá nhị phân do model đề xuất và quy tắc quyết định cuối do ứng dụng cưỡng chế.
- [x] Kiểm chứng hoàn toàn được bằng offline suite.
- [x] Không rò rỉ chi tiết kỹ thuật vào đặc tả.
