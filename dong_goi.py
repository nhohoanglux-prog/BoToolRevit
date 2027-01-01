#!/usr/bin/env python3
"""Tạo capnhat.json và BoToolRevit.zip. Chạy:  python3 dong_goi.py [đường_dẫn_zip]"""
import json, os, re, sys, zipfile
ROOT = os.path.dirname(os.path.abspath(__file__))
EXT = os.path.join(ROOT, 'BoTool.extension')
bang = open(os.path.join(EXT, 'lib', 'bang.py'), encoding='utf-8').read()
version = re.search(r"PANEL_VERSION = u'([^']+)'", bang).group(1)
date = re.search(r"PANEL_DATE = u'([^']+)'", bang).group(1)
m = re.search(r'^- v%s: (.+)$' % re.escape(version), open(os.path.join(ROOT, 'CHANGELOG.md'), encoding='utf-8').read(), re.M)
assert m, 'CHANGELOG.md thiếu dòng "- v%s: ..."' % version
files = sorted(os.path.relpath(os.path.join(d, f), EXT).replace(os.sep, '/')
               for d, _, fs in os.walk(EXT) for f in fs if '__pycache__' not in d and not f.endswith('.pyc'))
json.dump({'version': version, 'date': date, 'notes': m.group(1), 'files': files},
          open(os.path.join(ROOT, 'capnhat.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
out = sys.argv[1] if len(sys.argv) > 1 else '/mnt/project-files/revit-bo-tool/BoToolRevit.zip'
with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
    z.write(os.path.join(ROOT, 'HuongDan.txt'), 'HuongDan.txt')
    z.write(os.path.join(ROOT, 'CaiDat.bat'), 'CaiDat.bat')
    for f in files:
        z.write(os.path.join(EXT, f), 'BoTool.extension/' + f)
print(out, version, len(files), 'file')
