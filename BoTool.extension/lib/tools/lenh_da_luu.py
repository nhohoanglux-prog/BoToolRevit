# -*- coding: utf-8 -*-
# @name: Lệnh đã lưu
# @group: Claude
# @desc: Chạy lại việc Claude đã làm, không tốn token.
# @version: 1.0.0
# @date: 2027-01-02
# @keywords: lenh, macro, claude, chay lai
from pyrevit import forms

import botool_mcp


def run(uiapp):
    items = sorted(u'%s  |  %s' % (n, botool_mcp.describe(p)) for n, p in botool_mcp.commands().items())
    pick = forms.SelectFromList.show(items, title=u'Lệnh đã lưu', button_name=u'Chạy')
    if pick:
        res = botool_mcp.saved(uiapp, pick.split(u'  |  ')[0], {})
        forms.alert(res['text'], title=u'Xong' if res['ok'] else u'Lỗi')
