# Học từ một báo cáo nghiên cứu có trích dẫn

## Chạy một ví dụ

Với `GROQ_API_KEY` đã cấu hình, dùng hai trang chính thức của Python:

```bash
uv run --locked agenthub research "How do Python's urllib.parse and urllib.request differ?" \
  --source https://docs.python.org/3.12/library/urllib.parse.html \
  --source https://docs.python.org/3.12/library/urllib.request.html
```

Bạn sẽ thấy tiến độ đọc nguồn, rồi báo cáo có ba mục `Answer`, `Findings` và
`Sources` nếu bằng chứng đủ dùng. Trong lần kiểm thử bằng **trang thật và
phản hồi model giả lập**, AgentHub đã đối chiếu được đoạn
`urllib.parse — Parse URLs into components` với nguồn `S1` và in URL đã đọc
vào báo cáo. Chạy với key Groq để quan sát phần tổng hợp thật.

## Đọc theo đường đi của một trích dẫn

1. [Lệnh CLI](../../src/agenthub/cli.py) nhận câu hỏi và URL. Tìm nhánh
   `research` nếu muốn biết lỗi đối số dừng ở đâu.
2. [run_research](../../src/agenthub/research.py) đọc đồng thời tối đa 3 nguồn
   bằng `ThreadPoolExecutor`, gán sẵn mã `S1`, `S2` theo thứ tự URL sau loại
   trùng (bất kể trang nào xong trước), báo tiến độ bắt đầu/kết thúc trên main
   thread qua `as_completed`, rồi mới gọi tổng hợp một lần sau khi mọi nguồn
   hoàn tất. Model nhận câu hỏi, mã nguồn và văn bản theo thứ tự nhập. AgentHub
   giữ URL để làm danh sách nguồn.
3. [verify_report](../../src/agenthub/research.py) đối chiếu mã nguồn và từng
   đoạn trích trước khi CLI in báo cáo. Đoạn trích tồn tại trong trang là bằng
   chứng về xuất xứ. Bước bạn tự làm là đọc ngữ cảnh để xem đoạn đó có hỗ trợ
   nhận định của model hay không.
4. Khi thêm `--pause` / `--resume RUN_ID`, [research_checkpoints.py](../../src/agenthub/research_checkpoints.py)
   chạy qua đồ thị LangGraph 3 node (`fetch_sources` → `review_sources` dùng
   `interrupt()` → `synthesize`) lưu vào `SqliteSaver`. Node `review_sources`
   không chứa tác dụng phụ vì khi tiếp tục, LangGraph sẽ chạy lại node đó từ
   đầu. Nếu `synthesize` lỗi, trạng thái `synthesis_failed` vẫn được giữ để
   chạy `--resume` lại mà không tải lại URL.

## Dự đoán rồi thử

- Mở URL của một trích dẫn và tìm đoạn tương ứng. Dự đoán trước câu nào là
  nhận định do model viết và câu nào được sao nguyên văn từ nguồn.
- Thay nguồn thứ hai bằng một trang thiếu và hỏi riêng về `urllib.parse`.
  Dự đoán mã nguồn nào còn xuất hiện, rồi so báo cáo với dòng báo bỏ qua.
- Chạy `uv run --locked --offline pytest -q tests/integration/test_research.py -k unverified`.
  Các ca dùng phản hồi cố định có mã nguồn lạ hoặc đoạn trích sai. Xem test
  kiểm tra điều gì trên stdout khi việc đối chiếu thất bại.

## Tự kiểm tra

- URL trong báo cáo đến từ model hay từ lần tải trang?
- Vì sao nguồn bị lỗi không thể xuất hiện trong phần trích dẫn?
- Khi một trang lỗi, điều kiện nào để CLI vẫn in báo cáo?
- Trích nguyên văn một câu có đủ để kết luận nhận định là đúng không?
- Kiểm tra địa chỉ trước mỗi lần kết nối có vai trò gì khi trang chuyển hướng?
