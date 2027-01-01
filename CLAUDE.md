# BoToolRevit – ghi chú cho Claude
- Trả lời tiếng Việt có dấu. Kho công khai: không đưa thông tin riêng.
- Revit 2021+, pyRevit, IronPython 2.7 (không dùng cú pháp Python 3).
- Giao diện: bản nháp 3 "Tạp chí" (trắng, đen, nâu đất #A4502F, nhóm đánh số xổ ra kèm ảnh), phúc chọn 02.01.2027.
- Tool mới: BoTool.extension/lib/tools/<id>.py (đầu file @name @group @desc @version @date @keywords, hàm run(uiapp)) + ảnh lib/anh/<id>.png.
- Sửa xong: tăng PANEL_VERSION/PANEL_DATE trong lib/bang.py (kể cả khi chỉ sửa tool), thêm dòng "- vX.Y.Z: ..." vào CHANGELOG.md, chạy python3 dong_goi.py, push main.
- Cầu nối Claude: lib/botool_mcp.py, lib/viec.py (gói .mcpb ở kho BoToolSketchUp MCP/). Bản trong KienThucKienTruc Cong-cu/Revit là bản cũ.
- CHƯA chạy trên Revit thật.
