# -*- coding: utf-8 -*-
# @name: Đánh số phòng, cửa
# @group: Đặt tên
# @desc: Đánh số theo vị trí trong view đang mở, từ trên xuống, trái sang phải.
# @version: 1.0.0
# @date: 2027-01-02
# @keywords: so phong, so cua, mark, room, door, danh so
from pyrevit import forms, revit, DB

import bang


def run(uiapp):
    doc, view = revit.doc, revit.uidoc.ActiveView
    kind = forms.CommandSwitchWindow.show([u'Phòng', u'Cửa đi', u'Cửa sổ'], message=u'Đánh số gì trong view này?')
    if not kind:
        return
    cat, bip = {u'Phòng': (DB.BuiltInCategory.OST_Rooms, DB.BuiltInParameter.ROOM_NUMBER),
                u'Cửa đi': (DB.BuiltInCategory.OST_Doors, DB.BuiltInParameter.ALL_MODEL_MARK),
                u'Cửa sổ': (DB.BuiltInCategory.OST_Windows, DB.BuiltInParameter.ALL_MODEL_MARK)}[kind]
    items = []
    for e in DB.FilteredElementCollector(doc, view.Id).OfCategory(cat).WhereElementIsNotElementType():
        p = getattr(e.Location, 'Point', None)
        if p:
            # toạ độ theo trục của view, nên mặt bằng xoay vẫn đúng "trên, trái"
            items.append((p.DotProduct(view.RightDirection), p.DotProduct(view.UpDirection), e))
    if not items:
        forms.alert(u'View này không có %s nào đã đặt.' % kind.lower())
        return
    first = forms.ask_for_string(default=u'01', prompt=u'Số đầu tiên (giữ số 0 và tiền tố, vd P101):', title=u'Đánh số')
    if not first:
        return
    head = first.rstrip(u'0123456789')
    digits = first[len(head):] or u'1'
    ordered = bang.reading_order(items, 1500 / 304.8)
    with revit.Transaction(u'BoTool: đánh số ' + kind):
        for i, e in enumerate(ordered):  # đặt số tạm trước để không trùng giữa chừng
            e.get_Parameter(bip).Set(u'~tam%d' % i)
        for i, e in enumerate(ordered):
            e.get_Parameter(bip).Set(head + str(int(digits) + i).zfill(len(digits)))
    forms.alert(u'Đã đánh số %d %s. Ctrl+Z để hoàn tác.' % (len(ordered), kind.lower()))
