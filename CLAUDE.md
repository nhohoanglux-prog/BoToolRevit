# BoToolRevit – ghi chú cho Claude
- Trả lời tiếng Việt có dấu. Kho công khai: không đưa thông tin riêng.
- Revit 2021+, pyRevit, IronPython 2.7 (không dùng cú pháp Python 3).
- Giao diện: bản nháp 3 "Tạp chí" (nhóm đánh số xổ ra kèm ảnh), từ v1.1.0 đen trắng + Playfair Display giống trang Tải bộ tool trên web (phúc, 02.01.2027). lib/PlayfairDisplay.ttf: giấy phép SIL OFL 1.1.
- Tool mới: BoTool.extension/lib/tools/<id>.py (đầu file @name @group @desc @version @date @keywords, hàm run(uiapp)) + ảnh lib/anh/<id>.png.
- Sửa xong: tăng PANEL_VERSION/PANEL_DATE trong lib/bang.py (kể cả khi chỉ sửa tool), thêm dòng "- vX.Y.Z: ..." vào CHANGELOG.md, chạy python3 dong_goi.py, push main.
- Nút "Nói" (Noi.pushbutton + lib/chat_core.py): chat bằng khóa của người dùng (PROVIDERS trong chat_core.py, tự xoay khi hết lượt), khóa mã hóa ở %APPDATA%\\BoTool\\khoa, mỗi hãng một khóa, không đưa khóa vào kho. Mã chỉ chạy khi bấm Chạy.
- Cầu nối Claude: lib/botool_mcp.py, lib/viec.py (gói .mcpb ở kho BoToolSketchUp MCP/). Bản trong KienThucKienTruc Cong-cu/Revit là bản cũ.
- CHƯA chạy trên Revit thật.
