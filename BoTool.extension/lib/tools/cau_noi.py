# -*- coding: utf-8 -*-
# @name: Cầu nối Claude
# @group: Claude
# @desc: Bật hoặc tắt cho Claude điều khiển Revit (chỉ trong máy này).
# @version: 1.0.0
# @date: 2027-01-02
# @keywords: mcp, claude, ket noi, bat tat
from pyrevit import forms

import botool_mcp


def run(uiapp):
    on = not botool_mcp.enabled()
    botool_mcp.set_enabled(on)
    forms.alert(u'Đã BẬT cầu nối Claude (tự bật ở các lần mở Revit sau).' if on else u'Đã TẮT cầu nối Claude.')
