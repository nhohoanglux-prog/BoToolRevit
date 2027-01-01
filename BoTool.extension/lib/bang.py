# -*- coding: utf-8 -*-
"""Phần thuần của bảng tool (không cần Revit): đọc tool, tìm không dấu, so phiên bản."""
import io
import os
import re
import unicodedata

PANEL_VERSION = u'1.2.0'
PANEL_DATE = u'2027-01-02'
LIB = os.path.dirname(os.path.abspath(__file__))
EXT = os.path.dirname(LIB)
TOOLS = os.path.join(LIB, 'tools')
GROUPS = [u'Đặt tên', u'Thống kê', u'Xuất file', u'Dàn trang', u'View', u'Kiểm tra', u'Claude']


def header(path):
    with io.open(path, 'rb') as f:  # IronPython giải mã theo khúc thì vỡ chữ có dấu
        text = f.read().decode('utf-8-sig')

    def get(key):
        m = re.search(u'^# @' + key + u':[ \t]*(.*)$', text, re.M)
        return m.group(1).strip() if m else u''

    h = dict((k, get(k)) for k in ('name', 'group', 'desc', 'version', 'date', 'keywords'))
    h['id'] = os.path.splitext(os.path.basename(path))[0]
    h['path'] = path
    return h


def tools():
    out = [header(os.path.join(TOOLS, f)) for f in os.listdir(TOOLS) if f.endswith('.py') and not f.startswith('_')]
    return sorted(out, key=lambda h: (GROUPS.index(h['group']) if h['group'] in GROUPS else len(GROUPS), h['name']))


def plain(s):
    s = unicodedata.normalize('NFD', u'%s' % s).replace(u'đ', u'd').replace(u'Đ', u'D')
    return u''.join(c for c in s if unicodedata.category(c) != 'Mn').lower()


def match(tool, query):
    hay = plain(u' '.join(tool[k] for k in ('name', 'group', 'desc', 'keywords')))
    return all(w in hay for w in plain(query).split())


def newer(a, b):
    def key(v):
        return [int(x) for x in re.findall(r'\d+', v or u'0')]
    return key(a) > key(b)


def reading_order(items, tol):
    """items = [(x, y, vật)]: theo hàng từ trên xuống (y lớn trước), trong hàng trái sang phải."""
    rows = []
    for it in sorted(items, key=lambda i: -i[1]):
        if rows and rows[-1][0] - it[1] <= tol:
            rows[-1][1].append(it)
        else:
            rows.append((it[1], [it]))
    return [i[2] for _, row in rows for i in sorted(row, key=lambda i: i[0])]
