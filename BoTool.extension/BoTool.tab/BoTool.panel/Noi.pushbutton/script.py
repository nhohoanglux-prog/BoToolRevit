# -*- coding: utf-8 -*-
"""Nói với Revit: nói hoặc gõ, Gemini viết mã, bấm Chạy mới làm. Lỗi thì tự nhờ sửa."""
__title__ = u'Nói'

import ctypes
import json
import os

import clr
from pyrevit import forms
from System import Array, Byte, Convert, Environment, TimeSpan, Uri
from System.Diagnostics import Process
from System.IO import File, MemoryStream, Path
from System.Net import ServicePointManager, SecurityProtocolType, WebClient
from System.Text import Encoding
from System.Windows import Clipboard, Visibility
from System.Windows.Input import Key, Keyboard, ModifierKeys
from System.Windows.Media import FontFamily, ScaleTransform
from System.Windows.Media.Animation import DoubleAnimation, RepeatBehavior
from System.Windows.Media.Imaging import BitmapFrame, JpegBitmapEncoder

try:
    clr.AddReference('System.Security')
except Exception:
    clr.AddReference('System.Security.Cryptography.ProtectedData')
from System.Security.Cryptography import DataProtectionScope, ProtectedData

import bang
import botool_mcp
import capnhat
import chat_core

reload(bang)  # noqa: F821  sửa file xong là có hiệu lực ngay
reload(botool_mcp)  # noqa: F821
reload(chat_core)  # noqa: F821
reload(capnhat)  # noqa: F821

APPDATA = Environment.GetEnvironmentVariable('APPDATA') or u''
KEY_DIR = Path.Combine(APPDATA, 'BoTool', 'khoa')  # chỗ khóa chung của các bộ tool, mã hóa theo tài khoản Windows
CAD_KEY = Path.Combine(APPDATA, 'BoToolCAD', 'gemini-khoa.txt')  # khóa đã dán ở tab Chat của AutoCAD


def unlock(data, encoding):
    return encoding.GetString(ProtectedData.Unprotect(data, None, DataProtectionScope.CurrentUser))


def load_key(pid):
    """(khóa, nguồn) hoặc (None, None)."""
    places = [(Path.Combine(KEY_DIR, pid + '.txt'), u'đã lưu')]
    if pid == 'gemini':
        places.append((CAD_KEY, u'lấy từ AutoCAD'))
    for path, source in places:
        if File.Exists(path):
            try:  # cùng định dạng ConvertFrom-SecureString của PowerShell: hex, UTF-16
                text = File.ReadAllText(path).strip()
                raw = Array[Byte]([int(text[i:i + 2], 16) for i in range(0, len(text), 2)])
                return unlock(raw, Encoding.Unicode), source
            except Exception:
                pass
    old = botool_mcp.path('gemini-khoa.bin')  # bản 1.2.x
    if pid == 'gemini' and File.Exists(old):
        return unlock(File.ReadAllBytes(old), Encoding.UTF8), u'đã lưu'
    return None, None


def keys():
    found = [(p['id'], load_key(p['id'])[0]) for p in chat_core.PROVIDERS]
    return dict((pid, key) for pid, key in found if key)


def store_key(pid, key):
    if not os.path.isdir(KEY_DIR):
        os.makedirs(KEY_DIR)
    data = ProtectedData.Protect(Encoding.Unicode.GetBytes(key), None, DataProtectionScope.CurrentUser)
    File.WriteAllText(Path.Combine(KEY_DIR, pid + '.txt'), ''.join('%02x' % b for b in data))


def mci(command):
    err = ctypes.windll.winmm.mciSendStringW(u'%s' % command, None, 0, 0)
    if err:
        raise IOError(u'Mic lỗi (%s). Kiểm tra micro và quyền micro trong Windows.' % err)


def to_jpeg64(source):
    enc = JpegBitmapEncoder()
    enc.Frames.Add(BitmapFrame.Create(source))
    ms = MemoryStream()
    enc.Save(ms)
    return Convert.ToBase64String(ms.ToArray())


class Noi(forms.WPFWindow):
    def __init__(self):
        forms.WPFWindow.__init__(self, 'noi.xaml')
        serif = FontFamily(Uri(bang.LIB + os.sep), u'./#Playfair Display')
        self.title.FontFamily = serif
        self.said.FontFamily = serif
        self.recording = False
        self.client = None
        self.image = None
        self.last = None
        self.before = u''
        self.fixes = 0
        self.Closed += self.on_closed
        for p in chat_core.PROVIDERS:
            self.provider.Items.Add(p['ten'])
        self.provider.SelectedIndex = 0
        self.show_key(not keys())

    def show_key(self, need):
        self.keypane.Visibility = Visibility.Visible if need else Visibility.Collapsed
        self.main.Visibility = Visibility.Collapsed if need else Visibility.Visible
        if need:
            rows = [(p['ten'], load_key(p['id'])[1]) for p in chat_core.PROVIDERS]
            self.keylist.Text = u'\n'.join(u'%s: %s' % (name, source or u'chưa có') for name, source in rows)

    def picked(self):
        return chat_core.PROVIDERS[self.provider.SelectedIndex]

    def on_update(self, sender, args):
        try:
            new = capnhat.check()
            if new is None:
                forms.alert(u'Đang là bản mới nhất (v%s).' % bang.PANEL_VERSION)
            elif forms.alert(u'Có bản v%s:\n%s\n\nCập nhật?' % (new[1]['version'], new[1]['notes']), yes=True, no=True):
                capnhat.apply(*new)
                self.Close()
                forms.alert(u'Đã cập nhật. Revit sẽ nạp lại pyRevit.')
                from pyrevit.loader import sessionmgr
                sessionmgr.reload_pyrevit()
        except Exception as err:
            forms.alert(u'Không cập nhật được: %s' % err)

    def on_getkey(self, sender, args):
        Process.Start(self.picked()['lay'])

    def on_savekey(self, sender, args):
        if self.key.Password.strip():
            store_key(self.picked()['id'], self.key.Password.strip())
            self.key.Clear()
            self.show_key(True)

    def on_newkey(self, sender, args):
        opening = self.keypane.Visibility != Visibility.Visible
        self.show_key(opening or not keys())

    def breathe(self, on):
        for ring, size in ((self.halo1, 1.08), (self.halo2, 1.12)):
            scale = ScaleTransform(1, 1, ring.Width / 2, ring.Height / 2)
            ring.RenderTransform = scale
            if on:
                anim = DoubleAnimation(1.0, size, TimeSpan.FromMilliseconds(800))
                anim.AutoReverse = True
                anim.RepeatBehavior = RepeatBehavior.Forever
                scale.BeginAnimation(ScaleTransform.ScaleXProperty, anim)
                scale.BeginAnimation(ScaleTransform.ScaleYProperty, anim)

    def on_mic(self, sender, args):
        if self.client:
            return
        try:
            if not self.recording:
                mci('open new type waveaudio alias btmic')
                mci('set btmic bitspersample 16 channels 1 samplespersec 16000 bytespersec 32000 alignment 2')
                mci('record btmic')
                self.recording = True
                self.mic.Content = u'Gửi'
                self.note.Text = u'Đang nghe...'
                self.breathe(True)
            else:
                self.send(self.box.Text.strip(), self.stop_mic())
        except Exception as err:
            self.stop_mic()
            self.note.Text = u'%s' % err

    def stop_mic(self):
        """Dừng thu, trả âm thanh dạng base64 (None nếu không đang thu)."""
        if not self.recording:
            return None
        self.recording = False
        self.mic.Content = u'Nói'
        self.breathe(False)
        wav = Path.Combine(Path.GetTempPath(), 'btmic.wav')
        try:
            mci('stop btmic')
            mci(u'save btmic "%s"' % wav)
        finally:
            ctypes.windll.winmm.mciSendStringW(u'close btmic', None, 0, 0)
        return Convert.ToBase64String(File.ReadAllBytes(wav))

    def on_closed(self, sender, args):
        if self.recording:
            ctypes.windll.winmm.mciSendStringW(u'close btmic', None, 0, 0)
        if self.client:
            self.client.CancelAsync()

    def on_text(self, sender, args):
        self.hint.Visibility = Visibility.Collapsed if self.box.Text else Visibility.Visible

    def on_key(self, sender, args):
        if args.Key == Key.Return and Keyboard.Modifiers != ModifierKeys.Shift:
            args.Handled = True
            text = self.box.Text.strip()
            if not self.client and (text or self.image or self.recording):
                self.send(text, self.stop_mic())
        elif args.Key == Key.V and Keyboard.Modifiers == ModifierKeys.Control and Clipboard.ContainsImage():
            args.Handled = True
            self.on_paste(sender, args)

    def on_paste(self, sender, args):
        if not Clipboard.ContainsImage():
            self.note.Text = u'Chưa có ảnh trong bộ nhớ tạm.'
            return
        self.image = to_jpeg64(Clipboard.GetImage())
        self.note.Text = u'Đã kèm ảnh dán. Nói hoặc gõ rồi gửi.'

    def on_view(self, sender, args):
        try:
            from Autodesk.Revit import DB
            folder = Path.Combine(Path.GetTempPath(), 'botool_view_' + Path.GetRandomFileName())
            os.makedirs(folder)
            opt = DB.ImageExportOptions()
            opt.ExportRange = DB.ExportRange.VisibleRegionOfCurrentView
            opt.FilePath = Path.Combine(folder, 'view')
            opt.HLRandWFViewsFileType = DB.ImageFileType.JPEGMedium
            opt.ShadowViewsFileType = DB.ImageFileType.JPEGMedium
            opt.ZoomType = DB.ZoomFitType.FitToPage
            opt.PixelSize = 1600
            __revit__.ActiveUIDocument.Document.ExportImage(opt)  # noqa: F821
            self.image = Convert.ToBase64String(File.ReadAllBytes(os.path.join(folder, os.listdir(folder)[0])))
            self.note.Text = u'Đã kèm ảnh view đang mở.'
        except Exception as err:
            self.note.Text = u'Không chụp được view này: %s' % err

    def send(self, text, wav):
        self.keys = keys()
        self.steps = chat_core.chain(self.keys)
        if not self.steps:
            self.show_key(True)
            return
        self.said.Text = u'“%s”' % text if text else u''
        self.text, self.wav, self.img = text, wav, self.image
        self.sent = text or (u'(giọng nói)' if wav else u'(ảnh)')
        self.image = None
        self.box.Clear()
        self.drop()
        self.answer.Text = u'Đang nghĩ...'
        self.call()

    def call(self):
        p, model = self.steps[0]
        key = self.keys[p['id']]
        ServicePointManager.SecurityProtocol = SecurityProtocolType.Tls12
        self.client = WebClient()
        self.client.Headers['User-Agent'] = 'BoToolRevit'
        self.client.UploadDataCompleted += self.on_reply
        self.listening = bool(p['kieu'] == 'openai' and self.wav)
        if self.listening:  # đổi giọng nói ra chữ trước
            boundary = 'botool' + Path.GetRandomFileName().replace('.', '')
            head, tail = chat_core.hearing(p, boundary)
            ms = MemoryStream()
            for piece in (Encoding.UTF8.GetBytes(head), Convert.FromBase64String(self.wav), Encoding.UTF8.GetBytes(tail)):
                ms.Write(piece, 0, piece.Length)
            url, data = p['url'] + 'audio/transcriptions', ms.ToArray()
            self.client.Headers['Content-Type'] = 'multipart/form-data; boundary=' + boundary
            self.client.Headers['Authorization'] = 'Bearer ' + key
        else:
            url, header, prefix, body = chat_core.request(p, model, self.text, self.wav, self.img, self.before)
            data = Encoding.UTF8.GetBytes(body)
            self.client.Headers['Content-Type'] = 'application/json; charset=utf-8'
            self.client.Headers[header] = prefix + key
        self.client.UploadDataAsync(Uri(url), 'POST', data)

    def on_reply(self, sender, e):
        self.client = None
        if e.Cancelled:
            return
        p = self.steps[0][0]
        try:
            if e.Error:
                response = getattr(e.Error, 'Response', None)
                status = int(response.StatusCode) if response else 0
                if status in (400, 401, 403):  # khóa hỏng: bỏ cả hãng này
                    self.steps = [s for s in self.steps if s[0]['id'] != p['id']]
                    why = u'%s từ chối (khóa sai hoặc bị tắt). Bấm Khóa để dán lại.' % p['ten']
                else:
                    self.steps = self.steps[1:]
                    why = u'Hết lượt miễn phí lúc này, đợi một lát rồi gửi lại.' if status == 429 else u'Không gọi được %s: %s' % (p['ten'], e.Error.Message)
                if not self.steps or not response:
                    raise IOError(why)
                self.note.Text = u'Đang chuyển sang %s (%s)...' % (self.steps[0][0]['ten'], self.steps[0][1])
                self.call()
                return
            raw = Encoding.UTF8.GetString(e.Result)
            if self.listening:
                self.text = u' '.join(s for s in (self.text, json.loads(raw)['text'].strip()) if s)
                self.sent, self.wav = self.text, None
                self.call()
                return
            got = chat_core.reply(raw, p['kieu'])
        except Exception as err:
            self.answer.Text = u'%s' % err
            return
        self.note.Text = u''
        heard = got['nghe'] or self.sent
        self.said.Text = u'“%s”' % heard
        self.answer.Text = got['traloi']
        self.before = u'người dùng: %s | bạn: %s | mã: %s' % (heard, got['traloi'], got['ma'])
        if not got['ma'].strip():
            return
        self.last = got
        self.code.Text = got['ma']
        self.codepane.Visibility = Visibility.Visible
        bad = chat_core.blocked(got['ma'])
        if bad:
            self.note.Text = u'Mã này đụng tới tệp hoặc hệ thống nên không cho chạy: %s' % bad
            return
        self.actions.Visibility = Visibility.Visible
        self.note.Text = u'Chú ý: có lệnh xóa đối tượng (Ctrl+Z để lùi).' if chat_core.deletes(got['ma']) else u''
        if self.img and p['kieu'] == 'openai':
            self.note.Text += u' Trả lời này từ %s, không xem được ảnh.' % p['ten']

    def drop(self):
        self.last = None
        self.note.Text = u''
        self.actions.Visibility = Visibility.Collapsed
        self.codepane.Visibility = Visibility.Collapsed

    def on_drop(self, sender, args):
        self.drop()
        self.said.Text = u''
        self.answer.Text = u'Đã bỏ.'

    def on_run(self, sender, args):
        if not self.last:
            return
        code = self.last['ma']
        res = botool_mcp.run(__revit__, code, {}, u'Nói')  # noqa: F821  một bước Undo, lỗi thì tự hoàn tác
        if res['ok']:
            self.fixes = 0
            self.actions.Visibility = Visibility.Collapsed
            self.answer.Text = u'Xong. ' + (u'' if res['text'] == 'ok' else res['text'])
            self.note.Text = u'Ctrl+Z để lùi. Bấm Chụp view rồi hỏi tiếp nếu muốn kiểm tra.'
        elif self.fixes < 2:
            self.fixes += 1
            self.send(u'Mã vừa chạy bị lỗi, đã hoàn tác. Sửa lại. Lỗi: %s' % res['text'], None)
            self.said.Text = u'Lỗi, đang nhờ sửa'
        else:
            self.answer.Text = res['text']
            self.note.Text = u'Sửa 2 lần vẫn lỗi. Nói rõ hơn việc cần làm.'

    def on_save(self, sender, args):
        if not self.last:
            return
        name = chat_core.file_name(self.last['ten'])
        botool_mcp.save(name, self.last['ten'], self.last['ma'])
        self.note.Text = u'Đã lưu. Mở Bộ Tool > Claude > Lệnh đã lưu để chạy lại.'


Noi().ShowDialog()
