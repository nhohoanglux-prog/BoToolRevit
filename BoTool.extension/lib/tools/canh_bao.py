# -*- coding: utf-8 -*-
# @name: Gom cảnh báo
# @group: Kiểm tra
# @desc: Gom cảnh báo giống nhau của file, chọn một loại là tới chỗ lỗi.
# @version: 1.0.0
# @date: 2027-01-02
# @keywords: warning, loi, kiem tra, trung, canh bao
from pyrevit import forms, revit, DB
from System.Collections.Generic import List


def run(uiapp):
    groups = {}
    for w in revit.doc.GetWarnings():
        groups.setdefault(w.GetDescriptionText(), []).extend(w.GetFailingElements())
    if not groups:
        forms.alert(u'File không có cảnh báo nào.')
        return
    names = dict((u'(%d)  %s' % (len(v), k), v) for k, v in groups.items())
    pick = forms.SelectFromList.show(sorted(names, key=lambda n: -len(names[n])), title=u'Cảnh báo',
                                     button_name=u'Tới chỗ lỗi', width=800)
    if pick:
        ids = List[DB.ElementId](names[pick])
        revit.uidoc.Selection.SetElementIds(ids)
        revit.uidoc.ShowElements(ids)
