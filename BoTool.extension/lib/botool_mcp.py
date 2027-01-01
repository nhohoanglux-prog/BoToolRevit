# -*- coding: utf-8 -*-
"""Lõi cầu nối Claude cho Revit (IronPython 2.7, Revit 2021+). Không phụ thuộc pyRevit để thử được ngoài Revit."""
import io
import json
import os
import re
import sys
import time
import traceback
import uuid

BASE = os.path.join(os.environ.get('APPDATA') or os.path.expanduser('~'), 'BoToolSketchUp', 'mcp', 'revit')
BUILTIN = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lenh_san')
PORT = 9878


def path(*parts):
    return os.path.join(BASE, *parts)


def _mkdir(d):
    if not os.path.isdir(d):
        os.makedirs(d)


def read(p):
    try:
        with io.open(p, 'rb') as f:  # đọc cả file rồi mới giải mã (IronPython)
            return f.read().decode('utf-8-sig').replace(u'\r\n', u'\n')
    except (IOError, OSError):
        return u''


def write(p, text):
    _mkdir(os.path.dirname(p))
    with io.open(p, 'w', encoding='utf-8') as f:
        f.write(u'' + text)


def enabled():
    return read(path('bat.txt')).strip() == u'1'


def set_enabled(on):
    """Bật: sinh token mới. Tắt: để trống token nên mọi yêu cầu bị từ chối."""
    write(path('bat.txt'), u'1' if on else u'0')
    write(path('token.txt'), u'' + uuid.uuid4().hex if on else u'')


def commands():
    found = {}
    for d in (BUILTIN, path('lenh')):
        if os.path.isdir(d):
            for f in os.listdir(d):
                if f.endswith('.py'):
                    found[f[:-3]] = os.path.join(d, f)
    return found


def describe(p):
    for line in read(p).splitlines():
        if not line.startswith(u'# -*-'):
            return line.lstrip(u'# ').strip()
    return u''


def save(name, desc, code):
    target = path('lenh', name + '.py')
    if os.path.exists(target):  # không xoá: cất bản cũ
        _mkdir(path('_to_delete'))
        os.rename(target, path('_to_delete', '%s_%d.py' % (name, int(time.time() * 1000))))
    write(target, u'# %s\n%s' % (u' '.join((desc or u'').split()), code))


def namespace(uiapp, args):
    from Autodesk.Revit import DB
    uidoc = uiapp.ActiveUIDocument
    return {'uiapp': uiapp, 'uidoc': uidoc, 'doc': uidoc.Document if uidoc else None, 'DB': DB, 'args': args,
            'mm': lambda v: v / 304.8, 'eid': lambda i: i.IntegerValue if hasattr(i, 'IntegerValue') else i.Value}


def _start(ns, label):
    """Mở giao dịch; cảnh báo tự bỏ qua, lỗi thì hoàn tác chứ không bật hộp thoại treo Revit."""
    DB = ns['DB']

    class Quiet(DB.IFailuresPreprocessor):
        def PreprocessFailures(self, acc):
            for m in list(acc.GetFailureMessages()):
                if m.GetSeverity() == DB.FailureSeverity.Warning:
                    ns['canh_bao'].append(m.GetDescriptionText())
                    acc.DeleteWarning(m)
                else:
                    ns['loi'].append(m.GetDescriptionText())
                    return DB.FailureProcessingResult.ProceedWithRollBack
            return DB.FailureProcessingResult.Continue

    t = DB.Transaction(ns['doc'], u'MCP: ' + label)
    t.Start()
    opt = t.GetFailureHandlingOptions()
    opt.SetFailuresPreprocessor(Quiet())
    opt.SetForcedModalHandling(False)
    t.SetFailureHandlingOptions(opt)
    return t


def clip(s):
    return s[:2000] + u'…(cắt bớt)' if len(s) > 2000 else s


class _Out(object):
    def __init__(self):
        self.parts = []

    def write(self, s):
        self.parts.append(s.decode('utf-8') if isinstance(s, bytes) else s)

    def flush(self):
        pass


def run(uiapp, code, args, label):
    if uiapp.ActiveUIDocument is None:
        return {'ok': False, 'text': u'Chưa mở file Revit nào.'}
    ns = namespace(uiapp, args or {})
    ns['canh_bao'], ns['loi'] = [], []
    out, old, tx = _Out(), sys.stdout, None
    try:
        sys.stdout = out
        if not code.lstrip().startswith(u'#khong-tx'):
            tx = _start(ns, label)
        exec(compile(code, 'mcp', 'exec'), ns)
        if tx is not None:
            status = tx.Commit()
            if status != ns['DB'].TransactionStatus.Committed:
                raise RuntimeError(u'Revit từ chối, đã hoàn tác: ' + u'; '.join(ns['loi']))
        text = u''.join(out.parts)
        if ns.get('ket_qua') is not None:
            text += u'%s' % (ns['ket_qua'],)
        if ns['canh_bao']:
            text += u'\nCảnh báo (%d): %s' % (len(ns['canh_bao']), u'; '.join(ns['canh_bao'][:3]))
        res = {'ok': True, 'text': clip(text or u'ok')}
    except BaseException as e:  # lỗi cú pháp, exit... đều phải trả về Claude
        if tx is not None and tx.HasStarted() and not tx.HasEnded():
            tx.RollBack()
        lines = [f[1] for f in traceback.extract_tb(sys.exc_info()[2]) if f[0] == 'mcp']
        where = u' (dòng %d)' % lines[-1] if lines else u''
        res = {'ok': False, 'text': clip(u'%s: %s%s' % (type(e).__name__, e, where))}
    finally:
        sys.stdout = old
    log(label, code, res)
    return res


def log(label, code, res):
    try:
        _mkdir(BASE)
        with io.open(path('nhat_ky.txt'), 'a', encoding='utf-8') as f:
            f.write(u'--- %s %s %s\n%s\n%s\n' % (time.strftime('%Y-%m-%d %H:%M:%S'), label, u'OK' if res['ok'] else u'LỖI', code, res['text'][:300]))
    except Exception:
        pass


def saved(uiapp, name, args):
    if not name:
        lines = [u'%s: %s' % (n, describe(p)) for n, p in sorted(commands().items())]
        return {'ok': True, 'text': u'\n'.join(lines) or u'Chưa có lệnh nào.'}
    p = commands().get(name)
    if not p:
        return {'ok': False, 'text': u'Không có lệnh %s.' % name}
    return run(uiapp, read(p), args, name)


def handle(uiapp, cmd, req):
    token = read(path('token.txt')).strip()
    if not isinstance(req, dict) or not token or req.get('token') != token:
        return {'ok': False, 'text': u'Sai token hoặc cầu nối đang tắt: trong Revit bấm "Cầu nối Claude" để bật lại.'}
    if req.get('expires') and time.time() * 1000 > req['expires']:
        return {'ok': False, 'text': u'Lệnh quá hạn, không chạy.'}
    if cmd == 'lenh':
        return saved(uiapp, req.get('name'), req.get('args'))
    code = req.get('code') or u''
    if cmd == 'viec':  # lệnh tắt gói thành mã để nút "Lệnh đã lưu" chạy lại được
        v = req.get('v') or u'ds'
        code = u'import viec\nket_qua = viec.lines(globals(), %s)' % json.dumps(v, ensure_ascii=False)
    name = req.get('save_as')
    if name and not re.match(r'^[A-Za-z0-9_-]{1,60}\Z', name):
        return {'ok': False, 'text': u'Tên lệnh chỉ gồm chữ không dấu, số, _ và -.'}
    res = run(uiapp, code, {}, name or cmd)
    if res['ok'] and name:
        desc = req.get('desc') or (req.get('v') or u'').strip().split(u'\n')[0]
        save(name, desc, code)
        res['text'] += u'\nĐã lưu lệnh: ' + name
    return res
