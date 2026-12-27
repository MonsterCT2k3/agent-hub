# Đặc tả tính năng — Đọc nguồn song song khi nghiên cứu

**Trạng thái** — Đã triển khai và kiểm chứng offline  
**Phạm vi** — Lát cắt đầu tiên của Phase 2, mở rộng [lệnh nghiên cứu hiện có](../004-research-from-sources/spec.md).

## Kịch bản người dùng và kiểm thử

### Nguồn chậm và nguồn nhanh (P1)

Người dùng chạy `agenthub research` với hai URL công khai. Một trang phản hồi
nhanh, trang kia bị giữ chờ. AgentHub bắt đầu đọc cả hai và báo nguồn nhanh đã
đọc xong ngay khi có kết quả. Khi nguồn chậm hoàn tất, AgentHub tổng hợp một
báo cáo từ hai nguồn. Người dùng thấy được nguồn nào đang chờ và khi nào bắt
đầu tổng hợp.

**Kiểm thử độc lập** — Dùng hai nguồn giả lập. Giữ nguồn đầu chờ bằng tín hiệu
kiểm thử, xác nhận nguồn thứ hai bắt đầu và được báo hoàn tất trước khi mở
khóa nguồn đầu. Xác nhận model chưa được gọi trong lúc còn nguồn đang đọc.

### Một nguồn tải lỗi (P2)

Một URL tải thành công và một URL hết thời gian chờ. AgentHub báo nguồn lỗi,
sau đó vẫn xuất báo cáo nếu nguồn đọc được đủ bằng chứng.

**Kiểm thử độc lập** — Dùng một nguồn trả văn bản, một nguồn trả lỗi và phản
hồi model cố định. Xác nhận báo cáo có trích dẫn đúng nguồn. Đảo thứ tự hoàn
tất của hai nguồn để kiểm tra mã trích dẫn vẫn đi theo thứ tự URL đã nhập.

### Trường hợp biên

- Một URL hợp lệ đi qua cùng quy trình và tạo một báo cáo nếu đủ bằng chứng.
- URL trùng theo quy tắc hiện có chỉ được đọc một lần.
- Nếu mọi nguồn thất bại, lệnh báo lỗi, không gọi model và không xuất báo cáo.
- Mã nguồn lạ hoặc đoạn trích sai vẫn khiến lệnh kết thúc lỗi trước khi in báo cáo.

## Yêu cầu

### Yêu cầu chức năng

- **FR-001** — Lệnh nhận câu hỏi và 1–3 URL như hiện tại. Mỗi URL hợp lệ, duy nhất
  có thể bắt đầu đọc trong khi URL khác đang chờ. Tối đa ba lượt đọc nguồn chạy
  đồng thời trong một lần gọi lệnh.
- **FR-002** — CLI báo trên `stderr` khi bắt đầu hoặc hoàn tất đọc từng nguồn,
  kèm kết quả đọc thành công hoặc lý do bỏ qua. Mỗi nguồn có một mã ổn định
  dựa trên thứ tự URL sau khi loại trùng, bất kể thứ tự hoàn tất.
- **FR-003** — Khi mọi nguồn đã có kết quả, gọi model tối đa một lần và chỉ
  gửi các nguồn đọc thành công. Với 0 nguồn dùng được, trả lỗi khác 0, giữ
  `stdout` trống và không gọi model.
- **FR-004** — Giữ chính sách URL công khai, kiểm tra chuyển hướng, giới hạn
  tải cho từng nguồn và kiểm tra đoạn trích của lệnh hiện tại. Báo cáo
  Markdown là kết quả duy nhất trên `stdout` khi thành công.
- **FR-005** — Các ca nghiệm thu chạy offline với nguồn và phản hồi model
  giả lập, kiểm tra chạy song song mà không phụ thuộc vào tốc độ máy.

### Thực thể chính

- **Lần đọc nguồn** — URL, mã nguồn và kết quả cuối cùng gồm văn bản hoặc
  lý do đã bỏ qua.
- **Lần chạy nghiên cứu** — Câu hỏi, danh sách nguồn và báo cáo nếu đủ
  bằng chứng đã kiểm tra.

## Tiêu chí thành công

- **SC-001** — Ca hai nguồn ghi nhận nguồn nhanh hoàn tất trong khi nguồn
  chậm còn chờ. Không có lần gọi model nào trước khi nguồn chậm kết thúc.
- **SC-002** — Ca một nguồn lỗi và một nguồn đủ bằng chứng gọi model đúng
  một lần, trả đúng một báo cáo và có 0 trích dẫn đến nguồn bị lỗi.
- **SC-003** — Đảo thứ tự hoàn tất không đổi mã ứng với từng URL. Ca tất cả
  nguồn lỗi không gọi model và có 0 báo cáo. Ca trích dẫn sai có 0 báo cáo.
- **SC-004** — Các ca nghiệm thu trên và kiểm thử hồi quy của CLI chạy offline.

## Giả định

- Giữ nguồn do người dùng cung cấp. Tự tìm nguồn thuộc mốc Deep Research.
- Mốc đầu tập trung điều phối quá trình đọc và theo dõi trạng thái từng nguồn.
  Dừng và tiếp tục từ một checkpoint thuộc lát cắt sau của Phase 2.
