# AgentHub — Tiến độ sản phẩm và lộ trình học

**Cập nhật ngày 27/12/2026.** Tài liệu này dành cho chủ dự án. Đọc theo thứ tự
**đã làm được gì → sắp làm gì → học bằng cách nào**. Các mốc dài hạn và phạm vi
kỹ thuật nằm trong [roadmap tổng thể](roadmap.md).

## 1. Hôm nay AgentHub làm được gì?

Bạn có thể gõ một câu hỏi trong terminal. AgentHub gọi model trên Groq,
chạy công cụ tra cứu danh mục cục bộ nếu được yêu cầu, rồi trả kết quả.
Chế độ `--json` còn cho bạn thấy mục tra cứu thực sự được dùng. Lệnh
`research` đọc URL bạn chọn và tạo báo cáo Markdown có trích dẫn.

| Mốc | Kết quả đã có | Cách kiểm chứng |
| --- | --- | --- |
| 0 — Nền dự án | CLI cài được, quy trình đặc tả, kiểm thử offline và CI. | Chạy `uv sync --locked` rồi `uv run --locked agenthub --help`. |
| 1A — Agent tra cứu | Một công cụ chỉ đọc, kiểm tra đối số và tối đa 4 lượt gọi model. | Lần chạy Groq của bạn đã tra cứu ở lượt 1 và trả lời ở lượt 2. [Biên bản](../specs/001-single-agent-cli/tasks.md#verification-record) |
| 1B — Kết quả có cấu trúc | `--json` trả trạng thái, câu trả lời và dữ liệu tra cứu. | Lần chạy Groq của bạn trả `answered`, với `answer` khớp nguyên văn nguồn. [Biên bản](../specs/002-structured-answer/tasks.md#verification-record) |
| 1C — So sánh LangChain | Bài thực hành riêng chạy cùng vòng lặp theo hai cách. | Hai phiên bản khớp kết quả ở 5 ca offline. Chạy thật qua Groq là tùy chọn. [Kết quả](../specs/003-sdk-langchain-comparison/tasks.md#verification-record) |
| Nghiên cứu từ URL | Báo cáo từ 1–3 trang bạn cung cấp, có đoạn trích được đối chiếu với nội dung trang. | Đã kiểm thử offline và chủ dự án đã xác nhận chạy thành công với Groq. [Lệnh chạy với Groq](../specs/004-research-from-sources/quickstart.md#live-smoke-test) |
| Đọc nguồn song song (Phase 2 — lát cắt đầu) | `agenthub research` đọc đồng thời tối đa 3 URL bằng `ThreadPoolExecutor`, báo trạng thái bắt đầu/hoàn tất kèm mã `S1`–`S3` trên `stderr`, chỉ gọi model sau khi mọi nguồn kết thúc. | Đã kiểm thử offline bằng `threading.Event` (93 test pass, Ruff & Pyright sạch) và chủ dự án đã xác nhận chạy được. [Biên bản](../specs/005-parallel-research/tasks.md#verification-record) |
| Checkpoint & tạm dừng/tiếp tục (Phase 2 — lát cắt 2) | `agenthub research --pause` lưu trạng thái bằng LangGraph + `SqliteSaver` (không cần key, 0 lần gọi model) để duyệt nguồn; `--resume RUN_ID` chạy tiếp hoặc thử lại sau lỗi mà không tải lại URL. | Đã kiểm thử offline (108 test pass, Ruff & Pyright sạch). Chạy thật với Groq là tùy chọn. [Biên bản](../specs/006-research-checkpoints/tasks.md#verification-record) |

**Trạng thái Git tại lần cập nhật này** — Commit `5a61a9f` đã chứa Phase 0–1,
lệnh nghiên cứu 004 và đọc nguồn song song 005. Lát cắt checkpoint 006 hiện nằm
trong workspace cục bộ chờ bạn xem và chạy thử.

## 2. Mốc sản phẩm kế tiếp

**Chuyển sang Deep Research (Phase 3) — tìm nguồn theo câu hỏi và đánh giá chất lượng bằng chứng.**
Luồng nghiên cứu đã có đọc song song, tạm dừng/tiếp tục bằng LangGraph +
`SqliteSaver`, kiểm chứng trích dẫn nguyên văn và thoát Markdown an toàn. Bước
tiếp theo có thể là tự tìm nguồn hoặc xây bộ đánh giá chất lượng thật (evals)
cho báo cáo nghiên cứu.

| Mốc dự kiến | Sản phẩm sẽ làm được gì | Bạn sẽ học bằng cách nào |
| --- | --- | --- |
| Điều phối workflow nghiên cứu | Chạy các bước thu thập, tổng hợp và kiểm tra với trạng thái theo dõi được. | Theo dõi một nguồn qua các bước. Gây lỗi ở giữa và xem bước nào dừng, bước nào vẫn chạy. |
| Deep Research | Tìm nguồn theo câu hỏi, so sánh bằng chứng và xuất báo cáo. | Đưa một câu hỏi có hai nguồn bất đồng. Kiểm tra báo cáo thể hiện cả hai và chỉ rõ phần còn chưa chắc chắn. |

Tên thư viện, giao diện mở rộng và thứ tự triển khai từng tính năng được chốt
qua đặc tả. Các hướng dài hạn như bộ nhớ, MCP, giao diện web và tự động hóa có
trong [roadmap tổng thể](roadmap.md).

## 3. Học từng bước như thế nào?

Dùng [phương pháp học với AI coding](learning/ai-assisted-engineering.md)
để chọn một lần chạy, một ca biến thể và phần code cần đọc cho mỗi mốc.

Với mỗi mốc, bắt đầu từ **một lần chạy**, sau đó **dự đoán một thay đổi nhỏ**
và **mở đúng đoạn code quyết định kết quả**. Bạn có thể chuyển mốc khi tự giải
thích được kết quả mình quan sát.

| Mốc | Việc thử | Hiểu đến mức nào là đủ |
| --- | --- | --- |
| 0 — Nền dự án | Chạy CLI với `--help`, rồi chạy bộ kiểm tra trong [README](../README.md#quality-checks). | Biết cách cài và chạy dự án, cũng như tìm kết quả kiểm tra. |
| 1A — Agent dùng tool | Chạy ví dụ Groq trong [hướng dẫn](../specs/001-single-agent-cli/quickstart.md). Thử nghĩ chuyện gì xảy ra khi `topic` là số. | Kể được luồng hỏi model → kiểm tra → chạy tool → gửi kết quả → model trả lời. Chỉ được chỗ giới hạn bốn lượt trong [vòng lặp](../src/agenthub/single_agent.py). |
| 1B — Kết quả có cấu trúc | Chạy ví dụ `--json` trong [hướng dẫn](../specs/002-structured-answer/quickstart.md). So `answer` với `evidence[0].text`. | Giải thích được model chọn nguồn và AgentHub kiểm tra, lấy câu trả lời từ nguồn đó. |
| 1C — So sánh framework | Khi cần ôn, xem ca `topic=7` trong [walkthrough](learning/sdk-langchain-comparison.md). | Nói được bên nào điều phối lượt tiếp theo và AgentHub đặt quy tắc ở đâu. |
| Báo cáo nghiên cứu | Chạy một câu hỏi với hai URL. Mở một trích dẫn và đối chiếu. [Bài thực hành](learning/research-from-sources.md) | Phân biệt được nội dung trang, lời tổng hợp của model và phần ứng dụng kiểm chứng. |
| Đọc nguồn song song | Chạy `uv run --locked --offline pytest -q tests/integration/test_research.py -k 'concurrently or reversed'`. | Giải thích được vì sao `S2` xong trước nhưng mã `S1`/`S2` gửi cho model vẫn đi theo thứ tự URL đã nhập, và vì sao `report_progress` chạy ở main thread. |
| Checkpoint & Resume (LangGraph) | Chạy `uv run --locked --offline pytest -q tests/integration/test_research_checkpoints.py`. | Giải thích được vì sao `review_sources_node` không được chứa tác dụng phụ khi dùng `interrupt()` và vì sao `--resume` không tải lại URL. |

Với mốc mới, tôi sẽ bàn giao theo một ví dụ cụ thể: **nhập gì, nhận gì,
kiểm chứng thế nào, và chỉ cần đọc đoạn nào**. Các bước lập kế hoạch, viết code
và chạy test thuộc phần Codex xử lý trong phạm vi đã duyệt.

## 4. Nếu nhìn xa hơn

| Hướng trên roadmap | Bạn sẽ học gì qua một bài thử |
| --- | --- |
| Kiến thức và bộ nhớ (Phase 4) | Thêm một tài liệu, đặt câu hỏi cần đúng một đoạn trong đó rồi xem đoạn nào được truy xuất. |
| Tái sử dụng và tích hợp công cụ (Phase 5–6) | Dùng cùng một công cụ từ hai workflow. Thử cấp và thu hồi quyền để thấy giới hạn của tích hợp. |
| Ứng dụng và agent từ xa (Phase 7–8) | Chạy một ứng dụng cụ thể, ngắt một thành phần từ xa rồi quan sát việc xử lý lỗi và thử lại. |
| Giao diện và tự động hóa (Phase 9–10) | Theo dõi cùng một công việc từ lúc gửi đến lúc hoàn thành, rồi chạy lại theo lịch hoặc sự kiện. |
| Vận hành (Phase 11) | So sánh kết quả trên một bộ câu hỏi cố định, đọc log lỗi và đo độ trễ, chi phí trước khi đi đến kết luận. |
