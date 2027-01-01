# -*- coding: utf-8 -*-
"""Mở bảng Bộ Tool: tìm, xem theo nhóm, chạy tool, cập nhật."""
__title__ = u'Bộ Tool'

import imp
import os

from pyrevit import forms
from System import TimeSpan, Uri
from System.Windows import FontWeights, Thickness, Visibility, UIElement, HorizontalAlignment, TextWrapping
from System.Windows.Controls import Border, Button, DockPanel, Dock, Image, StackPanel, TextBlock
from System.Windows.Media import BrushConverter, FontFamily, TranslateTransform
from System.Windows.Media.Animation import DoubleAnimation
from System.Windows.Media.Imaging import BitmapImage, BitmapCacheOption

import bang
import capnhat

reload(bang)  # noqa: F821  file trên đĩa vừa sửa là có hiệu lực ngay, không phải mở lại Revit
reload(capnhat)  # noqa: F821

state = {'open': None, 'run': None}


def brush(c):
    return BrushConverter().ConvertFromString(c)


def text(s, size=13, color='#141414', bold=False, serif=False):
    t = TextBlock(Text=s, FontSize=size, Foreground=brush(color), TextWrapping=TextWrapping.Wrap)
    if bold:
        t.FontWeight = FontWeights.SemiBold
    if serif:
        t.FontFamily = FontFamily(Uri(bang.LIB + os.sep), u'./#Playfair Display')
    return t


def picture(path):
    if not os.path.isfile(path):
        return None
    bmp = BitmapImage()
    bmp.BeginInit()
    bmp.CacheOption = BitmapCacheOption.OnLoad  # không giữ file, để cập nhật ghi đè được
    bmp.UriSource = Uri(path)
    bmp.EndInit()
    return Image(Source=bmp, Margin=Thickness(0, 0, 0, 8))


def slide_in(element):
    shift = TranslateTransform()
    element.RenderTransform = shift
    dur = TimeSpan.FromMilliseconds(220)
    element.BeginAnimation(UIElement.OpacityProperty, DoubleAnimation(0.0, 1.0, dur))
    shift.BeginAnimation(TranslateTransform.YProperty, DoubleAnimation(-10.0, 0.0, dur))


class Bang(forms.WPFWindow):
    def __init__(self):
        forms.WPFWindow.__init__(self, 'bang.xaml')
        self.version.Text = u'  v%s · %s' % (bang.PANEL_VERSION, bang.PANEL_DATE)
        self.tools = bang.tools()
        self.title.FontFamily = FontFamily(Uri(bang.LIB + os.sep), u'./#Playfair Display')
        logo = picture(os.path.join(bang.LIB, 'anh', '_logo.png'))
        if logo:
            logo.Margin = Thickness(0)
            self.logo.Child = logo
        self.draw()
        self.search.Focus()

    def card(self, tool):
        box = StackPanel(Margin=Thickness(0, 2, 0, 14))
        img = picture(os.path.join(bang.LIB, 'anh', tool['id'] + '.png'))
        if img:
            box.Children.Add(img)
        box.Children.Add(text(tool['name'], 17, serif=True))
        box.Children.Add(text(tool['desc'], 13, '#555555'))
        foot = DockPanel(Margin=Thickness(0, 6, 0, 0))
        ver = text(u'v%s · %s' % (tool['version'], tool['date']), 11, '#AAAAAA')
        DockPanel.SetDock(ver, Dock.Right)
        foot.Children.Add(ver)
        run = Button(Content=u'Chạy', Style=self.FindResource('flat'), Foreground=brush('#111111'), FontSize=15,
                     HorizontalAlignment=HorizontalAlignment.Left, Tag=tool['id'])
        run.Click += self.on_run
        foot.Children.Add(run)
        box.Children.Add(foot)
        return box

    def draw(self):
        self.list.Children.Clear()
        query = self.search.Text
        found = [t for t in self.tools if bang.match(t, query)]
        number = 0
        for group in bang.GROUPS:
            mine = [t for t in found if t['group'] == group]
            if not mine:
                continue
            number += 1
            opened = bool(query.strip()) or state['open'] == group
            row = DockPanel()
            sign = text(u'–' if opened else u'+', 20)
            DockPanel.SetDock(sign, Dock.Right)
            row.Children.Add(sign)
            num = text(u'%02d' % number, 11, '#111111')
            num.Margin = Thickness(0, 11, 14, 0)
            row.Children.Add(num)
            row.Children.Add(text(group, 24, serif=True))
            head = Button(Content=row, Style=self.FindResource('flat'), Padding=Thickness(0, 8, 0, 8), Tag=group,
                          HorizontalContentAlignment=HorizontalAlignment.Stretch)
            head.Click += self.on_group
            line = Border(BorderBrush=brush('#222222'), BorderThickness=Thickness(0, 1, 0, 0), Child=head)
            self.list.Children.Add(line)
            if opened:
                body = StackPanel()
                for tool in mine:
                    body.Children.Add(self.card(tool))
                self.list.Children.Add(body)
                slide_in(body)
        if not number:
            self.list.Children.Add(text(u'Không có tool nào khớp.', 13, '#999999'))

    def on_group(self, sender, args):
        state['open'] = None if state['open'] == sender.Tag else sender.Tag
        self.draw()

    def on_search(self, sender, args):
        self.hint.Visibility = Visibility.Collapsed if self.search.Text else Visibility.Visible
        self.draw()

    def on_run(self, sender, args):
        state['run'] = sender.Tag
        self.Close()  # chạy sau khi đóng bảng để chọn được vật trong Revit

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


try:
    Bang().ShowDialog()
except Exception as err:  # bảng không mở được thì vẫn lấy được bản sửa
    if forms.alert(u'Bảng gặp lỗi: %s\n\nTải bản sửa mới nhất?' % err, yes=True, no=True):
        new = capnhat.check()
        if new:
            capnhat.apply(*new)
            forms.alert(u'Đã sửa. Bấm nút Bộ Tool lần nữa.')
        else:
            forms.alert(u'Chưa có bản sửa. Gửi ảnh lỗi này cho Claude.')
picked = state['run']
if picked:
    tool = [t for t in bang.tools() if t['id'] == picked][0]
    # nạp lại mỗi lần chạy nên file tool vừa cập nhật có hiệu lực ngay
    imp.load_source('botool_' + picked, tool['path'].encode('utf-8') if str is bytes else tool['path']).run(__revit__)  # noqa: F821
