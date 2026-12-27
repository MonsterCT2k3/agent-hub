# Cách học AI engineering khi có AI viết code

**Mục tiêu** — Sau một tính năng, bạn giải thích được nó giải quyết việc gì,
dự đoán được một ca lỗi, khoanh vùng được nơi cần kiểm tra và áp dụng được
nguyên lý sang bài toán tương tự. Bạn có thể giao phần viết code thường lệ
cho Codex.

## Vì sao học theo cách này?

- **Tách tốc độ làm việc khỏi mức độ hiểu.** Trong thử nghiệm ngẫu nhiên với
  52 người đã biết Python và đang học thư viện Trio, nhóm có AI hỗ trợ đạt
  điểm đánh giá kỹ năng thấp hơn. Thử nghiệm ngắn và tập trung vào một thư
  viện. Việc hỏi về nguyên lý có liên hệ với điểm cao hơn trong một số nhóm
  nhỏ. Đây là quan sát, hữu ích để chọn cách dùng AI khi học.
  [Shen và Tamkin, How AI Impacts Skill Formation](https://arxiv.org/abs/2601.20245)
- **Giữ một việc tự làm sau khi AI sinh code.** Một nghiên cứu với 69 người
  mới học lập trình cho dùng Codex để viết lời giải rồi yêu cầu tự sửa code.
  Nhóm dùng Codex hoàn thành phần viết tốt hơn, còn kết quả sửa code tương
  đương. Chênh lệch kết quả kiểm tra sau một tuần không có ý nghĩa thống kê.
  [Kazemitabaar và cộng sự, CHI 2023](https://arxiv.org/abs/2302.07427)
- **Bắt đầu với code chạy được, rồi đổi tình huống.** PRIMM cho người học dự
  đoán, chạy, khảo sát, sửa một phần, rồi tự làm một biến thể. Nghiên cứu trong
  13 trường báo cáo kết quả kiểm tra tốt hơn ở nhóm học theo cách này.
  [Sentance, Waite và Kallia, 2019](https://eprints.gla.ac.uk/229013/)
- **Tự nhớ lại và giải thích bằng lời của mình.** Nghiên cứu về tự giải thích
  liên hệ việc giải thích các bước với khả năng hiểu nguyên lý. Nghiên cứu về
  luyện nhớ lại cho thấy việc tự trả lời có thể giúp nhớ lâu hơn và áp dụng
  kiến thức vào câu hỏi mới. [Chi và cộng sự, 1989](https://doi.org/10.1207/s15516709cog1302_1),
  [Butler, 2010](https://pubmed.ncbi.nlm.nih.gov/20804289/)

Thời lượng và ví dụ dưới đây là đề xuất cho AgentHub, dựa trên mục tiêu làm
sản phẩm và học qua tính năng thật.

## Cái gì cần hiểu sâu?

| Mức | Cần nắm | Ví dụ ở AgentHub |
| --- | --- | --- |
| **Phải hiểu** | Đầu vào, đầu ra, luồng dữ liệu, nơi ra quyết định, quy tắc luôn phải đúng và hành vi khi lỗi. | Model đề nghị gọi tool. AgentHub kiểm tra tên và đối số, đếm lượt và dừng trước khi chạy tool ở lượt cuối. |
| **Cần biết để kiểm chứng** | Mở đúng hàm, đọc log, hiểu test đang chứng minh điều gì và biết phần nào còn cần kiểm tra. | Lỗi `429` ở lượt 1 xảy ra trước tra cứu. Test offline xác nhận xử lý lỗi, còn quyền truy cập model thật cần một lần chạy live. |
| **Có thể giao cho AI** | Khởi tạo client, cấu hình, định dạng, fixture và cú pháp ít dùng. | Tra cú pháp `Callable` khi cần đọc một đoạn. Ưu tiên theo được dữ liệu truyền qua lời gọi và ai thực thi nó. |

Đọc kỹ hơn ở những chỗ quyết định quyền của agent, dữ liệu nào được tin, tác
dụng phụ và điều kiện dừng. Bốn câu hỏi cho mỗi tính năng là **nó nhận gì,
ai quyết định, dữ liệu đi đâu, và bằng chứng nào cho thấy nó xử lý lỗi đúng**.

## Một buổi học 15–25 phút trên tính năng thật

| Bước | Bạn làm gì | Codex hỗ trợ gì |
| --- | --- | --- |
| **1. Xem một lượt chạy mẫu** | Nói tính năng làm gì bằng một câu. Xem câu lệnh, log và kết quả. | Chọn một ví dụ thật và chỉ ra các dòng log có ý nghĩa. |
| **2. Dự đoán một ca khác** | Chọn một thay đổi nhỏ. Ghi trước kết quả, số lượt và điểm dừng bạn dự đoán. | Đưa một ca đủ cụ thể và chờ bạn dự đoán. |
| **3. Chạy rồi đối chiếu** | Dùng test hoặc lệnh để kiểm tra. Nếu khác dự đoán, tìm sự kiện đầu tiên lệch khỏi kỳ vọng. | Dẫn đến một hoặc hai hàm có trách nhiệm và giải thích nguyên nhân. |
| **4. Tự áp dụng** | Sửa một giá trị trong ví dụ hoặc test, tự viết một kỳ vọng ngắn, hoặc viết vài dòng mã giả cho quy tắc. | Kiểm tra dự đoán, chạy test và giải thích phần còn vướng. |
| **5. Nhớ lại sau** | Ở phiên kế tiếp, thử kể lại luồng hoặc dự đoán một biến thể khi đã đóng tệp. Vài ngày sau, dùng lại cơ chế đó ở tính năng mới. | Đặt một câu hỏi khác ví dụ cũ và phản hồi sau khi bạn trả lời. |

Một buổi chỉ cần **một nguyên lý và một ca lỗi**. Viết một test cho quy tắc
quan trọng cũng là cách luyện đọc và sửa code. Lịch ôn là gợi ý linh hoạt.
[Hướng dẫn luyện nhớ lại có giãn cách](https://www.edresearch.edu.au/guides-resources/practice-guides/spacing-and-retrieval-practice-guide-full-publication)

## Áp dụng ngay — Tool nhận số hay chữ?

Dùng ba đầu vào rồi tự điền ba cột **tool chạy mấy lần**, **trạng thái trả về**
và **model nhận gì tiếp theo**:

1. `{"topic":"AgentHub"}`
2. `{"topic":7}`
3. `{"topic":"7"}`

Sau khi dự đoán, chạy:

```bash
uv run --locked --offline pytest -q -k 'invalid_arguments or lookup_result_is_returned or fourth_turn'
```

Bộ test cung cấp ví dụ về tra cứu thành công, đối số sai và giới hạn lượt.
Để kiểm chứng riêng trường hợp `"7"`, chạy đoạn sau trong repository:

```bash
uv run --locked --offline python -c 'from agenthub.single_agent import lookup_topic; print(lookup_topic("7"))'
```

Lệnh nhỏ này kiểm tra **bước tra danh mục**. Khi đọc code, mở
[tệp điều khiển agent](../../src/agenthub/single_agent.py) và tìm
`validate_lookup_request` rồi `lookup_topic`. Giải thích vì sao một giá trị
có thể qua kiểm tra kiểu nhưng vẫn không tìm thấy mục trong danh mục.

**Thử áp dụng sang mốc kế tiếp.** Trong báo cáo nghiên cứu, giả sử model gửi
một mã nguồn đúng dạng chữ nhưng URL đó chưa từng đọc thành công. Tự dự đoán
ứng dụng phải làm gì. Đây là biến thể của cùng một nguyên lý: **kiểm tra hình
dạng dữ liệu và kiểm tra dữ liệu có hợp lệ trong lần chạy này là hai việc riêng**.
[Mốc báo cáo nghiên cứu](../../specs/004-research-from-sources/spec.md)

## Cách yêu cầu Codex hỗ trợ học

> Dùng một lần chạy thật của feature này. Chỉ cho tôi đầu vào, đầu ra và một
> quy tắc quan trọng. Cho tôi một ca thay đổi nhỏ để dự đoán. Chờ câu trả lời
> của tôi, sau đó dùng log hoặc test để đối chiếu và dẫn đúng hai đoạn code.

**Dấu hiệu học đủ cho một mốc** — Bạn kể lại được luồng bằng lời của mình,
dự đoán đúng một ca biến thể, rồi chỉ được điểm cần kiểm tra khi kết quả
khác dự đoán. Sau đó có thể tiếp tục xây sản phẩm trong phạm vi đã duyệt.
