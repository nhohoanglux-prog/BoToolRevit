# -*- coding: utf-8 -*-
# @name: Bảng diện tích
# @group: Thống kê
# @desc: Diện tích phòng và tường, xuất file CSV mở bằng Excel.
# @version: 1.0.0
# @date: 2027-01-02
# @keywords: dien tich, thong ke, excel, csv, room, wall, du toan
import io

from pyrevit import forms, revit, DB

M2 = 0.09290304


def cell(v):
    return u'"%s"' % (u'%s' % v).replace(u'"', u'""')


def run(uiapp):
    doc = revit.doc
    rows = [[u'Loại', u'Tầng', u'Số', u'Tên / kiểu tường', u'Diện tích (m2)']]
    for r in DB.FilteredElementCollector(doc).OfCategory(DB.BuiltInCategory.OST_Rooms).WhereElementIsNotElementType():
        if r.Area > 0:
            name = r.get_Parameter(DB.BuiltInParameter.ROOM_NAME).AsString()
            rows.append([u'Phòng', r.Level.Name, r.Number, name, round(r.Area * M2, 2)])
    for w in DB.FilteredElementCollector(doc).OfClass(DB.Wall).WhereElementIsNotElementType():
        p = w.get_Parameter(DB.BuiltInParameter.HOST_AREA_COMPUTED)
        lv = doc.GetElement(w.LevelId)
        if p and p.AsDouble() > 0:
            rows.append([u'Tường', lv.Name if lv else u'', u'', w.Name, round(p.AsDouble() * M2, 2)])
    if len(rows) == 1:
        forms.alert(u'Chưa có phòng hay tường nào.')
        return
    path = forms.save_file(file_ext='csv', default_name=u'dien_tich')
    if path:
        with io.open(path, 'w', encoding='utf-8-sig', newline=u'\r\n') as f:
            f.write(u''.join(u','.join(cell(v) for v in row) + u'\n' for row in rows))
        forms.alert(u'Đã ghi %d dòng vào:\n%s' % (len(rows) - 1, path))
