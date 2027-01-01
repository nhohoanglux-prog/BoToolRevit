# -*- coding: utf-8 -*-
"""Phần thuần của cửa sổ Nói (không cần Revit): lời dặn Gemini, đọc trả lời, chặn mã nguy hiểm."""
import json
import re

import bang

MODELS = ['gemini-flash-latest', 'gemini-3.8-flash', 'gemini-3.5-flash-lite']

CHI_DAN = u"""Bạn là trợ lý Revit. Người dùng nhắn hoặc nói tiếng Việt. Trả về DUY NHẤT JSON:
{"nghe":"lời người dùng nói nếu có âm thanh, không thì rỗng","traloi":"1-3 câu tiếng Việt: sẽ làm gì","ten":"tên nút ngắn tiếng Việt","ma":"mã IronPython 2.7 cho Revit API, rỗng nếu chỉ hỏi đáp"}
Mã đã có sẵn biến doc, uidoc, uiapp, DB (Autodesk.Revit.DB), mm(v) đổi mm sang feet, eid(id) lấy số của ElementId.
Giao dịch (Transaction) đã mở sẵn, không tự mở. Muốn báo kết quả thì gán vào biến ket_qua.
Quy tắc mã: không dùng f-string; không đọc ghi tệp, không mạng, không lưu, đóng hay đồng bộ file; chỉ được import math, Autodesk.Revit.*, System.Collections.Generic.
"Cái đang chọn" là uidoc.Selection.GetElementIds(). Không chắc thì để ma rỗng và hỏi lại trong traloi."""

_CAM = re.compile(r'__|#khong-tx|\b(open|eval|exec|execfile|compile|reload|getattr|setattr|globals|locals|vars|input|raw_input)\s*\('
                  r'|\bexec\b|\.(Save|SaveAs|Close|SynchronizeWithCentral|ReloadLatest|PostCommand|Export|ExportImage|Print|SubmitPrint)\s*\(')
_NHAP = re.compile(r'^(import math|from math import [\w ,*]+|from Autodesk\.Revit(\.\w+)* import [\w ,*()]+'
                   r'|from System\.Collections\.Generic import [\w ,]+)$')
_XOA = re.compile(r'\.(Delete|Ungroup|Purge\w*)\s*\(')


def blocked(code):
    """Trả chuỗi bị cấm đầu tiên, không có thì None."""
    m = _CAM.search(code)
    if m:
        return m.group(0)
    for part in re.split(r'[\n;]', code):
        if re.search(r'(^|[\s:])import\b', part) and not _NHAP.match(part.strip()):
            return part.strip()
    return None


def deletes(code):
    return bool(_XOA.search(code))


def body(text, wav64, img64, before):
    parts = []
    if before:
        parts.append({'text': u'Lượt trước (để hiểu câu nối tiếp): ' + before})
    if text:
        parts.append({'text': text})
    if wav64:
        parts.append({'inline_data': {'mime_type': 'audio/wav', 'data': wav64}})
    if img64:
        parts.append({'inline_data': {'mime_type': 'image/jpeg', 'data': img64}})
    return json.dumps({'system_instruction': {'parts': [{'text': CHI_DAN}]},
                       'contents': [{'role': 'user', 'parts': parts}],
                       'generationConfig': {'responseMimeType': 'application/json'}}, ensure_ascii=False)


def reply(raw):
    parts = json.loads(raw)['candidates'][0]['content']['parts']
    text = u''.join(p['text'] for p in parts if p.get('text') and not p.get('thought'))
    text = re.sub(r'^\s*```(json)?|```\s*$', u'', text)
    data = json.loads(text)
    return dict((k, u'%s' % (data.get(k) or u'')) for k in ('nghe', 'traloi', 'ten', 'ma'))


def file_name(title):
    return re.sub(r'[^a-z0-9]+', '_', str(bang.plain(title).encode('ascii', 'ignore').decode('ascii'))).strip('_')[:60] or 'lenh_moi'
