# Đặc tả tính năng — Tạm dừng, lưu trạng thái và tiếp tục phiên nghiên cứu

**Trạng thái** — Đã triển khai và kiểm chứng offline  
**Phạm vi** — Lát cắt tiếp theo của Phase 2, mở rộng [đọc nguồn song song khi nghiên cứu](../005-parallel-research/spec.md).

## Kịch bản người dùng và kiểm thử

### Tạm dừng để kiểm tra nguồn trước khi tổng hợp (P1)

Người dùng chạy `agenthub research` với 1–3 URL công khai và bật chế độ tạm
dừng để kiểm duyệt nguồn. AgentHub đọc song song các nguồn như hiện tại, lưu lại
trạng thái phiên nghiên cứu cùng một mã phiên duy nhất, báo kết quả từng nguồn
(`S1`–`S3`: đọc được hay bị bỏ qua, độ dài nội dung, URL đã xác thực), rồi dừng
lại **mà chưa gọi model**. Người dùng quyết định có tiếp tục tổng hợp hay không.

**Kiểm thử độc lập** — Chạy với 2 nguồn giả lập và bật tạm dừng. Xác nhận cả
2 nguồn đã được đọc, mã phiên và tóm tắt nguồn được xuất ra, **số lần gọi model
bằng 0**, và trạng thái phiên được lưu lại để dùng cho bước tiếp theo.

### Tiếp tục phiên đã lưu mà không tải lại nguồn (P2)

Từ mã phiên đang chờ, người dùng yêu cầu tiếp tục nghiên cứu. AgentHub khôi
phục đúng câu hỏi và các nguồn đọc được từ bản lưu (giữ nguyên mã `S1`–`S3` và
URL đã xác thực), **không tải lại bất kỳ URL nào**, gọi model tổng hợp tối đa
1 lần, kiểm chứng trích dẫn như hiện tại và xuất báo cáo Markdown. Nếu lần tổng
hợp trước bị lỗi (ví dụ hết hạn mức hoặc mất kết nối), người dùng có thể tiếp
tục lại từ cùng bản lưu mà vẫn không phải đọc lại nguồn.

**Kiểm thử độc lập** — Tạm dừng một phiên có 2 nguồn (1 thành công, 1 lỗi), sau
đó chạy tiếp tục với hàm đọc nguồn đặt bẫy báo lỗi nếu bị gọi lại. Xác nhận 0
lần tải lại URL, model được gọi đúng 1 lần chỉ với nguồn thành công, và báo cáo
chứa đúng mã nguồn và trích dẫn đã kiểm chứng.

### Từ chối mã phiên lỗi hoặc dữ liệu không hợp lệ (P3)

Người dùng yêu cầu tiếp tục với một mã phiên không tồn tại, có ký tự đường dẫn
không an toàn, dữ liệu lưu bị hỏng/thiếu, hoặc phiên đã hoàn thành trước đó.
AgentHub dừng với thông báo rõ ràng, không gọi model ngoài ý muốn và không xuất
báo cáo.

**Kiểm thử độc lập** — Thử tiếp tục với mã phiên không tồn tại, mã chứa ký tự
ngoài quy định, bản lưu bị sửa hỏng, và mã phiên đã hoàn thành. Xác nhận tất cả
đều trả lỗi khác 0, `stdout` trống và không phát sinh lượt gọi model.

### Trường hợp biên

- Chạy `agenthub research` không bật tạm dừng vẫn chạy thẳng một mạch và xuất
  báo cáo như hiện tại (tương thích ngược).
- Nếu mọi nguồn đều lỗi khi bật tạm dừng, lệnh báo lỗi, không gọi model, không
  xuất báo cáo và không tạo phiên chờ vô ích.
- Khi nạp lại phiên để tổng hợp, nội dung nguồn đã lưu vẫn được coi là dữ liệu
  không đáng tin: phải giữ nguyên bước kiểm chứng trích dẫn nguyên văn và thoát
  ký tự an toàn khi xuất Markdown.
- Nếu trích dẫn sai hoặc bằng chứng không đủ khi tiếp tục, lệnh báo lỗi, không
  xuất báo cáo và giữ phiên ở trạng thái có thể xem xét/thử lại (không đánh dấu
  là đã hoàn thành).
- Bản lưu không bao giờ chứa khóa API, cookie, hay thông tin xác thực.

## Yêu cầu

### Yêu cầu chức năng

- **FR-001** — Người dùng có thể chạy `agenthub research` ở chế độ tạm dừng sau
  bước đọc nguồn. Khi đó, sau khi mọi nguồn hoàn tất (đọc song song như hiện
  tại) và có ít nhất 1 nguồn dùng được, AgentHub lưu lại trạng thái phiên gồm mã
  phiên, câu hỏi, trạng thái từng nguồn (`S1`–`S3`), URL đã xác thực và văn bản
  đã trích xuất; xuất tóm tắt trạng thái và mã phiên; kết thúc mà không gọi model.
- **FR-002** — Người dùng có thể tiếp tục một phiên đang chờ hoặc chưa hoàn tất
  bằng mã phiên mà không cần nhập lại câu hỏi hay URL. Bước tiếp tục không được
  tải lại nguồn, phải giữ nguyên mã `S1`–`S3` và thứ tự nguồn, gọi model tối đa
  1 lần và chỉ xuất báo cáo khi mọi trích dẫn vượt qua kiểm chứng nguyên văn.
- **FR-003** — Mỗi phiên có vòng đời trạng thái rõ ràng: đang chờ tiếp tục, đã
  hoàn thành, hoặc chưa hoàn tất do lỗi tổng hợp/kiểm chứng. Chỉ cho phép tiếp
  tục ở trạng thái đang chờ hoặc lỗi tổng hợp/kiểm chứng. Tiếp tục một phiên đã
  hoàn thành phải trả lỗi khác 0, giữ `stdout` trống và không gọi model.
- **FR-004** — Lệnh mặc định (không bật tạm dừng) giữ nguyên hành vi chạy một
  mạch hiện tại, trả về báo cáo Markdown duy nhất trên `stdout` khi thành công.
- **FR-005** — Nếu mọi nguồn đọc lỗi khi bật tạm dừng, lệnh trả lỗi khác 0, giữ
  `stdout` trống, không gọi model và không lưu phiên chờ rỗng.
- **FR-006** — Khi tiếp tục, hệ thống phải kiểm tra định dạng mã phiên (từ chối
  ký tự điều hướng thư mục hoặc không hợp lệ) và tính hợp lệ của bản lưu. Bản
  lưu không tồn tại, bị hỏng hoặc thiếu trường bắt buộc phải trả lỗi khác 0,
  `stdout` trống và không gọi model.
- **FR-007** — Bản lưu trạng thái không được chứa khóa API, cookie hay thông tin
  xác thực. Thông báo lỗi và tiến độ không được làm lộ khóa API hoặc nội dung
  đầy đủ của trang nguồn ngoài phần tóm tắt cần thiết.
- **FR-008** — Toàn bộ kịch bản tạm dừng, tiếp tục không tải lại nguồn, thử lại
  sau lỗi model, phiên đã hoàn thành và lỗi bản lưu phải chạy được offline với
  nguồn và phản hồi model giả lập.

### Thực thể chính

- **Phiên nghiên cứu đã lưu (Checkpoint)** — Định danh phiên duy nhất, câu hỏi,
  trạng thái vòng đời (`awaiting_approval`, `completed`, `synthesis_failed`),
  danh sách kết quả nguồn và thông tin thời điểm tạo/cập nhật.
- **Kết quả nguồn trong bản lưu** — Mã nguồn ổn định (`S1`–`S3`), trạng thái
  (đọc được hoặc bị bỏ qua), URL đã xác thực (hoặc tên miền an toàn khi lỗi),
  lý do bỏ qua (nếu lỗi), độ dài văn bản và văn bản đã trích xuất (nếu đọc được).
- **Lệnh tiếp tục** — Tham chiếu đến một mã phiên đã tồn tại để thực thi tiếp
  từ điểm dừng mà không lặp lại bước đọc nguồn.

## Tiêu chí thành công

- **SC-001** — Ca tạm dừng với 2 nguồn (1 nguồn chậm, 1 nguồn nhanh) hoàn thành
  việc đọc cả 2, tạo đúng 1 bản lưu với mã phiên, in tóm tắt cả 2 nguồn và có
  `0` lần gọi model.
- **SC-002** — Ca tiếp tục từ bản lưu trên thực hiện `0` lần tải lại URL, gọi
  model đúng `1` lần, giữ nguyên mã `S1`–`S3` và xuất đúng 1 báo cáo Markdown có
  trích dẫn đã kiểm chứng.
- **SC-003** — Ca lỗi model trong lần tiếp tục đầu vẫn giữ nguyên bản lưu ở trạng
  thái có thể thử lại; lần tiếp tục thứ hai hoàn tất báo cáo với `0` lần tải lại
  URL.
- **SC-004** — Cả 4 ca không hợp lệ (mã không tồn tại, mã chứa ký tự đường dẫn,
  bản lưu hỏng, phiên đã hoàn thành) đều trả mã thoát khác 0, `stdout` trống và
  `0` lần gọi model.
- **SC-005** — Toàn bộ kịch bản trên cùng kiểm thử hồi quy hiện có chạy offline
  và không phụ thuộc khóa API hay dịch vụ mạng.

## Giả định

- Lưu trữ bản lưu ở máy cục bộ phục vụ CLI một người dùng; đồng bộ từ xa hay
  phân quyền nhiều người dùng nằm ngoài phạm vi này.
- Nguồn vẫn do người dùng cung cấp (1–3 URL công khai). Tự tìm nguồn thuộc mốc
  Deep Research (Phase 3).
- Cách thức lưu trữ và công cụ điều phối đồ thị sẽ được đánh giá và chốt ở bước
  lập kế hoạch (`plan.md`), bám theo quy tắc áp dụng framework tăng dần của dự án.
- Lệnh tiếp tục cho phép giữ nguyên phạm vi dữ liệu đã đọc; chỉnh sửa/bổ sung URL
  mới giữa chừng nằm ngoài phạm vi lát cắt này.
