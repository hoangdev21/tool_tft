# Cài đặt và chạy TFT Auto Bot trên Windows

## Chạy ngay trên máy này

Giao diện Liquid Glass dùng Qt WebEngine và bản dựng React trong `web/dist`. Giữ nguyên thư mục này khi sao chép tool. Các nút mặt trời, mặt trăng và máy tính ở góc trên bên phải đổi giữa giao diện sáng, tối và theo hệ thống.

Máy đã có Python 3.11.9, môi trường `.venv`, các thư viện cần thiết và ADB. Không cần cài lại nếu bước kiểm tra bên dưới báo `OK`.

1. Mở MuMu Player hoặc LDPlayer, bật ADB trong cài đặt giả lập và mở TFT.
2. Đặt màn hình ngang **960 × 540**. Nếu đang trong trận, cứ để nguyên màn hình hiện tại.
3. Mở PowerShell và chạy hai dòng sau.

```powershell
Set-Location 'Y:\tool\tool'
.\.venv\Scripts\python.exe .\gui_tool.py
```

4. Kiểm tra thẻ **Tài khoản**, đặt số trận trong **Cấu hình**, rồi **Quét thiết bị**. Chỉ khi bấm **Bắt đầu** và xác nhận thì bot mới thao tác trong game.

## Chạy theo danh sách tài khoản

Dùng thẻ **Tài khoản** hoặc sửa `acc.txt` nằm cạnh `gui_tool.py`. Mỗi dòng là một tên hiển thị hoặc nhãn riêng. Không nhập mật khẩu, OTP hay mã phiên. Bỏ trống dòng hoặc thêm dấu `#` ở đầu để bỏ qua.

Mỗi tên cần viết liền. Nếu tệp có nhiều cột, tool chỉ lấy tên trước **dấu cách** hoặc **Tab** đầu tiên trên mỗi dòng. Tool không hiển thị, nhập hoặc lưu lại các cột còn lại. Danh sách này chỉ xem được trong giao diện để tránh ghi đè tệp. Sau khi sửa tệp bên ngoài, vào **Tài khoản → Quét lại**. Tool cũng quét lại khi bấm **Bắt đầu**. Cột đầu phải có tên riêng cho từng dòng.

Ví dụ với ba tài khoản trên hai máy

```text
MayXanh
MayVang
MayDo
```

1. Chọn **Lưu danh sách**. Đặt **Số trận mỗi tài khoản**. Với danh sách trên, máy 01 nhận MayXanh và máy 02 nhận MayVang. Máy nào xong trước sẽ nhận MayDo. Máy dư sẽ đứng chờ.
2. Khi gặp màn hình đầu, bot mở **Đăng nhập**. Bạn tự đăng nhập trong Riot trên từng máy. Khi thấy sảnh hoặc phòng chờ sau biểu mẫu Riot, bot tiếp tục. Nếu đã đăng nhập từ trước hoặc đang trong trận, kiểm tra tên trên ô máy rồi bấm **Đúng tài khoản**. Bot không xác minh danh tính Riot từ tên trong tệp.
3. Khi đủ trận, bot bấm **Chơi lại** để về phòng chờ, mở **Cài đặt → Tổng quát → Đăng xuất**, rồi chờ màn hình đăng nhập. Bot không bấm **Bắt đầu** trận mới trong lúc chuyển tài khoản. Nếu không nhận diện được, bot chuyển sang **Chờ đăng xuất**. Bạn có thể tự đăng xuất rồi bấm **Đã đăng xuất** nếu cần.
4. Mỗi lần hoàn tất, nhật ký của máy báo **done**. Hết danh sách, các máy dừng. Lần bấm **Bắt đầu** sau đó sẽ chạy một lượt mới.

Để tránh chạy nhầm nick, bật **Chờ tôi xác nhận đúng tài khoản trên từng máy** ở thẻ **Tài khoản** trước khi chạy danh sách. Mỗi khi nhận tên mới, máy sẽ chờ bạn bấm **Đúng tài khoản**. Tùy chọn này mặc định tắt khi mở lại tool.

Nếu `acc.txt` trống hoặc chỉ có ghi chú, mỗi máy chạy tài khoản đang mở, dừng khi đủ trận và giữ nguyên đăng nhập. Tệp cũ `accounts.txt` không được dùng. Nếu tệp sai định dạng hoặc trùng tên, sửa trực tiếp `acc.txt` theo dòng báo lỗi rồi mở lại thẻ **Tài khoản**.

## Tiếp tục sau khi dừng

Mở lại tool, giữ nguyên cổng ADB và mục tiêu số trận, quét thiết bị rồi xác nhận **Bắt đầu**. Bot lưu tiến độ trong `%LOCALAPPDATA%\TFTAutoBot`. Thời gian dừng và tạm dừng vẫn tính vào 7 phút 30 giây vì trận đấu vẫn diễn ra.

Khi chạy danh sách, giữ nguyên tên và thứ tự trong `acc.txt`. Mỗi lượt có bộ đếm riêng. Bot giữ máy được giao và bỏ qua tài khoản đã xong trong lượt đó. Nếu dừng đúng lúc chờ đăng xuất, bot đợi bạn đăng xuất hoặc nhận diện màn hình đăng nhập để tránh đăng xuất nhầm. Đổi thứ tự, thêm bớt tài khoản hoặc đổi số trận sẽ dùng một bộ tiến độ khác.

Nếu chưa có mốc lưu, bot tính từ lúc đầu tiên nhận ra đang trong trận. Mốc này hết hạn sau một giờ và được xóa khi nhận diện kết quả hoặc sảnh mới. Nếu đổi trận trong lúc bot tắt mà không qua màn hình sảnh khi bật lại, bot có thể nhầm với trận cũ. Khi chạy không có danh sách, số trận đã hoàn thành được giữ tối đa 24 giờ từ lần lưu gần nhất nếu chưa đủ mục tiêu.

Nếu TFT báo **Bạn đã mất kết nối** và còn trận đang diễn ra, sau khi bạn xác nhận chạy, bot nhận diện tiêu đề cùng nút **Kết nối lại**. Bot quay lại trận cũ và giữ đồng hồ nếu đã có mốc lưu. Khi thấy màn hình tải, bot chờ game hiển thị bước tiếp theo.

Khi sao chép tool, giữ `gui_tool.py`, `tool.py`, `roster.py`, `account_flow.py`, `screen_markers.py`, `account_markers.npz` và các ảnh `.png` cùng thư mục.

## Cài trên máy mới

- Cài **Python 3.11 64-bit** cho Windows. Giữ tùy chọn Python Launcher (`py`) trong bộ cài.
- Cài **MuMu Player hoặc LDPlayer** và TFT. Bật ADB trên giả lập.
- Giữ nguyên thư mục `adb` đi kèm, gồm `adb.exe`, `AdbWinApi.dll` và `AdbWinUsbApi.dll`. Nếu thiếu, có thể dùng **Chọn ADB** để trỏ đến `adb.exe` của giả lập.
- Gói Python `pytesseract` cần có để mở tool. Chỉ cần cài thêm **Tesseract OCR** nếu dùng chức năng đọc chữ. Mã nguồn tìm chương trình tại `C:\Program Files\Tesseract-OCR\tesseract.exe`. Luồng chạy từ nút CHƠI hiện không gọi chức năng này.

Mở PowerShell trong thư mục chứa `gui_tool.py`. Nếu chuyển từ máy khác, tạo môi trường mới tại máy đích, bỏ qua thư mục `.venv` khi sao chép. Các phiên bản dưới đây khớp với môi trường đã kiểm tra trên máy hiện tại.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install PySide6-WebEngine==6.12.1.140 opencv-python==5.1.0.95 numpy==2.4.6 pytesseract==0.3.13 pillow==13.0.0
```

## Kiểm tra khi tool không chạy

Chạy trong thư mục chứa `gui_tool.py`.

```powershell
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -c "import PySide6.QtWebEngineWidgets, cv2, numpy, pytesseract, tool, gui_tool; print('OK')"
.\adb\adb.exe devices
```

- **Báo thiếu thư viện** — Hai lệnh đầu cần in ra `No broken requirements found.` và `OK`. Nếu báo thiếu gói, chạy lại lệnh cài thư viện bằng Python trong `.venv`. Trên máy này, Python mặc định thiếu `PySide6`, `cv2` và `pytesseract`.
- **Không thấy giả lập** — Lệnh cuối cần có dòng trạng thái `device`. Kiểm tra ADB trong giả lập, mở lại giả lập rồi bấm **Quét Thiết Bị**.
- **Một tab hiện nhiều lần** — Khi kiểm tra máy này, `127.0.0.1:16416`, `127.0.0.1:7555` và `emulator-5556` cùng trỏ đến một phiên MuMu. Nếu vẫn gặp đúng trường hợp này, dừng bot, để trống ô cổng MuMu, chạy lệnh dưới đây rồi bấm **Quét Thiết Bị**. Lệnh ngắt kết nối ADB phụ qua cổng 7555. Chỉ chạy khi đã xác nhận đây là kết nối trùng.

```powershell
.\adb\adb.exe disconnect 127.0.0.1:7555
```

- **Bot báo chưa rõ màn hình** — Kiểm tra game đã tải xong, không có cửa sổ che nút và các ảnh PNG nằm cùng thư mục với `gui_tool.py`.
