# -*- coding: utf-8 -*-
"""Lệnh tắt cho Revit 2021+: mỗi dòng một việc, đơn vị mm. Cùng cú pháp với bản SketchUp."""
import math
import re

import botool_mcp

FT = 304.8


def parse(line):
    parts = line.split()
    kv, pos = {}, []
    for t in parts[1:]:
        if u'=' in t:
            k, v = t.split(u'=', 1)
            kv[k] = v
        else:
            pos.append(t)
    return parts[0], kv, pos


def fill(text, args):
    def one(m):
        v = args.get(m.group(1), m.group(2))
        if v is None:
            raise ValueError(u'thiếu tham số ' + m.group(1))
        return u'%s' % v
    return re.sub(r'\{(\w+)(?::([^}]*))?\}', one, text)


def pt(s, z=0.0):
    a = [float(v) for v in s.split(u',')]
    if len(a) < 2:
        raise ValueError(u'điểm sai: ' + s)
    return (a[0], a[1], a[2] if len(a) > 2 else z)


def size(s):
    return [float(v) for v in s.split(u'x')]


class Revit(object):
    def __init__(self, ns):
        self.ns, self.doc, self.DB = ns, ns['doc'], ns['DB']
        self.made = []

    def xyz(self, p):
        return self.DB.XYZ(p[0] / FT, p[1] / FT, p[2] / FT)

    def name(self, e):
        return self.DB.Element.Name.__get__(e)

    def level(self, z):
        """Cao độ cao nhất không vượt z (mm) và phần lệch so với nó."""
        ls = sorted(self.DB.FilteredElementCollector(self.doc).OfClass(self.DB.Level), key=lambda l: l.Elevation)
        if not ls:
            raise ValueError(u'file chưa có Level')
        under = [l for l in ls if l.Elevation * FT <= z + 1]
        lv = under[-1] if under else ls[0]
        return lv, z / FT - lv.Elevation

    def by_thickness(self, cls, width_of, t):
        """Type có sẵn đúng bề dày; không có thì nhân bản và đặt một lớp dày t."""
        types = list(self.DB.FilteredElementCollector(self.doc).OfClass(cls))
        basic = [x for x in types if width_of(x) is not None]
        for x in basic:
            if abs(width_of(x) * FT - t) < 0.5:
                return x
        if not basic:
            raise ValueError(u'không có type để nhân bản')
        new = basic[0].Duplicate(u'MCP %d' % round(t))
        cs = new.GetCompoundStructure()
        layers = cs.GetLayers()
        while cs.LayerCount > 1:
            cs.DeleteLayer(cs.LayerCount - 1)
        cs.SetLayerWidth(0, t / FT)
        new.SetCompoundStructure(cs)
        return new

    def wall_type(self, t):
        return self.by_thickness(self.DB.WallType, lambda x: x.Width if x.Kind == self.DB.WallKind.Basic else None, t)

    def floor_type(self, t):
        def width(x):
            cs = x.GetCompoundStructure()
            return cs.GetWidth() if cs else None
        return self.by_thickness(self.DB.FloorType, width, t)

    def symbol(self, category, c):
        """Type cột/dầm đúng tiết diện (tên 'MCP 200x200'), thử đặt b, h của họ đang nạp."""
        cat = getattr(self.DB.BuiltInCategory, category)
        types = list(self.DB.FilteredElementCollector(self.doc).OfClass(self.DB.FamilySymbol).OfCategory(cat))
        if not types:
            raise ValueError(u'chưa nạp family %s: Insert > Load Family' % category[4:])
        want = u'MCP %s' % u'x'.join(u'%d' % round(v) for v in c)
        for t in types:
            if self.name(t) == want:
                break
        else:
            t = types[0].Duplicate(want)
            done = 0
            for names, v in ((('b', 'Width'), c[0]), (('h', 'Depth'), c[-1])):
                for n in names:
                    p = t.LookupParameter(n)
                    if p and not p.IsReadOnly:
                        p.Set(v / FT)
                        done += 1
                        break
            if done < 2:
                self.ns['canh_bao'].append(u'family %s không có b/h: tiết diện giữ theo type gốc' % self.name(types[0]))
        if not t.IsActive:
            t.Activate()
        return t

    def add(self, e):
        self.made.append(e.Id)
        return e

    def loop(self, pts):
        out = self.DB.CurveLoop()
        for i, p in enumerate(pts):
            out.Append(self.DB.Line.CreateBound(self.xyz(p), self.xyz(pts[(i + 1) % len(pts)])))
        return out

    def ids(self, token):
        if token == u'sel':
            found = list(self.ns['uidoc'].Selection.GetElementIds())
            if not found:
                raise ValueError(u'chưa chọn vật nào')
            return found
        found = [self.DB.ElementId(int(t.lstrip(u'#'))) for t in token.split(u',')]
        for i in found:
            if self.doc.GetElement(i) is None:
                raise ValueError(u'không có vật #%s' % self.ns['eid'](i))
        return found

    def idlist(self, ids):
        from System.Collections.Generic import List
        out = List[self.DB.ElementId]()
        for i in ids:
            out.Add(i)
        return out

    def step(self, line, out):
        verb, kv, pos = parse(line)
        z = float(kv.get(u'z', 0))
        DB, doc = self.DB, self.doc
        if verb == u'tuong':
            pts = [pt(s, z) for s in pos]
            if len(pts) < 2:
                raise ValueError(u'tuong cần ít nhất 2 điểm')
            kind = self.wall_type(float(kv.get(u'day', 200)))
            lv, off = self.level(pts[0][2])
            for a, b in zip(pts, pts[1:]):
                flat = self.DB.Line.CreateBound(self.xyz((a[0], a[1], lv.Elevation * FT)), self.xyz((b[0], b[1], lv.Elevation * FT)))
                self.add(DB.Wall.Create(doc, flat, kind.Id, lv.Id, float(kv.get(u'cao', 3000)) / FT, off, False, False))
        elif verb in (u'cot', u'dam'):
            column = verb == u'cot'
            sym = self.symbol('OST_Columns' if column else 'OST_StructuralFraming', size(kv.get(u'c', u'200x200' if column else u'200x400')))
            if column:
                for p in [pt(s, z) for s in pos]:
                    lv, off = self.level(p[2])
                    e = self.add(doc.Create.NewFamilyInstance(self.xyz(p), sym, lv, DB.Structure.StructuralType.NonStructural))
                    top, base = e.get_Parameter(DB.BuiltInParameter.FAMILY_TOP_LEVEL_PARAM), e.get_Parameter(DB.BuiltInParameter.FAMILY_BASE_LEVEL_OFFSET_PARAM)
                    if top and base:
                        base.Set(off)
                        top.Set(lv.Id)
                        e.get_Parameter(DB.BuiltInParameter.FAMILY_TOP_LEVEL_OFFSET_PARAM).Set(off + float(kv.get(u'cao', 3000)) / FT)
            else:
                pts = [pt(s, z) for s in pos]
                for a, b in zip(pts, pts[1:]):
                    lv = self.level(a[2])[0]
                    self.add(doc.Create.NewFamilyInstance(DB.Line.CreateBound(self.xyz(a), self.xyz(b)), sym, lv, DB.Structure.StructuralType.Beam))
        elif verb == u'san':
            pts = [pt(s, z) for s in pos]
            kind = self.floor_type(float(kv.get(u'day', 150)))
            lv, off = self.level(pts[0][2])
            if hasattr(DB.Floor, 'Create'):  # Revit 2022+
                from System.Collections.Generic import List
                loops = List[DB.CurveLoop]()
                loops.Add(self.loop(pts))
                e = self.add(DB.Floor.Create(doc, loops, kind.Id, lv.Id))
            else:  # Revit 2021
                arr = DB.CurveArray()
                for c in self.loop(pts):
                    arr.Append(c)
                e = self.add(doc.Create.NewFloor(arr, kind, lv, False))
            e.get_Parameter(DB.BuiltInParameter.FLOOR_HEIGHTABOVELEVEL_PARAM).Set(off)
        elif verb == u'lo':  # lo #id vị_trí rộng cao [be=900]
            at, w, h, sill = float(pos[1]), float(pos[2]), float(pos[3]), float(kv.get(u'be', 0))
            for i in self.ids(pos[0]):
                wall = doc.GetElement(i)
                line_ = wall.Location.Curve
                a, d = line_.GetEndPoint(0), line_.Direction
                base = wall.get_BoundingBox(None).Min.Z
                p1 = DB.XYZ(a.X + d.X * at / FT, a.Y + d.Y * at / FT, base + sill / FT)
                p2 = DB.XYZ(a.X + d.X * (at + w) / FT, a.Y + d.Y * (at + w) / FT, base + (sill + h) / FT)
                doc.Create.NewOpening(wall, p1, p2)
        elif verb in (u'doi', u'chep'):
            x, y, dz = pt(pos[1])
            ids = self.idlist(self.ids(pos[0]))
            if verb == u'doi':
                DB.ElementTransformUtils.MoveElements(doc, ids, self.xyz((x, y, dz)))
            else:
                for k in range(1, int(kv.get(u'n', 1)) + 1):
                    self.made.extend(DB.ElementTransformUtils.CopyElements(doc, ids, self.xyz((x * k, y * k, dz * k))))
        elif verb == u'xoay':
            for i in self.ids(pos[0]):
                b = doc.GetElement(i).get_BoundingBox(None)
                c = DB.XYZ((b.Min.X + b.Max.X) / 2, (b.Min.Y + b.Max.Y) / 2, b.Min.Z)
                axis = DB.Line.CreateBound(c, DB.XYZ(c.X, c.Y, c.Z + 1))
                DB.ElementTransformUtils.RotateElement(doc, i, axis, math.radians(float(pos[1])))
        elif verb == u'co':
            for i in self.ids(pos[0]):
                self.resize(doc.GetElement(i), kv)
        elif verb == u'xoa':
            doc.Delete(self.idlist(self.ids(pos[0])))
        elif verb in (u'tom', u'chon'):
            self.run_saved(u'tom_tat' if verb == u'tom' else u'dang_chon', {})
        elif verb == u'ds':
            out.append(u'\n'.join(u'@%s: %s' % (n, botool_mcp.describe(p)) for n, p in sorted(botool_mcp.commands().items())))
        elif verb.startswith(u'@'):
            out.append(self.run_saved(verb[1:], kv))
        else:
            raise ValueError(u'không hiểu lệnh ' + verb)

    def resize(self, e, kv):
        DB = self.DB
        if isinstance(e, DB.Wall):
            if u'day' in kv:
                e.WallType = self.wall_type(float(kv[u'day']))
            if u'cao' in kv:
                e.get_Parameter(DB.BuiltInParameter.WALL_USER_HEIGHT_PARAM).Set(float(kv[u'cao']) / FT)
            return
        c = kv.get(u'c') or kv.get(u'size')
        if c and hasattr(e, 'Symbol'):
            cat = 'OST_StructuralFraming' if e.Category.Id == DB.ElementId(DB.BuiltInCategory.OST_StructuralFraming) else 'OST_Columns'
            e.Symbol = self.symbol(cat, size(c)[:2])
            return
        raise ValueError(u'co chỉ đổi được tường, cột, dầm')

    def run_saved(self, name, args):
        path = botool_mcp.commands().get(name)
        if not path:
            raise ValueError(u'không có lệnh ' + name)
        ns = dict(self.ns)
        ns['args'], ns['ket_qua'] = args, None
        exec(compile(botool_mcp.read(path), 'mcp', 'exec'), ns)
        return u'' if ns.get('ket_qua') is None else u'%s' % (ns['ket_qua'],)


def lines(ns, text):
    r, out = Revit(ns), []
    rows = [l.strip() for l in fill(text, ns.get('args') or {}).splitlines()]
    for n, line in enumerate([l for l in rows if l and not l.startswith(u'#')]):
        try:
            r.step(line, out)
        except Exception as e:
            raise ValueError(u'dòng %d (%s): %s' % (n + 1, line, e))
    if r.made:
        out.append(u'ok ' + u' '.join(u'#%s' % ns['eid'](i) for i in r.made))
    return u'\n'.join(x for x in out if x) or None
