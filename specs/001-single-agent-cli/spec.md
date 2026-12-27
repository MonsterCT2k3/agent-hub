# Đặc tả tính năng — CLI single-agent

**Nhánh tính năng** — Chưa có nhánh riêng

**Ngày tạo** — 2026-12-26

**Trạng thái** — Đã duyệt ngày 2026-12-26

**Yêu cầu ban đầu** — Xây dựng CLI single-agent cho Phase 1, chạy qua SDK của
nhà cung cấp model, dùng một công cụ chỉ đọc, kiểm tra đối số và giới hạn số lượt.
Định nghĩa tiêu chí nghiệm thu cho luồng thành công, đối số sai, lỗi công cụ và hết lượt.

## Kịch bản người dùng và kiểm thử

### Kịch bản 1 — Nhận câu trả lời dựa trên tra cứu (Ưu tiên P1)

Là người đang học cách agent sử dụng công cụ, tôi muốn gửi một yêu cầu bằng ngôn
ngữ tự nhiên, thấy thời điểm agent tra cứu và nhận câu trả lời dựa trên dữ liệu tìm được.

**Lý do ưu tiên** — Đây là luồng chạy trọn vẹn qua CLI có sử dụng công cụ.

**Kiểm thử độc lập** — Cho CLI chạy với một chuỗi phản hồi model định trước và
một mục có giá trị đã biết trong danh mục tra cứu.

**Tình huống nghiệm thu**

1. **Cho trước** một yêu cầu hợp lệ và model yêu cầu tra cứu một chủ đề có trong
   danh mục. **Khi** người dùng chạy CLI, **thì** công cụ chạy đúng một lần, agent
   nhận được mục tương ứng và CLI trả câu trả lời có chứa giá trị đã biết, với mã
   thoát thành công.
2. **Cho trước** một yêu cầu hợp lệ mà model có thể trả lời trực tiếp. **Khi**
   người dùng chạy CLI, **thì** CLI trả câu trả lời thành công và công cụ chạy
   0 lần.

### Kịch bản 2 — Phục hồi khi đối số công cụ sai (Ưu tiên P2)

Là người phát triển, tôi muốn biết vì sao yêu cầu tra cứu bị từ chối và quan sát
model sửa đối số trong cùng một lần chạy.

**Lý do ưu tiên** — Đầu ra sai từ model cần được phát hiện trước khi công cụ chạy.

**Kiểm thử độc lập** — Cho model phát một yêu cầu tra cứu có đối số sai, rồi
phát một yêu cầu hợp lệ.

**Tình huống nghiệm thu**

1. **Cho trước** một yêu cầu tra cứu thiếu đối số, có đối số rỗng, sai kiểu hoặc
   thừa đối số. **Khi** ứng dụng kiểm tra yêu cầu, **thì** công cụ chạy 0 lần,
   CLI báo lỗi kiểm tra đối số và model nhận được thông tin về đối số sai nếu
   còn lượt.
2. **Cho trước** model đã nhận phản hồi về đối số sai và còn đủ lượt để gửi yêu
   cầu đã sửa rồi dùng kết quả. **Khi** model yêu cầu tra cứu một chủ đề hợp lệ,
   **thì** công cụ chạy đúng một lần tính trên toàn bộ lần chạy và CLI có thể
   trả câu trả lời thành công.

### Kịch bản 3 — Báo đúng lỗi tra cứu (Ưu tiên P2)

Là người phát triển, tôi muốn biết lần tra cứu nào thất bại và agent có phục hồi được hay không.

**Lý do ưu tiên** — Người dùng cần thấy lỗi công cụ ngay cả khi agent tiếp tục và trả lời được.

**Kiểm thử độc lập** — Mô phỏng một lượt tra cứu hợp lệ nhưng công cụ báo lỗi.
Sau đó cho model thử một yêu cầu tra cứu đã sửa rồi trả lời, hoặc báo rõ rằng nó
không thể trả lời.

**Tình huống nghiệm thu**

1. **Cho trước** một lượt tra cứu hợp lệ bị lỗi và lần chạy vẫn còn lượt.
   **Khi** agent xử lý lỗi, **thì** CLI báo lỗi công cụ, model nhận thông tin
   lỗi đã loại bỏ dữ liệu nhạy cảm và ứng dụng không tự động lặp lại lượt tra cứu đã lỗi.
2. **Cho trước** một lượt tra cứu lỗi, sau đó một lượt tra cứu khác thành công
   trong giới hạn. **Khi** model dùng kết quả tra cứu thành công, **thì** CLI
   trả câu trả lời và thông báo lỗi trước đó vẫn hiển thị.
3. **Cho trước** model báo rằng nó không thể trả lời sau khi tra cứu lỗi.
   **Khi** lần chạy kết thúc, **thì** CLI thông báo kết quả đó và trả mã thoát khác 0.

### Kịch bản 4 — Dừng khi hết lượt (Ưu tiên P1)

Là người dùng CLI, tôi muốn thấy thông báo khi agent dùng hết số lượt cho phép
và biết chắc lần chạy đã dừng.

**Lý do ưu tiên** — Giới hạn số lượt giúp kiểm soát chi phí và tránh chạy vô hạn.

**Kiểm thử độc lập** — Cho model chỉ trả về yêu cầu gọi công cụ cho đến khi chạm giới hạn.

**Tình huống nghiệm thu**

1. **Cho trước** một lần chạy có giới hạn bốn lượt. **Khi** phản hồi thứ tư vẫn
   yêu cầu gọi công cụ, **thì** CLI báo hết lượt, trả mã thoát khác 0, không
   tra cứu ở lượt thứ tư và không gửi yêu cầu thứ năm đến model.
2. **Cho trước** một lần chạy còn đúng một lượt. **Khi** lượt đó trả về câu
   trả lời cuối cùng, **thì** CLI trả câu trả lời thành công.

### Trường hợp biên

- Yêu cầu rỗng hoặc chỉ chứa khoảng trắng bị từ chối trước khi gọi model.
  Thiếu thông tin xác thực hoặc cấu hình model sai có thông báo lỗi riêng.
- Nếu model yêu cầu một công cụ không có hoặc yêu cầu nhiều lần gọi công cụ
  trong cùng một phản hồi, ứng dụng từ chối toàn bộ. Nếu còn lượt, model nhận
  phản hồi và có thể gửi lại một yêu cầu tra cứu hợp lệ.
- Yêu cầu tra cứu đúng định dạng nhưng chủ đề không có trong danh mục trả kết
  quả riêng là không tìm thấy. Model có thể thử chủ đề khác nếu còn lượt.
- Khi lần gọi model hết thời gian chờ, nhà cung cấp không khả dụng hoặc phản hồi
  không thể sử dụng, CLI dừng, thông báo lỗi rõ ràng và trả mã thoát khác 0.

## Yêu cầu

### Yêu cầu chức năng

- **FR-001** — Mỗi lần chạy, CLI phải nhận một yêu cầu bằng ngôn ngữ tự nhiên
  có nội dung. Các lệnh hiển thị trợ giúp và phiên bản giữ hành vi hiện có.
- **FR-002** — Mỗi lần chạy phải dùng một model đã cấu hình qua tích hợp nhà
  cung cấp được phê duyệt. Nếu còn lượt, model phải nhận kết quả công cụ hoặc
  thông tin từ chối trong lượt kế tiếp của cùng lần chạy. Mỗi lần gọi CLI
  bắt đầu với trạng thái mới.
- **FR-003** — Agent chỉ được dùng một công cụ chỉ đọc. Công cụ tra cứu chủ đề
  trong danh mục cố định về thông tin công khai của AgentHub, rồi trả về mục
  khớp hoặc kết quả không tìm thấy. Công cụ chỉ nhận một đối số là chuỗi chủ đề
  có nội dung và quyền truy cập giới hạn trong danh mục đó.
- **FR-004** — Ứng dụng phải kiểm tra tên công cụ, số lần gọi được yêu cầu và
  đối số trước khi chạy công cụ. Đối số thiếu, thừa, rỗng hoặc sai kiểu đều bị
  từ chối. Nếu phản hồi yêu cầu một công cụ không có hoặc chứa nhiều yêu cầu
  gọi công cụ cùng lúc, ứng dụng không thực thi bất kỳ yêu cầu nào trong lượt đó.
- **FR-005** — Khi công cụ lỗi, ứng dụng phải tạo kết quả lỗi đã loại bỏ dữ
  liệu nhạy cảm. Nếu còn lượt, model phải nhận kết quả đó và có thể yêu cầu
  một lần tra cứu mới. Ứng dụng không tự động thử lại trong phạm vi tính năng này.
- **FR-006** — Mỗi lần chạy có tối đa bốn lượt gọi model. Ở mỗi lượt được phép
  dùng công cụ, ứng dụng chỉ chạy công cụ tối đa một lần. Một lượt được tính
  ngay khi yêu cầu được gửi đến model, bất kể kết quả. Ở lượt cuối cùng, CLI
  chấp nhận câu trả lời cuối cùng hoặc thông báo rõ rằng model không thể trả lời.
  Nếu phản hồi vẫn chứa yêu cầu gọi công cụ, CLI phải dừng trước khi thực thi và
  báo hết lượt.
- **FR-007** — Khi thành công, CLI phải ghi câu trả lời cuối cùng vào đầu ra
  chuẩn (`stdout`) và trả mã thoát 0. Khi đầu vào sai, thiết lập thất bại,
  model báo không thể trả lời, model gặp lỗi hoặc hết lượt, CLI phải ghi thông
  báo rõ ràng vào đầu ra lỗi chuẩn (`stderr`) và trả mã thoát khác 0. Tiến độ
  từng lượt, tra cứu thành công, yêu cầu bị từ chối, kết quả không tìm thấy và
  lỗi thực thi cũng phải hiển thị trên `stderr`. Thông báo không chứa thông tin
  xác thực, dữ liệu thô từ nhà cung cấp hoặc suy luận nội bộ của model.
- **FR-008** — Mỗi lần gọi model phải có giới hạn thời gian chờ. Nếu hết thời
  gian chờ, nhà cung cấp gặp lỗi hoặc phản hồi không thể sử dụng, CLI phải
  kết thúc lần chạy và xác định loại lỗi.
- **FR-009** — Bộ kiểm thử nghiệm thu mặc định phải bao phủ luồng tra cứu thành
  công, trả lời trực tiếp, kiểm tra đối số, lỗi công cụ và giới hạn số lượt.
  Các bài kiểm thử dùng phản hồi model định trước và chạy được khi không có
  thông tin xác thực hay dịch vụ bên ngoài.

### Thực thể chính

- **Lần chạy** — Một yêu cầu của người dùng, giới hạn số lượt, chuỗi kết quả
  theo thứ tự và kết quả cuối.
- **Yêu cầu gọi công cụ** — Một đề nghị tra cứu, gồm tên công cụ và chủ đề.
- **Kết quả công cụ** — Mục khớp trong danh mục, kết quả không tìm thấy, yêu cầu
  bị từ chối khi kiểm tra hoặc lỗi thực thi đã loại bỏ dữ liệu nhạy cảm.

## Tiêu chí thành công

### Kết quả đo được

- **SC-001** — Cả hai luồng thành công đều trả câu trả lời và mã thoát 0. Luồng
  tra cứu chứa giá trị mong đợi từ danh mục và chạy công cụ đúng một lần.
  Luồng trả lời trực tiếp chạy công cụ 0 lần.
- **SC-002** — Cả bốn dạng đối số sai đều có thông báo lỗi kiểm tra và chạy công
  cụ 0 lần đối với yêu cầu bị từ chối. Yêu cầu đã sửa có thể hoàn tất trong cùng
  một lần chạy.
- **SC-003** — Các kịch bản công cụ gặp lỗi đều có thông báo lỗi. Nếu phục hồi
  được, CLI trả câu trả lời sau một lượt tra cứu thành công. Nếu model báo không
  thể trả lời, CLI thoát với mã khác 0.
- **SC-004** — Kịch bản hết lượt dừng đúng sau bốn lượt gọi model và không
  tra cứu ở lượt thứ tư. Câu trả lời cuối cùng ở lượt thứ tư vẫn thành công.
- **SC-005** — Có thể lặp lại các bài nghiệm thu offline, không cần API key.
  Với cùng chuỗi phản hồi định trước, mã thoát, số lần chạy công cụ và loại
  thông báo đều nhất quán giữa các lần kiểm thử.

## Giả định

- Mặc định đề xuất là tối đa bốn lượt gọi model và một danh mục chủ đề AgentHub cố
  định. Danh mục giúp kiểm thử với đầu vào và đầu ra đã biết mà không cần dữ liệu
  bên ngoài. Công cụ không ghi tệp, chạy lệnh shell hay truy cập mạng.
- Chạy với model thật cần quyền truy cập nhà cung cấp được chọn ở bước lập kế
  hoạch theo [ADR 0005](../../docs/adr/0005-multi-provider-strategy.md).
  Việc dùng SDK của nhà cung cấp là định hướng đã duyệt trong
  [ADR 0004](../../docs/adr/0004-progressive-framework-adoption.md).
- Đây là tính năng đầu tiên của Phase 1. Streaming, đầu ra có cấu trúc tổng quát,
  tự động thử lại, theo dõi mức sử dụng, so sánh framework, công cụ bổ sung và
  lưu lịch sử hội thoại nằm ngoài phạm vi tính năng này.
