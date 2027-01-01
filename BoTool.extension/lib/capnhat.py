# -*- coding: utf-8 -*-
"""Nút Cập nhật: đọc capnhat.json trên GitHub, tải hết rồi mới ghi. Không xoá file nào."""
import io
import json
import os

import bang

REPO = 'nhohoanglux-prog/BoToolRevit'


def _get(url):
    from System.Net import WebClient, ServicePointManager, SecurityProtocolType
    ServicePointManager.SecurityProtocol = SecurityProtocolType.Tls12
    c = WebClient()
    c.Headers.Add('User-Agent', 'BoToolRevit')
    return c.DownloadData(url)


def _text(url):
    return bytes(bytearray(_get(url))).decode('utf-8-sig')


def check():
    """Trả (ref, thông tin) nếu có bản mới, không thì None."""
    try:
        ref = json.loads(_text('https://api.github.com/repos/%s/commits/main' % REPO))['sha']
    except Exception:
        ref = 'main'
    info = json.loads(_text('https://raw.githubusercontent.com/%s/%s/capnhat.json' % (REPO, ref)))
    return (ref, info) if bang.newer(info['version'], bang.PANEL_VERSION) else None


def apply(ref, info):
    root = os.path.abspath(bang.EXT)
    got = []
    for f in info['files']:
        target = os.path.abspath(os.path.join(root, f))
        if not target.startswith(root + os.sep):
            raise ValueError(u'đường dẫn lạ: ' + f)
        data = _get('https://raw.githubusercontent.com/%s/%s/BoTool.extension/%s' % (REPO, ref, f))
        got.append((target, bytearray(data)))
    for target, data in got:  # tải đủ mới ghi
        if not os.path.isdir(os.path.dirname(target)):
            os.makedirs(os.path.dirname(target))
        with io.open(target, 'wb') as out:
            out.write(bytes(data))
