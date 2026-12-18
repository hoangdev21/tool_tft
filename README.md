# TFT Auto Bot

Giao diện React chạy trong cửa sổ Qt WebEngine của `gui_tool.py`. Bản dựng trong `web/dist` chạy ngoại tuyến, không cần máy chủ, Node.js hay trình duyệt bên ngoài. Giữ cả thư mục này khi sao chép tool. Khi mở, bot chờ bạn quét thiết bị, bấm **Bắt đầu** và xác nhận.

## Cập nhật từ giao diện Qt cũ

```powershell
.\.venv\Scripts\python.exe -m pip install PySide6-WebEngine==6.12.1.140
.\.venv\Scripts\pythonw.exe .\gui_tool.py
```

## Mỗi máy một tài khoản

Chạy `gui_tool.py` và mở thẻ **Tài khoản**. Lưu mỗi tên vào một dòng trong `acc.txt`, đặt số trận mỗi tài khoản rồi quét thiết bị. Khi xác nhận **Bắt đầu**, mỗi máy nhận một tên riêng. Bạn đăng nhập trực tiếp trong Riot. Bot tự nhận diện sảnh, chạy đủ trận, chọn **Chơi lại** để về phòng chờ rồi đăng xuất và nhận tên tiếp theo. Tên chỉ dùng để phân lượt, bot không kiểm tra danh tính Riot. Không lưu mật khẩu trong tệp.

Nếu `acc.txt` có các cột phân cách bằng dấu cách hoặc Tab, bot chỉ dùng tên ở cột đầu mỗi dòng. Dùng tên viết liền để tránh bị cắt ngắn. Bấm **Tài khoản → Quét lại** sau khi sửa tệp bên ngoài. Giao diện không ghi đè tệp nhiều cột.

Để trống danh sách nếu muốn giữ tài khoản đang mở trên từng máy. Xem [hướng dẫn khôi phục lượt đang chạy](ok.md) và cách xử lý khi máy chờ đăng nhập hoặc đăng xuất. Giữ tệp `account_markers.npz` cạnh `account_flow.py` để nhận diện giao diện game 960 × 540.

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
