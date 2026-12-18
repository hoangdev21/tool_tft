# TFT Auto Bot

Giao diện React chạy trong cửa sổ Qt WebEngine của `gui_tool.py`. Bản dựng trong `web/dist` chạy ngoại tuyến, không cần máy chủ, Node.js hay trình duyệt bên ngoài. Giữ cả thư mục này khi sao chép tool. Khi mở, bot chờ bạn quét thiết bị, bấm **Bắt đầu** và xác nhận.

## Cập nhật từ giao diện Qt cũ

```powershell
.\.venv\Scripts\python.exe -m pip install PySide6-WebEngine==6.12.1.140
.\.venv\Scripts\pythonw.exe .\gui_tool.py
```

## Điều khiển từng máy

Sau khi quét, bấm **Bắt đầu** dưới nhật ký để chạy riêng một máy. **Kết thúc** dừng bot và giữ phiên đăng nhập. **Đăng xuất** yêu cầu xác nhận theo đúng cổng ADB và giữ tiến độ của lượt chưa xong. Dùng **Bắt đầu tất cả** trên thanh chung để chạy cả nhóm. Xem [hướng dẫn từng nút](ok.md).

Để TFT ở sảnh khi bắt đầu. Bot tự tính số trận còn thiếu theo **Nhiệm Vụ Tri Ân** của từng máy. Khi đủ trận, máy chạy riêng sẽ đăng xuất và dừng. Bấm **Bắt đầu** lần nữa để giao lượt mới.

**Bắt đầu tất cả** cũng đọc nhiệm vụ riêng trên mỗi máy. Bot tìm biểu tượng mặt cười tím phía trên nút **CHƠI**, rồi đọc thanh bên dưới của hai nhiệm vụ. Dấu tích ở hàng **Chơi 1 trận** chỉ áp dụng cho hàng đó. Bot đo thanh **Chơi 20 trận** và đối chiếu với bộ đếm bên trái khi Tesseract đọc được số.

## Đặt số trận để chạy thử

Bấm biểu tượng **#** cạnh nút sao chép nhật ký trên máy cần thử. Nhập tổng số trận rồi bấm **Áp dụng**. Nếu máy chưa chạy, lựa chọn này chỉ áp dụng cho lượt kế tiếp, kể cả khi bấm **Bắt đầu tất cả**. Để trống rồi bấm **Áp dụng** để hủy số đã đặt trước khi chạy.

Nếu máy đang chạy, hãy nhập tổng lớn hơn số trận đã hoàn thành. Ví dụ, máy đã chơi 1 trận, đặt 3 để chơi thêm 2 trận. Máy tạm dừng nhận thay đổi khi tiếp tục. Những máy khác vẫn tự đọc Tri Ân.

## Tên lượt chạy và lịch sử từng máy

1. Bấm **Bắt đầu** rồi **Tiếp tục**, hoặc **Bắt đầu tất cả** rồi xác nhận. Mỗi máy được cấp một tên riêng như `May02-a1b2c3d4e5`, có kiểm tra trùng trong lịch sử. Tên này chỉ để theo dõi lượt chạy. Đăng nhập trực tiếp trong Riot.
2. Ở sảnh, bot mở **Nhiệm Vụ Tri Ân**, đọc dòng 20 trận hai lần, bấm **Trở về** và chờ thấy **CHƠI**. Ví dụ, 9/20 còn 11 trận. Lượt mới hiển thị 0/11. Nếu tiếp tục lượt đã ghi 3 trận, máy hiển thị 3/14. Khi thanh đã đầy và có dấu tích, bot bỏ qua bước chơi. Nếu đang ở phòng chờ hoặc màn hình chọn chế độ, bot tìm đường về sảnh trước. Nếu chưa đọc được, bot tự quét lại và không bắt đầu trận mới. Nếu game hiện hộp thoại chặn đường về, bạn có thể tự về sảnh để bot tiếp tục.
3. Mở thẻ **Tài khoản** để xem tên, cổng máy, tiến độ và thời gian cập nhật. Khi đủ trận, bot về phòng chờ, đăng xuất rồi cập nhật **done** và dừng trên máy đó. Nếu bot đang **Chờ đăng xuất**, hãy đăng xuất trong game trước khi bấm **Đã đăng xuất**.
4. Mỗi lần bắt đầu sẽ tạo tên mới. Để tiếp tục lượt dở, chọn **Dùng lại tên cũ** trên cùng máy, nhập tên đã lưu rồi xác nhận. Lựa chọn này có khi bạn chưa đặt số trận thử nghiệm cho lượt tiếp theo.

Trong thẻ **Tài khoản**, số thứ tự đánh theo các lượt đang hiển thị. Tên, số thứ tự và thanh tiến độ dùng chung màu cho cùng một user. Dùng ô tìm kiếm để lọc theo tên hoặc cổng máy. Các nút trạng thái đếm số lượt khớp với từ khóa. Cuối bảng là tổng số tài khoản riêng biệt, số lượt và số trận theo bộ lọc đang chọn.

Lịch sử lưu cục bộ ở `%LOCALAPPDATA%\TFTAutoBot\runs.sqlite3`. Tool không cần đọc hoặc ghi `acc.txt`. Không nhập mật khẩu hoặc OTP vào tool. Khi chạy cả nhóm, từng máy vẫn có lịch sử riêng và giữ đăng nhập khi đủ trận.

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
