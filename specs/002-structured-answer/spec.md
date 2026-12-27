# Đặc tả tính năng — Câu trả lời có cấu trúc

**Nhánh tính năng** — Chưa có nhánh riêng

**Ngày tạo** — 2026-12-27

**Trạng thái** — Đã duyệt ngày 2026-12-27

**Yêu cầu ban đầu** — Bổ sung chế độ trả lời có cấu trúc cho CLI single-agent.
Người dùng cần thấy câu trả lời, dữ liệu thực sự tra được và trạng thái khi
thiếu dữ liệu hoặc khi đầu ra của model không đạt yêu cầu.

## Kịch bản người dùng và kiểm thử

### Kịch bản 1 — Nhận câu trả lời đối chiếu được với danh mục (Ưu tiên P1)

Là người dùng CLI, tôi muốn thấy câu trả lời cùng với mục đã tra được để biết
nội dung đó đến từ đâu.

**Lý do ưu tiên** — Trong lần chạy thử trước, model tra được câu mô tả AgentHub
rồi tự bổ sung các khả năng về triển khai và quản lý workflow. Người dùng cần
phân biệt nội dung danh mục với nhận định của model.

**Kiểm thử độc lập** — Cho agent tra thành công chủ đề `AgentHub`, rồi cho model
chọn mục đó để tạo câu trả lời có cấu trúc.

**Tình huống nghiệm thu**

1. **Cho trước** công cụ đã tra thành công mục `agenthub` trong lần chạy hiện
   tại. **Khi** model kết thúc bằng cách chọn mục hợp lệ đó, **thì** lệnh ở chế
   độ có cấu trúc in đúng một kết quả với trạng thái `answered`, câu trả lời
   và dữ liệu nguồn khớp nguyên văn mục đã tra. Mã thoát là 0.
2. **Cho trước** model đã yêu cầu tra cứu và kết quả hợp lệ có một câu mô tả.
   **Khi** phản hồi cuối của model thêm đoạn tự viết về triển khai workflow,
   **thì** ứng dụng từ chối phản hồi đó và báo lỗi đầu ra. Câu tự bổ sung không
   xuất hiện dưới dạng kết quả thành công.
3. **Cho trước** model chọn một mục có trong danh mục nhưng công cụ chưa tra
   thành công mục đó trong lần chạy hiện tại. **Khi** ứng dụng kiểm tra phản
   hồi, **thì** CLI báo tham chiếu không hợp lệ và trả mã thoát khác 0.

**Ví dụ đầu ra khi thành công**

```json
{
  "status": "answered",
  "answer": "AgentHub is an extensible multi-agent orchestration and automation platform.",
  "evidence": [
    {
      "topic": "agenthub",
      "text": "AgentHub is an extensible multi-agent orchestration and automation platform."
    }
  ]
}
```

Trong ví dụ này, model chọn mục dùng để trả lời. AgentHub lấy nội dung của
mục đó từ kết quả tra cứu đã ghi nhận. Hai trường `answer` và `evidence` tách
phần hiển thị cho người dùng khỏi dữ liệu để đối chiếu.

### Kịch bản 2 — Biết khi nào không có đủ dữ liệu (Ưu tiên P1)

Là người dùng, tôi muốn CLI báo rõ khi danh mục thiếu dữ liệu để trả lời
thay vì đưa ra một câu trả lời có vẻ chắc chắn.

**Kiểm thử độc lập** — Cho agent tra một chủ đề không tồn tại, rồi cho model
kết thúc với trạng thái thiếu dữ liệu.

**Tình huống nghiệm thu**

1. **Cho trước** không có mục phù hợp và model báo thiếu dữ liệu. **Khi** lần
   chạy kết thúc, **thì** CLI in đúng một kết quả `insufficient_evidence`, với
   `answer` là `null`, `evidence` rỗng và mã thoát khác 0.
2. **Cho trước** công cụ đã tra thành công một mục. **Khi** model kết luận mục
   đó không đủ để trả lời câu hỏi, **thì** CLI vẫn trả `insufficient_evidence`
   và không gắn mục đó làm nguồn cho một câu trả lời.

**Ví dụ đầu ra khi thiếu dữ liệu**

```json
{
  "status": "insufficient_evidence",
  "answer": null,
  "evidence": []
}
```

### Kịch bản 3 — Phân biệt lỗi đầu ra với thiếu dữ liệu (Ưu tiên P2)

Là người dùng hoặc người viết script gọi CLI, tôi muốn biết khi nào ứng dụng
không thể đọc phản hồi cuối để xử lý lỗi đúng cách.

**Kiểm thử độc lập** — Thay phản hồi cuối của model bằng dữ liệu sai định dạng,
thiếu trường bắt buộc, sai kiểu hoặc có trạng thái ngoài hợp đồng.

**Tình huống nghiệm thu**

1. **Cho trước** một phản hồi cuối sai định dạng, thiếu trường, sai kiểu hoặc
   chứa trạng thái lạ. **Khi** CLI kiểm tra đầu ra, **thì** CLI báo lỗi kiểm
   tra phản hồi trên `stderr`, trả mã thoát khác 0 và để `stdout` trống.
2. **Cho trước** người dùng chạy lệnh thông thường mà không chọn chế độ có cấu
   trúc. **Khi** agent trả lời trực tiếp hoặc trả lời sau tra cứu, **thì** CLI
   tiếp tục in văn bản theo hành vi của tính năng trước.

### Trường hợp biên

- Một mục chỉ tồn tại trong danh mục, là kết quả từ lần chạy trước, hoặc từng
  được yêu cầu nhưng tra thất bại đều không đủ điều kiện làm nguồn.
- Nếu có nhiều lượt tra cứu thành công, model chọn đúng một mục cho kết quả
  trong phạm vi tính năng này. Kết quả không kèm các mục còn lại.
- Khi hết lượt, hết thời gian chờ hoặc nhà cung cấp lỗi, CLI báo lỗi riêng trên
  `stderr`, trả mã thoát khác 0 và không xuất một kết quả có cấu trúc dở dang.
- Dòng tiến độ và thông báo tra cứu vẫn xuất hiện trên `stderr`, để script có
  thể đọc trọn kết quả từ `stdout`.

## Yêu cầu

### Yêu cầu chức năng

- **FR-001** — Người dùng phải có thể chọn chế độ đầu ra có cấu trúc bằng
  `agenthub run --json "<câu hỏi>"`. Lệnh mặc định tiếp tục dùng văn bản. Trợ
  giúp và phiên bản giữ các cách gọi hiện tại.
- **FR-002** — Ở chế độ có cấu trúc, phản hồi cuối của model phải thể hiện một
  trong hai quyết định: chọn đúng một mục đã tra thành công để trả lời, hoặc
  báo thiếu dữ liệu. Ứng dụng phải kiểm tra định dạng, kiểu dữ liệu và các
  trường được phép trước khi tạo kết quả. Phản hồi chọn mục không được kèm
  câu trả lời tự viết.
- **FR-003** — Ứng dụng chỉ chấp nhận một mục làm nguồn nếu lượt tra cứu trong
  chính lần chạy hiện tại đã trả về mục đó thành công. Khi có nhiều lượt tra
  cứu thành công, chỉ dùng mục được chọn hợp lệ. Nội dung `answer` và nội dung
  nguồn trong `evidence` phải lấy nguyên văn từ kết quả tra cứu tin cậy.
- **FR-004** — Kết quả trên `stdout` phải là đúng một đối tượng JSON, có ba
  trường `status`, `answer` và `evidence`. Với `answered`, `answer` là một
  chuỗi có nội dung, `evidence` chứa đúng một mục có `topic` và `text`, và
  mã thoát là 0. Với `insufficient_evidence`, `answer` là `null`, `evidence`
  rỗng, mã thoát khác 0 và có thông báo thiếu dữ liệu trên `stderr`.
- **FR-005** — Đầu ra model sai định dạng, thiếu hoặc thừa trường, sai kiểu dữ
  liệu, trạng thái lạ, hay tham chiếu nguồn sai phải được báo là lỗi kiểm tra
  phản hồi. Lỗi này trả mã thoát khác 0 và không sinh kết quả trên `stdout`.
  Thông báo lỗi không chứa dữ liệu thô từ nhà cung cấp hay thông tin xác thực.
- **FR-006** — Tính năng tiếp tục dùng công cụ chỉ đọc đã được phê duyệt, giới
  hạn bốn lượt gọi model và các điều kiện dừng hiện tại. Lỗi đầu ra không tự
  động tạo thêm lượt gọi ngoài quy trình đã duyệt.
- **FR-007** — Kiểm thử nghiệm thu mặc định phải chạy offline, dùng phản hồi
  định trước để kiểm tra cấu trúc, nguồn dữ liệu, mã thoát và hai luồng đầu ra
  tiêu chuẩn. Kiểm thử phải chứng minh lần chạy mới không dùng nguồn của lần
  chạy trước.

### Thực thể chính

- **Kết quả có cấu trúc** — Trạng thái cuối, câu trả lời và danh sách dữ liệu
  nguồn để người dùng đối chiếu.
- **Mục tra cứu thành công** — Tên chủ đề chuẩn hóa cùng nội dung thực tế công
  cụ trả về trong lần chạy hiện tại.
- **Quyết định cuối của model** — Chọn một mục làm nguồn hoặc báo thiếu dữ liệu.
  Ứng dụng chỉ công bố kết quả sau khi xác thực quyết định này.

## Tiêu chí thành công

### Kết quả đo được

- **SC-001** — Với ca thành công, người dùng đọc được đúng một kết quả, mã
  thoát 0, đúng một mục nguồn và toàn bộ nội dung khớp với mục tra cứu.
- **SC-002** — Các ca có nhận định tự thêm, nguồn chưa tra thành công hoặc nguồn
  từ lần chạy trước đều có 0 kết quả thành công trên `stdout`.
- **SC-003** — Hai ca thiếu dữ liệu đều có trạng thái `insufficient_evidence`,
  0 mục nguồn, `answer` là `null` và mã thoát khác 0.
- **SC-004** — Mỗi biến thể sai định dạng, sai trường, sai kiểu hoặc trạng thái
  lạ trả về đúng nhóm lỗi kiểm tra phản hồi, mã thoát khác 0 và 0 kết quả trên
  `stdout`. Toàn bộ các kịch bản có thể lặp lại offline.
- **SC-005** — Các ca hồi quy trả lời trực tiếp và trả lời sau tra cứu ở chế độ
  mặc định vẫn in văn bản như trước. Một ca hết lượt xác nhận không vượt bốn
  lượt gọi model và không tra cứu ở lượt cuối.

## Giả định

- Đây là lát cắt thứ hai của Phase 1, dựa trên
  [CLI single-agent đã nghiệm thu](../001-single-agent-cli/tasks.md#verification-record).
- Chế độ có cấu trúc là tùy chọn, dành cho câu trả lời dựa trên danh mục.
  Chế độ văn bản hiện có tiếp tục phục vụ các câu hỏi trả lời trực tiếp.
- Bản đầu chọn một nguồn và trình bày nguyên văn dữ liệu đó. Việc đánh giá
  nguồn có thực sự phù hợp với câu hỏi, diễn giải nhiều nguồn và kiểm chứng
  nhận định ngoài danh mục sẽ cần tiêu chí riêng.
- Cách yêu cầu model trả đầu ra đúng hợp đồng và khả năng hỗ trợ của nhà cung
  cấp hiện tại sẽ được kiểm tra ở bước lập kế hoạch. Việc đổi nhà cung cấp nằm
  ngoài phạm vi đặc tả này.
