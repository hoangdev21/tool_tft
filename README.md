# TFT Auto Bot

Giao diện React chạy trong cửa sổ Qt WebEngine của `gui_tool.py`. Bản dựng trong `web/dist` chạy ngoại tuyến, không cần máy chủ, Node.js hay trình duyệt bên ngoài. Giữ cả thư mục này khi sao chép tool. Khi mở, bot chờ bạn quét thiết bị, bấm **Bắt đầu** và xác nhận.

## Cập nhật từ giao diện Qt cũ

```powershell
.\.venv\Scripts\python.exe -m pip install PySide6-WebEngine==6.12.1.140
.\.venv\Scripts\pythonw.exe .\gui_tool.py
```

## Điều khiển từng máy

Sau khi quét, bấm **Bắt đầu** dưới nhật ký để chạy riêng một máy. **Kết thúc** dừng bot và giữ phiên đăng nhập. **Đăng xuất** yêu cầu xác nhận theo đúng cổng ADB và giữ tiến độ của lượt chưa xong. Dùng **Bắt đầu tất cả** trên thanh chung để chạy cả nhóm. Xem [hướng dẫn từng nút](ok.md).

Khi TFT hiện nút **CHƠI** ở sảnh, nhập số trận trên thẻ của máy rồi xác nhận. Ví dụ, Máy 01 chạy 2 trận và Máy 02 chạy 5 trận. Máy 01 đủ 2 trận sẽ đăng xuất, báo **done** và dừng. Máy 02 tiếp tục chạy. Muốn giao lượt tiếp theo cho Máy 01, bấm **Bắt đầu** trên máy đó lần nữa.

Mỗi máy nhớ số trận đã xác nhận trong lúc tool đang mở. Bấm **Hủy** để giữ nguyên. **Bắt đầu tất cả** dùng **Cấu hình → Số trận mặc định**. Nhập số trận riêng không thay đổi giá trị này.

## Lưu user theo từng máy

1. Bấm **Bắt đầu** dưới nhật ký của máy. Dán tên user vào **Tên tài khoản** rồi bấm **Tiếp tục**. Mỗi máy có mục tiêu riêng. Chỉ dán một tên viết liền, tối đa 64 ký tự. Đăng nhập trực tiếp trong Riot. Tool dùng tên bạn nhập để theo dõi và không đối chiếu danh tính trong game.
2. Khi thấy nút **CHƠI** ở sảnh TFT, bot dừng trước khi bấm và hiện **Chờ số trận**. Nếu đã ở màn hình chọn chế độ hoặc phòng chờ, bot cũng chờ xác nhận tại đó. Kiểm tra trong game rồi nhập tổng số trận của lượt trên thẻ máy và bấm **Xác nhận**. Ví dụ, nếu đã chơi 2 trận và muốn chạy thêm 3 trận, nhập 5. Bot quét lại màn hình và chỉ hỏi một lần trong lượt chạy. Bấm **Kết thúc** để dừng khi đang chờ.
3. Mở thẻ **Tài khoản** để xem tên, cổng máy, tiến độ và thời gian cập nhật. Khi đủ trận, bot về phòng chờ, đăng xuất rồi cập nhật **done** và dừng trên máy đó. Nếu bot đang **Chờ đăng xuất**, hãy đăng xuất trong game trước khi bấm **Đã đăng xuất**.
4. Để chạy user tiếp theo, bấm **Bắt đầu** trên máy đó và dán tên mới. Muốn tiếp tục lượt dở, nhập đúng tên cũ trên cùng cổng ADB. Khi chờ xác nhận, bot gợi ý mục tiêu đã lưu. Một lượt đã **done** luôn được giữ lại khi bắt đầu lượt mới.

Trong thẻ **Tài khoản**, số thứ tự đánh theo các lượt đang hiển thị. Tên, số thứ tự và thanh tiến độ dùng chung màu cho cùng một user. Dùng ô tìm kiếm để lọc theo tên hoặc cổng máy. Các nút trạng thái đếm số lượt khớp với từ khóa. Cuối bảng là tổng số tài khoản riêng biệt, số lượt và số trận theo bộ lọc đang chọn.

Lịch sử lưu cục bộ ở `%LOCALAPPDATA%\TFTAutoBot\runs.sqlite3`. Tool không cần đọc hoặc ghi `acc.txt`. Không nhập mật khẩu hoặc OTP vào tool. Nếu để trống tên hoặc dùng **Bắt đầu tất cả**, tool không ghi lịch sử theo user. Chạy cả nhóm giữ đăng nhập khi đủ trận.

## Phát triển giao diện

Mã nguồn nằm ở `web/src/main.jsx` và `web/src/style.css`. Bộ điều khiển [Liquid Glass UI](https://github.com/bilalgursen/liquid-glass/tree/eb79ea775ff7f099145a2731c4468dc756337fbf/src/components/liquid-glass) được giữ nguyên trong `web/src/components/liquid-glass`. Giấy phép MIT nằm tại `web/LICENSE-liquid-glass`. Font Inter và các thư viện dùng trong giao diện có giấy phép đi kèm tại `web/dist/licenses`.

Chỉ cần Node.js khi sửa giao diện. Bản này được dựng bằng Node.js 24 và npm 11. Chạy các lệnh sau từ thư mục chứa `gui_tool.py`.

```powershell
Set-Location web
npm ci
npm run build
Set-Location ..
.\.venv\Scripts\python.exe -B -m unittest -v test_glass test_resume test_roster
```

Mở giao diện bằng Python để có kênh liên lạc nội bộ với ADB. Kiểm thử dùng các máy mô phỏng, tệp tài khoản tạm và kiểm tra WebGL2 trên Windows.

## Cài đặt trên Windows

Mở PowerShell tại thư mục dự án, sau đó chạy:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install PySide6-WebEngine==6.12.1.140 opencv-python numpy pytesseract
winget install --id UB-Mannheim.TesseractOCR --exact --silent --accept-package-agreements --accept-source-agreements
```

Tesseract OCR là chương trình riêng; cài gói `pytesseract` không thay thế bước cài Tesseract. `tool.py` hiện cấu hình executable tại:

```text
C:\Program Files\Tesseract-OCR\tesseract.exe
```

## Chạy giao diện

Từ thư mục dự án, chạy:

```powershell
.\.venv\Scripts\python.exe gui_tool.py
```

Hoặc kích hoạt môi trường trước rồi chạy bằng `python`:

```powershell
.\.venv\Scripts\Activate.ps1
python gui_tool.py
```

Hãy dùng Python trong `.venv`; lệnh `python gui_tool.py` khi chưa kích hoạt môi trường có thể gọi một Python khác và báo thiếu `PySide6`.

## Kiểm tra cài đặt

```powershell
.\.venv\Scripts\python.exe -c "import PySide6.QtWebEngineWidgets, cv2, numpy, pytesseract; print('Python libraries OK')"
& 'C:\Program Files\Tesseract-OCR\tesseract.exe' --version
```
