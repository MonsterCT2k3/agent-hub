# Đặc tả tính năng — Đánh giá chất lượng báo cáo nghiên cứu

**Trạng thái** — Đề xuất chờ duyệt  
**Phạm vi** — Lát cắt đầu tiên của Phase 3 (Deep Research), mở rộng [tính năng nghiên cứu có checkpoint](../006-research-checkpoints/spec.md). Chưa bao gồm tự tìm nguồn trên web (sẽ là đặc tả riêng khi chủ dự án chọn nhà cung cấp tìm kiếm).

## Bối cảnh và vấn đề

Hiện tại AgentHub mới kiểm tra được **đoạn trích có tồn tại nguyên văn trong nguồn hay không**. Một báo cáo vẫn có thể vượt qua bước này nhưng:

- viết nhận định vượt quá hoặc bóp méo ý của đoạn trích,
- bỏ sót mâu thuẫn giữa hai nguồn,
- trả lời lạc trọng tâm câu hỏi gốc.

Tính năng này thêm một bước **đánh giá chất lượng độc lập** sau khi báo cáo đã vượt qua kiểm chứng trích dẫn nguyên văn, kèm một **bộ ca đánh giá cố định** để đo độ tin cậy của bước đánh giá đó.

## Kịch bản người dùng và kiểm thử

### Kiểm tra từng nhận định so với đoạn trích đã xác thực (P1)

Người dùng chạy `agenthub research` với tùy chọn bật kiểm tra chất lượng. Sau
khi báo cáo đã có các trích dẫn nguyên văn hợp lệ, AgentHub thực hiện một bước
kiểm tra riêng chỉ dùng câu hỏi gốc, câu trả lời, từng nhận định và các đoạn
trích tương ứng. Mỗi nhận định nhận nhãn nhị phân (`supported` hoặc
`unsupported`) kèm lý do ngắn gọn. Kết luận chung là `pass` khi mọi nhận định
đều `supported` và câu trả lời bám đúng câu hỏi; ngược lại là `needs_review`.

**Kiểm thử độc lập** — Dùng 1 báo cáo có 2 nhận định: nhận định 1 khớp trích
dẫn, nhận định 2 khẳng định quá đà so với trích dẫn. Xác nhận bước kiểm tra gắn
nhãn đúng `supported` cho nhận định 1, `unsupported` cho nhận định 2, kết luận
chung `needs_review`, hiển thị rõ mục đánh giá chất lượng và trả mã thoát báo
chưa đạt ngưỡng (`1`). Với báo cáo cả 2 nhận định đều `supported`, kết luận là
`pass` và trả mã thoát `0`.

### Giữ tương thích ngược và kết hợp với phiên đã lưu (P2)

Chạy `agenthub research` mà không bật kiểm tra chất lượng vẫn giữ nguyên hành
vi hiện tại (không thêm lượt gọi kiểm tra, không thêm chi phí, không thêm mục
đánh giá). Khi người dùng tiếp tục một phiên đang chờ hoặc cần thử lại, họ có
thể bật kiểm tra chất lượng cho bước tạo báo cáo mà không phải tải lại nguồn.

**Kiểm thử độc lập** — Chạy 1 phiên thường không bật kiểm tra (xác nhận đúng
`1` lượt gọi tổng hợp, `0` lượt kiểm tra). Tạm dừng 1 phiên rồi tiếp tục với
tùy chọn kiểm tra chất lượng (xác nhận `0` lần tải lại URL, `1` lượt tổng hợp,
`1` lượt kiểm tra).

### Bộ ca đánh giá hồi quy để đo chất lượng (P3)

Người dùng có một bộ ca đánh giá cố định đại diện cho các tình huống lỗi thực
tế của báo cáo nghiên cứu: nhận định bám sát trích dẫn, nhận định bịa thêm ý
ngoài trích dẫn, hai nguồn mâu thuẫn nhau, câu trả lời lệch câu hỏi, và nguồn
chứa chỉ dẫn giả mạo cố lái kết quả đánh giá. Khi chạy bộ đánh giá, người dùng
nhận bảng kết quả **Đạt / Không đạt** theo từng ca, tỷ lệ phát hiện báo cáo
lỗi, tỷ lệ báo cáo tốt không bị gắn cờ nhầm và tổng số lượt gọi kiểm tra.

**Kiểm thử độc lập** — Chạy bộ đánh giá offline trên tối thiểu 5 nhóm tình
huống trên với phản hồi kiểm tra giả lập. Xác nhận hệ thống phát hiện đúng ca
lỗi mong đợi, từ chối kết quả đánh giá thiếu/thừa mã nhận định, và in bảng tổng
kết rõ ràng.

### Trường hợp biên

- Nếu bước tổng hợp thất bại, thiếu bằng chứng, hoặc kiểm chứng trích dẫn
  nguyên văn không đạt, **không** chạy bước đánh giá chất lượng.
- Nếu phản hồi của bước kiểm tra bị lỗi định dạng, thiếu hoặc lặp mã nhận
  định, chứa mã nhận định lạ, hoặc kết luận `pass` trong khi vẫn còn nhận định
  `unsupported`, ứng dụng phải coi là kết quả kiểm tra không hợp lệ (trả lỗi
  khác `0`, giữ `stdout` trống, không xuất báo cáo).
- Khi kết quả kiểm tra là `needs_review`, vẫn cho phép hiển thị báo cáo kèm
  cảnh báo rõ ràng để người dùng kiểm tra thủ công, đồng thời trả mã thoát khác
  `0` để quy trình tự động biết báo cáo chưa đạt ngưỡng.
- Nội dung nguồn và nhận định vẫn là dữ liệu không đáng tin khi đưa vào bước
  kiểm tra; văn bản lý do từ bước kiểm tra cũng phải được thoát ký tự an toàn
  khi hiển thị.
- Không được lưu khóa API, cookie hay thông tin xác thực trong kết quả hay bản
  lưu đánh giá.

## Yêu cầu

### Yêu cầu chức năng

- **FR-001** — Cung cấp tùy chọn bật bước đánh giá chất lượng cho báo cáo đã
  vượt qua kiểm chứng trích dẫn nguyên văn. Mặc định không bật để giữ nguyên
  hành vi, chi phí và tốc độ của lệnh hiện tại.
- **FR-002** — Bước đánh giá chất lượng chạy tối đa `1` lượt cho mỗi báo cáo,
  chỉ nhận câu hỏi gốc, câu trả lời, danh sách nhận định có mã định danh nội bộ
  và các đoạn trích đã xác thực tương ứng (không gửi URL hay toàn bộ HTML gốc).
- **FR-003** — Kết quả đánh giá phải tuân thủ hợp đồng nhị phân rõ ràng:
  - Mỗi nhận định trong báo cáo có đúng một đánh giá (`supported` hoặc
    `unsupported`) kèm lý do ngắn gọn không rỗng.
  - Đánh giá tổng thể gồm cờ trả lời đúng câu hỏi (`answers_question`: đúng/sai),
    trạng thái chung (`pass` hoặc `needs_review`) và tóm tắt ngắn.
  - Quy tắc tính trạng thái do **ứng dụng** quyết định (không phó mặc hoàn toàn
    cho model): chỉ được `pass` khi `answers_question` là đúng **và** 100% nhận
    định đều `supported`; mọi trường hợp khác bắt buộc là `needs_review`.
- **FR-004** — Nếu phản hồi đánh giá sai cấu trúc, thiếu/lặp/sai mã nhận định
  hoặc dịch vụ kiểm tra gặp lỗi, ứng dụng trả mã thoát khác `0`, giữ `stdout`
  trống và báo lỗi an toàn trên `stderr`.
- **FR-005** — Khi bước đánh giá hợp lệ:
  - Trạng thái `pass`: xuất báo cáo kèm mục đánh giá chất lượng, trả mã thoát `0`.
  - Trạng thái `needs_review`: xuất báo cáo kèm mục đánh giá chất lượng nêu rõ
    nhận định bị gắn cờ và lý do, ghi cảnh báo tóm tắt trên `stderr`, trả mã
    thoát `1`.
- **FR-006** — Khi kết hợp với phiên đã tạm dừng, bước tiếp tục vẫn thực hiện
  `0` lần tải lại URL và vẫn kiểm tra trích dẫn nguyên văn trước khi gọi đánh
  giá chất lượng. Nếu bước đánh giá gặp lỗi kỹ thuật, phiên không bị khóa ở
  trạng thái hoàn thành giả.
- **FR-007** — Cung cấp một bộ ca đánh giá hồi quy cố định (tối thiểu 6 ca bao
  phủ nhận định đúng, nhận định suy diễn quá đà, hai nguồn mâu thuẫn, trả lời
  lệch câu hỏi, chỉ dẫn giả mạo trong nguồn, và phản hồi đánh giá không hợp lệ)
  kèm báo cáo tổng hợp **Đạt / Không đạt**, số ca đúng, số ca báo động giả và
  số lượt kiểm tra.
- **FR-008** — Mọi kiểm tra chức năng và bộ đánh giá mặc định chạy hoàn toàn
  offline, không cần khóa API hay truy cập mạng.

### Thực thể chính

- **Đánh giá nhận định** — Mã nhận định nội bộ (`F1`–`Fn`), nhãn nhị phân
  (`supported` / `unsupported`) và lý do ngắn gọn.
- **Kết quả kiểm tra chất lượng** — Cờ `answers_question`, danh sách đánh giá
  nhận định khớp 1–1 với báo cáo, tóm tắt và trạng thái cuối (`pass` /
  `needs_review`) do ứng dụng cưỡng chế.
- **Ca đánh giá hồi quy** — Đầu vào cố định (câu hỏi, nguồn, báo cáo cần kiểm
  tra), kỳ vọng nhị phân cho từng nhận định/trạng thái chung và kết quả đối
  chiếu thực tế.

## Tiêu chí thành công

- **SC-001** — Ca không bật kiểm tra chất lượng thực hiện `0` lượt đánh giá và
  giữ nguyên kết quả cũ.
- **SC-002** — Ca bật kiểm tra với báo cáo hợp lệ thực hiện đúng `1` lượt đánh
  giá sau khi trích dẫn nguyên văn đạt; trả `pass` (mã thoát `0`) khi mọi nhận
  định `supported` và `answers_question` đúng.
- **SC-003** — Ca có ít nhất `1` nhận định `unsupported` hoặc
  `answers_question` sai luôn bị ứng dụng cưỡng chế thành `needs_review` (mã
  thoát `1`, vẫn hiển thị rõ nhận định nào bị gắn cờ), kể cả khi phản hồi thô
  từ bước kiểm tra tự ghi `pass`.
- **SC-004** — Các ca phản hồi kiểm tra lỗi (thiếu/lặp/lạ mã nhận định hoặc lỗi
  dịch vụ) đều trả mã thoát `1`, `stdout` trống và `0` báo cáo bị xuất nhầm.
- **SC-005** — Bộ ca đánh giá hồi quy offline có tối thiểu `6` ca bao phủ đủ 5
  nhóm lỗi/tình huống và in bảng tổng hợp Đạt/Không đạt rõ ràng với `100%` ca
  kỳ vọng chạy ổn định không cần mạng.

## Giả định

- Bước đánh giá chất lượng dùng cùng nhà cung cấp model hiện có (không thêm nhà
  cung cấp hay thư viện ngoài mới); dùng thang nhị phân (`supported` /
  `unsupported`) thay vì thang điểm 1–100 để giảm mơ hồ và dễ hiệu chỉnh.
- Tự động viết lại báo cáo (evaluator-optimizer loop) chưa nằm trong lát cắt
  này; bước đầu chỉ phát hiện và báo cáo minh bạch để người dùng kiểm chứng và
  đo lường.
- Chạy đánh giá trực tiếp trên model thật là tùy chọn và tách khỏi bộ kiểm thử
  offline mặc định.
- Tìm nguồn tự động từ câu hỏi (web search) và đọc PDF sẽ có đặc tả riêng ở
  lát cắt tiếp theo của Phase 3.
