# -*- coding: utf-8 -*-
# @name: Hiện lại tất cả
# @group: View
# @desc: Bỏ ẩn mọi vật đã Hide trong view và tắt ẩn tạm.
# @version: 1.0.0
# @date: 2027-01-02
# @keywords: bo an, unhide, hide, an, mat doi tuong, isolate
from pyrevit import forms, revit, DB
from System.Collections.Generic import List


def run(uiapp):
    doc, view = revit.doc, revit.uidoc.ActiveView
    ids = List[DB.ElementId]()
    for e in DB.FilteredElementCollector(doc).WhereElementIsNotElementType():
        if e.IsHidden(view):
            ids.Add(e.Id)
    temp = view.IsInTemporaryViewMode(DB.TemporaryViewMode.TemporaryHideIsolate)
    if not ids.Count and not temp:
        forms.alert(u'View này không có vật nào bị Hide.\nNếu vẫn thiếu hình: xem Visibility/Graphics, filter hoặc crop.')
        return
    with revit.Transaction(u'BoTool: hiện lại tất cả'):
        if temp:
            view.DisableTemporaryViewMode(DB.TemporaryViewMode.TemporaryHideIsolate)
        if ids.Count:
            view.UnhideElements(ids)
    forms.alert(u'Đã hiện lại %d vật%s.' % (ids.Count, u' và tắt ẩn tạm' if temp else u''))
