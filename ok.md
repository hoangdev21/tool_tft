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

4. Bấm **Quét thiết bị**. Sau khi quét, tool chờ bạn bấm **Bắt đầu** trên từng máy.

## Điều khiển từng máy

Dưới nhật ký của mỗi máy có ba nút. Đối chiếu cổng ADB trong hộp xác nhận với máy muốn điều khiển.

- **Bắt đầu** tạo một tên mới sau khi bạn xác nhận chạy.
- **Tạm dừng** thay cho **Bắt đầu** khi máy đang chạy. Bạn cũng có thể bấm nút này trên dòng tài khoản đang chạy ở thẻ **Tài khoản**. Bot hoàn tất lệnh đã gửi, giữ tiến độ và chờ. **Tiếp tục** quét lại màn hình rồi thực hiện bước kế tiếp. Ví dụ, nếu bot đã mua XP 15/20 lần và vẫn ở trong trận, bot tiếp tục từ lần 16. Trận đấu và thời gian trong game vẫn chạy khi bot tạm dừng.
- **Kết thúc** dừng bot trên máy đó, giữ tài khoản đăng nhập và tiến độ. Nút này không thoát trận hoặc tắt giả lập.
- **Đăng xuất** dùng được cả khi máy đang chạy lẫn khi đã dừng. Hãy về sảnh, bấm nút rồi xác nhận. Tool dừng riêng máy này, mở Cài đặt và chờ thấy màn hình đăng nhập. Nếu chưa nhận diện được, tool báo **Chưa xác nhận đăng xuất**. Máy không tự nhận lượt khác khi đăng xuất bằng nút này.

Thanh trên cùng điều khiển cả nhóm. **Bắt đầu tất cả** dùng khi chưa máy nào chạy và tự đọc nhiệm vụ trên từng máy. Khi tạm dừng chung, bạn vẫn có thể kết thúc từng máy. Khi tiếp tục cả nhóm, máy đã tạm dừng riêng vẫn chờ bạn bấm **Tiếp tục** trên máy đó.

## Đặt số trận để chạy thử

Bấm biểu tượng **#** cạnh nút sao chép nhật ký trên máy cần thử. Nhập tổng số trận rồi bấm **Áp dụng**. Nếu máy chưa chạy, lựa chọn này chỉ áp dụng cho lượt kế tiếp, kể cả khi bấm **Bắt đầu tất cả**. Để trống rồi bấm **Áp dụng** để hủy số đã đặt trước khi chạy.

Nếu máy đang chạy, hãy nhập tổng lớn hơn số trận đã hoàn thành. Ví dụ, máy đã chơi 1 trận, đặt 3 để chơi thêm 2 trận. Máy tạm dừng nhận thay đổi khi tiếp tục. Những máy khác vẫn tự đọc Tri Ân.

## Tên lượt chạy và lịch sử từng máy

1. Bấm **Bắt đầu** rồi **Tiếp tục**, hoặc **Bắt đầu tất cả** rồi xác nhận. Mỗi máy được cấp một tên riêng như `May02-a1b2c3d4e5`, có kiểm tra trùng trong lịch sử. Tên này chỉ để theo dõi lượt chạy. Đăng nhập trực tiếp trong Riot.
2. Ở sảnh, bot mở **Nhiệm Vụ Tri Ân**, đọc dòng 20 trận hai lần, bấm **Trở về** và chờ thấy **CHƠI**. Ví dụ, 9/20 còn 11 trận. Lượt mới hiển thị 0/11. Nếu tiếp tục lượt đã ghi 3 trận, máy hiển thị 3/14. Khi thanh đã đầy và có dấu tích, bot bỏ qua bước chơi. Nếu đang ở phòng chờ hoặc màn hình chọn chế độ, bot tìm đường về sảnh trước. Nếu chưa đọc được, bot tự quét lại và không bắt đầu trận mới. Nếu game hiện hộp thoại chặn đường về, bạn có thể tự về sảnh để bot tiếp tục.
3. Mở thẻ **Tài khoản** để xem tên, cổng máy, tiến độ và thời gian cập nhật. Khi đủ trận, bot về phòng chờ, đăng xuất rồi cập nhật **Hoàn tất** và dừng trên máy đó. Nếu bot đang **Chờ đăng xuất**, hãy đăng xuất trong game trước khi bấm **Đã đăng xuất**.
4. Mỗi lần bắt đầu sẽ tạo tên mới. Để tiếp tục lượt dở, chọn **Dùng lại tên cũ** trên cùng máy, nhập tên đã lưu rồi xác nhận. Lựa chọn này có khi bạn chưa đặt số trận thử nghiệm cho lượt tiếp theo.

Trong thẻ **Tài khoản**, số thứ tự đánh theo các lượt đang hiển thị. Tên, số thứ tự và thanh tiến độ dùng chung màu cho cùng một user. Dùng ô tìm kiếm để lọc theo tên hoặc cổng máy. Các nút trạng thái đếm số lượt khớp với từ khóa. Cuối bảng là tổng số tài khoản riêng biệt, số lượt và số trận theo bộ lọc đang chọn.

Lịch sử lưu cục bộ ở `%LOCALAPPDATA%\TFTAutoBot\runs.sqlite3`. Tool không cần đọc hoặc ghi `acc.txt`. Khi chạy cả nhóm, từng máy vẫn có lịch sử riêng và giữ đăng nhập khi đủ trận.

## Quản lý tài khoản Excel

Nếu đã cài tool từ trước, chạy một lần trong PowerShell ở thư mục dự án.

~~~powershell
.\.venv\Scripts\python.exe -m pip install openpyxl
~~~

1. Chọn **Tài khoản → Nhập Excel** rồi mở file .xlsx. Mỗi dòng có tên tài khoản ở cột A và mật khẩu ở cột B. Có thể bắt đầu ngay từ dòng 1 hoặc dùng tiêu đề **Tài khoản** và **Mật khẩu**. Đặt hai cột ở định dạng **Text** trước khi nhập dữ liệu để Excel giữ nguyên số 0 ở đầu.
2. Tool đọc các trang tính đang hiện và bỏ qua dòng trống. Dòng thiếu dữ liệu hoặc chứa công thức sẽ khiến tool báo vị trí để sửa trước khi lưu cả đợt. Tên Excel trùng nhau được so sánh không phân biệt chữ hoa và chữ thường. Tool giữ dòng đầu tiên đã lưu, kể cả mật khẩu và tiến độ.
3. Tài khoản mới nằm trong **Chưa chạy**. Bấm biểu tượng mắt để xem hoặc ẩn mật khẩu từng dòng. Đăng nhập đúng tài khoản trong TFT, bấm **Chọn máy** trên dòng tương ứng, chọn máy và xác nhận. Có thể quét máy ngay trong hộp chọn. Để tiếp tục tài khoản đã dừng, chọn lại máy từ chính dòng đó.
4. Khi đủ trận, tài khoản Excel tự chuyển sang **Hoàn tất**, kể cả khi máy vẫn đang đăng xuất. Chạy trực tiếp ở thẻ **Theo dõi** vẫn tạo tên riêng cho lượt mới.
5. Chọn trạng thái, tìm theo tên hoặc cổng máy nếu cần, rồi bấm **Xuất Excel**. File chứa toàn bộ kết quả trên mọi trang của bộ lọc. Chọn **Kèm mật khẩu chưa mã hóa** để ghi mật khẩu vào cột B. Các lượt tự tạo tên luôn để trống cột này.
6. Bấm thùng rác để xóa một dòng hoặc **Xóa tất cả** để xóa mọi dòng, kể cả lịch sử và tài khoản đang bị lọc. Tool yêu cầu xác nhận và chỉ cho xóa khi các dòng cần xóa đã dừng. File gốc vẫn giữ nguyên.

**Lưu ý riêng tư** — Mật khẩu lưu dạng văn bản trong cơ sở dữ liệu trên máy và trong file xuất nếu chọn kèm mật khẩu. Nút mắt chỉ che nội dung trên màn hình. Hãy giữ các file này ở nơi riêng tư. Git chỉ chuyển mã nguồn và giao diện, mỗi máy có dữ liệu riêng.

## Tiếp tục sau khi dừng

Thời gian dừng và tạm dừng vẫn tính vào 7 phút 30 giây vì trận đấu vẫn diễn ra.

Nếu chưa có mốc lưu, bot tính từ lúc đầu tiên nhận ra đang trong trận. Mốc này hết hạn sau một giờ và được xóa khi nhận diện kết quả hoặc sảnh mới. Nếu đổi trận trong lúc bot tắt mà không qua màn hình sảnh khi bật lại, bot có thể nhầm với trận cũ. Khi chạy không có danh sách, số trận đã hoàn thành được giữ tối đa 24 giờ từ lần lưu gần nhất nếu chưa đủ mục tiêu.

Nếu TFT báo **Bạn đã mất kết nối** và còn trận đang diễn ra, sau khi bạn xác nhận chạy, bot nhận diện tiêu đề cùng nút **Kết nối lại**. Bot quay lại trận cũ và giữ đồng hồ nếu đã có mốc lưu. Khi thấy màn hình tải, bot chờ game hiển thị bước tiếp theo.

Sau **Chọn vị trí sau Mua XP (3/3)**, bot tìm bánh răng góc phải. Nếu cửa hàng đang che nút, bot tìm nút tròn màu vàng để thu gọn cửa hàng. Bot kiểm tra vị trí trên hai ảnh liên tiếp trước khi bấm. Nhật ký ghi lại vị trí bấm hoặc lý do đang chờ.

Bot chỉ bấm **ĐẦU HÀNG** khi nút sáng đỏ và chỉ tìm dấu xác nhận sau khi đã gửi lệnh đầu hàng. Nếu sau 8 giây vẫn thấy bàn đấu, bot kiểm tra lại Cài đặt. Chỉ khi thấy màn hình kết quả, bot mới cộng trận.

Khi sao chép tool, giữ `gui_tool.py`, `tool.py`, `match_exit.py`, `tribute.py`, `roster.py`, `account_excel.py`, `account_flow.py`, `screen_markers.py`, `account_markers.npz` và các ảnh `.png` cùng thư mục.

## Cài trên máy mới

- Cài **Python 3.11 64-bit** cho Windows. Giữ tùy chọn Python Launcher (`py`) trong bộ cài.
- Cài **MuMu Player hoặc LDPlayer** và TFT. Bật ADB trên giả lập.
- Giữ nguyên thư mục `adb` đi kèm, gồm `adb.exe`, `AdbWinApi.dll` và `AdbWinUsbApi.dll`. Nếu thiếu, có thể dùng **Chọn ADB** để trỏ đến `adb.exe` của giả lập.
- Gói Python `pytesseract` cần có để mở tool. Chỉ cần cài thêm **Tesseract OCR** nếu dùng chức năng đọc chữ. Mã nguồn tìm chương trình tại `C:\Program Files\Tesseract-OCR\tesseract.exe`. Bot đo thanh tiến độ và đối chiếu với bộ đếm khi Tesseract đọc được số.

Mở PowerShell trong thư mục chứa `gui_tool.py`. Nếu chuyển từ máy khác, tạo môi trường mới tại máy đích, bỏ qua thư mục `.venv` khi sao chép. Các phiên bản dưới đây khớp với môi trường đã kiểm tra trên máy hiện tại.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install PySide6-WebEngine==6.12.1.140 opencv-python==5.1.0.95 numpy==2.4.6 pytesseract==0.3.13 pillow==13.0.0 openpyxl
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
