# -*- coding: utf-8 -*-
# @name: Xuất hồ sơ
# @group: Xuất file
# @desc: Nhiều sheet ra PDF (Revit 2022+) hoặc DWG một lần, tên theo ngày.
# @version: 1.0.0
# @date: 2027-01-02
# @keywords: in, pdf, dwg, sheet, ban ve, export, xuat ban ve
import os
import time

from pyrevit import forms, revit, DB
from System.Collections.Generic import List

KEEP = u'Để nguyên chất lượng'
CLAUDE = u'Gửi cho Claude (tối đa 29 MB)'
CUSTOM = u'Tự nhập số MB'


def safe(s):
    return u''.join(u'-' if c in u'\\/:*?"<>|{}[];~' else c for c in s).strip()


def pdf(doc, folder, name, ids, limit):
    """Xuất gộp; quá dung lượng thì hạ chất lượng ảnh raster rồi xuất lại."""
    path = os.path.join(folder, name + u'.pdf')
    mb = 0
    for q in ('High', 'Medium', 'Low'):
        opt = DB.PDFExportOptions()
        opt.Combine = True
        opt.FileName = name
        opt.RasterQuality = getattr(DB.RasterQualityType, q)
        if not doc.Export(folder, ids, opt):
            return u'Revit không xuất được PDF.'
        mb = os.path.getsize(path) / 1048576.0
        if not limit or mb <= limit:
            return u'%s (%.1f MB)' % (path, mb)
    return u'%s\nVẫn %.1f MB, quá %.0f MB: hãy bớt sheet.' % (path, mb, limit)


def run(uiapp):
    doc = revit.doc
    sheets = forms.select_sheets(title=u'Chọn sheet cần xuất')
    if not sheets:
        return
    kinds = [u'DWG'] if int(uiapp.Application.VersionNumber) < 2022 else [u'PDF', u'DWG']
    kind = forms.CommandSwitchWindow.show(kinds, message=u'Xuất định dạng nào? (PDF cần Revit 2022 trở lên)')
    if not kind:
        return
    limit = None
    if kind == u'PDF':
        pick = forms.CommandSwitchWindow.show([KEEP, CLAUDE, CUSTOM], message=u'Dung lượng')
        if not pick:
            return
        if pick == CLAUDE:
            limit = 29.0
        elif pick == CUSTOM:
            try:
                limit = float(forms.ask_for_string(default=u'20', prompt=u'Tối đa bao nhiêu MB?').replace(u',', u'.'))
            except (AttributeError, ValueError):
                return
    folder = forms.pick_folder(title=u'Lưu vào thư mục nào?')
    if not folder:
        return
    stamp = time.strftime('%Y-%m-%d_%Hh%M')
    title = safe(doc.Title)
    if kind == u'PDF':
        ids = List[DB.ElementId]([s.Id for s in sorted(sheets, key=lambda s: s.SheetNumber)])
        forms.alert(pdf(doc, folder, u'%s_%s' % (title, stamp), ids, limit), title=u'Xuất hồ sơ')
        return
    sub = os.path.join(folder, u'%s_%s' % (title, stamp))
    if not os.path.isdir(sub):
        os.makedirs(sub)
    fail = []
    for s in sheets:
        name = safe(u'%s - %s' % (s.SheetNumber, s.Name))
        if not doc.Export(sub, name, List[DB.ElementId]([s.Id]), DB.DWGExportOptions()):
            fail.append(s.SheetNumber)
    forms.alert(u'Xuất %d/%d sheet vào:\n%s' % (len(sheets) - len(fail), len(sheets), sub))
