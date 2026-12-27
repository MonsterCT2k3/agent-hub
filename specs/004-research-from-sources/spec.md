# Đặc tả tính năng — Nghiên cứu từ nguồn người dùng cung cấp

**Ngày tạo** — 2026-12-27

**Trạng thái** — Đã duyệt và triển khai

**Mục tiêu** — Người dùng đưa một câu hỏi và tối đa ba URL công khai. AgentHub
đọc các nguồn và trả một báo cáo Markdown ngắn có trích dẫn để kiểm tra được.

## Kịch bản người dùng và kiểm thử

### Nhận báo cáo có nguồn

Người dùng hỏi về một chủ đề và đưa một đến ba trang công khai. AgentHub trả
câu trả lời trực tiếp, các phát hiện chính và danh sách nguồn thực sự được
trích dẫn. Ví dụ cách chạy:

```text
agenthub research "Hai nguồn giải thích khái niệm này khác nhau thế nào?" \
  --source <URL-1> --source <URL-2>
```

1. **Cho trước** hai trang có nội dung phù hợp. **Khi** chạy lệnh nghiên cứu,
   **thì** CLI in một báo cáo Markdown, mỗi phát hiện có ít nhất một tham
   chiếu và mỗi tham chiếu khớp với trang đã đọc thành công.
2. **Cho trước** một trong hai trang tải lỗi và trang còn lại có dữ liệu đủ
   dùng. **Khi** lệnh hoàn tất, **thì** CLI trả báo cáo từ trang đọc được và
   thông báo trang nào bị bỏ qua.
3. **Cho trước** toàn bộ nguồn tải lỗi hoặc nội dung đọc được chưa đủ để trả
   lời. **Khi** lần chạy kết thúc, **thì** CLI báo thiếu dữ liệu và trả mã
   thoát khác 0.
4. **Cho trước** model đề xuất một mã nguồn lạ hoặc một đoạn trích không có
   trong nguồn đã đọc. **Khi** ứng dụng kiểm tra kết quả, **thì** CLI báo
   lỗi kiểm chứng và không xuất báo cáo thành công.

### Trường hợp biên

- Sai cú pháp, câu hỏi trống hoặc vượt quá ba URL bị từ chối trước khi xử lý.
  URL trùng lặp chỉ được đọc một lần.
- URL ngoài HTTP/HTTPS, đích mạng nội bộ và các chuyển hướng đến đích không
  công khai bị từ chối. Nội dung trang chỉ được xử lý như dữ liệu.
- Trang quá lớn, quá thời gian chờ hoặc chỉ trả trang đăng nhập được ghi
  nhận là nguồn không thể sử dụng. Người dùng vẫn thấy kết quả từ các nguồn
  còn lại khi chúng đủ để trả lời.

## Yêu cầu

- **FR-001** — CLI nhận câu hỏi có nội dung và từ một đến ba URL công khai
  do người dùng chỉ định. Báo cáo Markdown nằm trên `stdout`, thông tin
  tiến độ và lỗi nằm trên `stderr`.
- **FR-002** — Ứng dụng đọc nội dung văn bản từ các trang đã chỉ định. Mỗi
  lần tải có giới hạn thời gian và dung lượng. Nội dung trang và model
  không được tự mở rộng danh sách nguồn. Chính sách đích công khai áp
  dụng cả với chuyển hướng.
- **FR-003** — Báo cáo phải phân biệt câu trả lời, phát hiện và nguồn. Mỗi phát
  hiện tham chiếu ít nhất một nguồn đã đọc trong lần chạy đó. Ứng dụng kiểm
  tra mã nguồn và xác nhận đoạn trích xuất hiện trong nội dung đọc được
  trước khi xuất báo cáo. Danh sách nguồn dùng URL do ứng dụng ghi nhận.
- **FR-004** — Khi thiếu dữ liệu, model lỗi hoặc kiểm tra trích dẫn thất bại,
  CLI báo lý do ngắn gọn và trả mã thoát khác 0. Khi chỉ một phần nguồn tải
  lỗi, CLI được trả kết quả nếu phần còn lại hỗ trợ báo cáo.
- **FR-005** — Các ca nghiệm thu dùng trang và phản hồi model định trước để
  chạy offline. Luồng tra cứu và chế độ `--json` hiện tại có kiểm thử hồi quy.

### Thực thể chính

- **Yêu cầu nghiên cứu** — Câu hỏi và các URL người dùng chọn.
- **Nguồn đã đọc** — URL, kết quả đọc, nội dung dùng được và mã nguồn trong
  lần chạy.
- **Báo cáo** — Câu trả lời, phát hiện có trích dẫn và danh sách nguồn.

## Tiêu chí thành công

- **SC-001** — Ca hai nguồn trả đúng một báo cáo và mọi trích dẫn đều đối
  chiếu được với nội dung đã đọc.
- **SC-002** — Ca một nguồn lỗi vẫn trả báo cáo nếu nguồn còn lại đủ dữ liệu.
  Báo cáo có 0 trích dẫn đến nguồn lỗi.
- **SC-003** — Ca thiếu dữ liệu, sai nguồn và sai đoạn trích đều trả mã thoát
  khác 0 và có 0 báo cáo thành công. Ca URL không công khai thực hiện 0 lần
  kết nối đến đích bị chặn.
- **SC-004** — Toàn bộ các ca nghiệm thu lặp lại được offline.

## Giả định

- Lát cắt đầu tiên ưu tiên HTML hoặc văn bản công khai do người dùng cung
  cấp, dùng Groq đã cấu hình. Tự tìm nguồn, đọc PDF và xuất tệp có thể được
  xem xét ở các feature sau.
- Trích dẫn xác nhận nguồn và đoạn trích có thật trong lần đọc. Việc đánh
  giá một đoạn trích có đủ sức chứng minh mọi nhận định cần tiêu chí riêng.
- [Kế hoạch triển khai](plan.md) mô tả chính sách tải trang, cách trích xuất văn bản
  và các giới hạn xử lý.
