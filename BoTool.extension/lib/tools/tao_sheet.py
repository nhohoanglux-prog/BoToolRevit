# -*- coding: utf-8 -*-
# @name: Tạo sheet hàng loạt
# @group: Dàn trang
# @desc: Tạo nhiều sheet từ danh sách, đặt sẵn mỗi sheet một view.
# @version: 1.0.0
# @date: 2027-01-02
# @keywords: sheet, khung ten, dan trang, viewport, to ban ve
from pyrevit import forms, revit, DB


def run(uiapp):
    doc = revit.doc
    block = forms.select_titleblocks(title=u'Chọn khung tên')
    if block is None:
        return
    text = forms.ask_for_string(default=u'A101 Mặt bằng tầng 1; A102 Mặt bằng tầng 2', title=u'Tạo sheet',
                                prompt=u'Mỗi sheet: số, dấu cách, tên. Cách nhau bằng dấu ;')
    if not text:
        return
    used = set(s.SheetNumber for s in DB.FilteredElementCollector(doc).OfClass(DB.ViewSheet))
    want, skip = [], []
    for part in text.split(u';'):
        bits = part.split(None, 1)
        if not bits:
            continue
        if bits[0] in used:
            skip.append(bits[0])
        else:
            used.add(bits[0])
            want.append((bits[0], bits[1].strip() if len(bits) > 1 else u''))
    if not want:
        forms.alert(u'Không có sheet nào mới (số đã dùng: %s).' % u', '.join(skip))
        return
    views = forms.select_views(title=u'Chọn view đặt vào sheet theo thứ tự (bỏ qua nếu không cần)') or []
    made, placed = 0, 0
    with revit.Transaction(u'BoTool: tạo sheet'):
        for i, (number, name) in enumerate(want):
            sheet = DB.ViewSheet.Create(doc, block)
            sheet.SheetNumber = number
            if name:
                sheet.Name = name
            made += 1
            if i < len(views) and DB.Viewport.CanAddViewToSheet(doc, sheet.Id, views[i].Id):
                doc.Regenerate()
                o = sheet.Outline
                centre = DB.XYZ((o.Min.U + o.Max.U) / 2, (o.Min.V + o.Max.V) / 2, 0)
                DB.Viewport.Create(doc, sheet.Id, views[i].Id, centre)
                placed += 1
    msg = u'Đã tạo %d sheet, đặt %d view.' % (made, placed)
    if skip:
        msg += u'\nBỏ qua số đã có: ' + u', '.join(skip)
    forms.alert(msg)
