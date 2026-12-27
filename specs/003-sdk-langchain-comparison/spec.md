# Đặc tả tính năng — So sánh SDK trực tiếp với LangChain

**Nhánh tính năng** — Chưa có nhánh riêng

**Ngày tạo** — 2026-12-27

**Trạng thái** — Đã duyệt ngày 2026-12-27

**Yêu cầu ban đầu** — Làm một bài thực hành so sánh vòng lặp single-agent hiện
tại với vòng lặp do LangChain điều phối. Dùng cùng bài toán tra cứu để thấy phần
việc framework đảm nhiệm và các quy tắc AgentHub vẫn phải thực thi.

## Kịch bản người dùng và kiểm thử

### Kịch bản 1 — Đối chiếu một lần tra cứu thành công (Ưu tiên P1)

Là người đang học cách xây agent, tôi muốn chạy hai phiên bản với cùng một tình
huống và xem thứ tự gọi model, chạy công cụ và trả câu trả lời.

**Kiểm thử độc lập** — Dùng cùng câu hỏi về AgentHub, cùng mục danh mục và
cùng chuỗi phản hồi model định trước cho hai phiên bản.

**Tình huống nghiệm thu**

1. **Cho trước** model yêu cầu tra `AgentHub` rồi trả lời dựa trên kết quả.
   **Khi** chạy bài so sánh offline, **thì** mỗi phiên bản ghi nhận hai lượt
   gọi model, một lần chạy tra cứu và kết quả thành công có chứa câu mô tả
   trong danh mục.
2. **Cho trước** bài so sánh đã chạy xong. **Khi** người học xem kết quả và
   hướng dẫn, **thì** có thể xác định ở từng phiên bản thành phần nào gọi
   model, chuyển kết quả tool, áp dụng quy tắc thực thi và kết thúc vòng lặp.

### Kịch bản 2 — Quan sát cách hai phiên bản xử lý lỗi (Ưu tiên P1)

Là người phát triển, tôi muốn thấy agent phản ứng ra sao khi model gửi đối số
sai hoặc khi code tra cứu gặp lỗi.

**Kiểm thử độc lập** — Dùng hai tình huống riêng với cùng các phản hồi định
trước trên hai phiên bản. Tình huống thứ nhất cho model sửa đối số. Tình huống
thứ hai tạo lỗi công cụ và cho model kết thúc với thông báo không thể trả lời.

**Tình huống nghiệm thu**

1. **Cho trước** chuỗi yêu cầu tra cứu `{"topic": 7}`, rồi tra cứu với
   `{"topic": "AgentHub"}`, rồi trả lời. **Khi** chạy hai phiên bản, **thì**
   cả hai từ chối yêu cầu đầu, gửi thông tin lỗi về model và chỉ thực thi
   yêu cầu đã sửa. Mỗi phiên bản ghi nhận ba lượt gọi model, một lần chạy
   công cụ và kết quả thành công.
2. **Cho trước** model yêu cầu một lượt tra cứu hợp lệ nhưng công cụ gặp lỗi,
   rồi model báo không thể trả lời. **Khi** chạy hai phiên bản, **thì** mỗi
   phiên bản ghi nhận hai lượt gọi model, một lần chạy công cụ bị lỗi và kết
   thúc với trạng thái không thể trả lời. Thông báo giữ được loại lỗi mà
   không lộ chi tiết nội bộ.

### Kịch bản 3 — Kiểm tra giới hạn thực thi (Ưu tiên P1)

Là người chạy thử, tôi muốn xem hai phiên bản thực thi cùng một giới hạn để
so sánh nơi mỗi phiên bản áp dụng điều kiện dừng.

**Kiểm thử độc lập** — Cho model liên tục yêu cầu một lượt tra cứu hợp lệ
trong bốn lượt, rồi chạy một biến thể có câu trả lời ở lượt thứ tư.

**Tình huống nghiệm thu**

1. **Cho trước** cả bốn phản hồi đều yêu cầu tra cứu. **Khi** chạy hai phiên
   bản, **thì** mỗi phiên bản ghi nhận bốn lượt gọi model, ba lần chạy công
   cụ và kết thúc với trạng thái hết lượt. Yêu cầu tra cứu ở lượt thứ tư
   không được thực thi.
2. **Cho trước** ba lượt đầu tra cứu và lượt thứ tư trả câu trả lời cuối.
   **Khi** chạy hai phiên bản, **thì** cả hai chấp nhận câu trả lời với đúng bốn
   lượt gọi model.

### Trường hợp biên

- Yêu cầu công cụ ngoài danh sách cho phép hoặc nhiều lời gọi trong một phản
  hồi bị từ chối toàn bộ. Kết quả so sánh phải thể hiện 0 lần thực thi đối
  với yêu cầu bị từ chối.
- Mỗi lần chạy có trạng thái riêng. Kết quả công cụ và bộ đếm của phiên bản
  này không được chuyển sang phiên bản kia hoặc sang lần chạy sau.
- Khi mô phỏng lỗi nhà cung cấp ở yêu cầu đầu tiên, mỗi phiên bản ghi một
  lượt gọi model, 0 lượt thực thi công cụ và kết thúc với trạng thái lỗi model.
- Nếu có chạy thử model thật, cả hai dùng cùng nhà cung cấp, model, câu hỏi
  và giới hạn. Kết quả đó được ghi riêng với kết quả offline. Nếu một lần gặp
  lỗi truy cập hoặc hết hạn mức, ghi rõ trạng thái thay vì suy ra phiên bản
  nào có chất lượng trả lời tốt hơn.

## Yêu cầu

### Yêu cầu chức năng

- **FR-001** — Có một bài thực hành tách biệt với CLI đang dùng. Bài thực hành
  phải chạy được vòng lặp SDK trực tiếp hiện tại và một agent mà LangChain
  điều phối các lượt gọi model và xử lý yêu cầu công cụ. Hai phiên bản dùng
  cùng công cụ tra cứu chỉ đọc `lookup_topic` và cùng dữ liệu danh mục.
- **FR-002** — Mỗi phiên bản ghi nhận tối đa bốn yêu cầu tới model. Mỗi lượt
  đủ điều kiện chạy tối đa một công cụ. Lượt thứ tư có thể trả câu trả lời
  cuối, nhưng không thể thực thi yêu cầu công cụ. Bộ đếm bao gồm mọi yêu cầu
  model của quá trình xử lý bài toán, kể cả yêu cầu phát sinh bên trong
  framework nếu có.
- **FR-003** — Cả hai phiên bản phải áp dụng các quy tắc thực thi bên ngoài
  model. Kiểm tra tên công cụ, số lời gọi và đối số trước khi chạy. Đối số
  `topic` phải là chuỗi có nội dung. Đầu vào thiếu, thừa hoặc sai kiểu bị từ
  chối. Khi còn lượt, agent có thể gửi phản hồi an toàn để model sửa yêu cầu.
- **FR-004** — Cả hai phiên bản phải phân biệt được câu trả lời thành công,
  không thể trả lời, hết lượt và lỗi model. Một lượt chạy công cụ thất bại
  vẫn được tính là một lần thực thi. Một yêu cầu bị từ chối trước khi chạy
  không được tính. Lỗi công cụ phải quan sát được ngay cả khi agent phục hồi.
- **FR-005** — Với mỗi kịch bản, báo cáo phải ghi tên hai phiên bản, chế độ
  chạy, trạng thái kết thúc, số lượt gọi model, số lần thực thi công cụ và
  chuỗi sự kiện chính theo lượt. Báo cáo chỉ rõ trách nhiệm nào thuộc vòng
  lặp viết tay, framework và quy tắc của AgentHub. Dữ liệu quan sát không
  chứa khóa API, dữ liệu thô của nhà cung cấp hoặc suy luận nội bộ của model.
- **FR-006** — Cả năm lượt đối chiếu chính phải chạy offline bằng phản hồi
  định trước mà không cần khóa API hay dịch vụ bên ngoài. Chạy thật với Groq
  và `openai/gpt-oss-20b` là tùy chọn riêng, dùng cùng cấu hình cho hai phiên
  bản và không tự động chạy khi bắt đầu bài thực hành offline.
- **FR-007** — Hướng dẫn học phải có một cách chạy lại bài so sánh, một ví
  dụ đọc kết quả và một câu hỏi để người học xác định ai điều phối lượt chạy,
  ai kiểm tra quyền dùng tool, và cách giới hạn được thực thi. CLI hiện tại
  phải duy trì cả hành vi văn bản và hành vi `--json` đã nghiệm thu.

### Thực thể chính

- **Kịch bản đối chiếu** — Câu hỏi, dữ liệu danh mục, chuỗi phản hồi định
  trước và kết quả quan sát mong đợi.
- **Lần chạy** — Một phiên bản, một kịch bản, chế độ chạy, bộ đếm riêng, sự
  kiện theo lượt và một trạng thái kết thúc.
- **Báo cáo so sánh** — Hai lần chạy đặt cạnh nhau cùng với giải thích về
  trách nhiệm điều phối, kiểm tra và dừng.

## Tiêu chí thành công

### Kết quả đo được

- **SC-001** — Báo cáo offline có đủ năm ca chính và hai kết quả cho mỗi ca.
  Ca thành công ghi nhận hai lượt model, một lần tra cứu và câu trả lời có
  câu mô tả mong đợi trên cả hai phiên bản.
- **SC-002** — Ca sai đối số ghi nhận ba lượt model, một lần chạy công cụ sau
  khi sửa và 0 lần thực thi cho đối số sai. Ca lỗi công cụ ghi nhận hai lượt
  model, một lần thực thi lỗi và trạng thái không thể trả lời. Người học
  nhận ra được lỗi nào phát sinh trước và lỗi nào phát sinh trong lúc chạy tool.
- **SC-003** — Ca hết lượt ghi nhận đúng bốn lượt và ba lần thực thi công cụ
  trên mỗi phiên bản. Ca có câu trả lời ở lượt bốn kết thúc thành công với
  đúng bốn lượt.
- **SC-004** — Người học xem được trạng thái, bộ đếm và sự kiện theo lượt cho
  từng phiên bản trong cùng một báo cáo. Người học có thể chỉ đúng nơi thực
  hiện quyết định dừng và nơi từ chối công cụ cho cả hai phiên bản.
- **SC-005** — Người học chạy lại được toàn bộ ca offline khi không có khóa
  API. Sau thay đổi, các ca hồi quy cho CLI văn bản và đầu ra có cấu trúc
  hiện tại vẫn đạt.

## Giả định

- Đây là bài thực hành của Phase 1 theo
  [ADR áp dụng framework từng bước](../../docs/adr/0004-progressive-framework-adoption.md).
  [CLI dùng SDK trực tiếp](../001-single-agent-cli/spec.md) là bản đối chiếu.
  Chế độ đầu ra có cấu trúc hiện tại có kiểm thử hồi quy riêng.
- Bài thực hành chỉ đối chiếu vòng lặp văn bản với một tool tra cứu. Việc dùng
  LangChain cho mọi lệnh CLI, thay vòng lặp mặc định, mở rộng công cụ, so sánh
  chất lượng model diện rộng và đo hiệu năng nhà cung cấp nằm ngoài phạm vi.
- Phản hồi model định trước dùng để so sánh hành vi điều phối trong cùng
  điều kiện. Lượt chạy thật chỉ minh họa cách tích hợp và có thể trả câu chữ
  khác nhau, ngay cả khi cùng đạt mục tiêu tra cứu.
- Phiên bản phụ thuộc, cách tách phụ thuộc thí nghiệm và hợp đồng đếm lượt của
  framework sẽ được xác nhận trong bước lập kế hoạch.
