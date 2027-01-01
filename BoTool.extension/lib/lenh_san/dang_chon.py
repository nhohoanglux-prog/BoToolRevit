# Vật đang chọn (id, loại, type, cao độ, kích thước mm): dùng khi nói "cái này, cột kia"
name = DB.Element.Name.__get__
ids = list(uidoc.Selection.GetElementIds())
print(u'Đang chọn %d vật' % len(ids))
for i in ids[:30]:
    e = doc.GetElement(i)
    t = doc.GetElement(e.GetTypeId())
    lv = doc.GetElement(e.LevelId)
    b = e.get_BoundingBox(None)
    size = u'x'.join(str(int(round((getattr(b.Max, a) - getattr(b.Min, a)) * 304.8))) for a in 'XYZ') if b else u'?'
    mid = u','.join(str(int(round((getattr(b.Max, a) + getattr(b.Min, a)) * 152.4))) for a in 'XYZ') if b else u'?'
    print(u'id=%s %s | %s | %s | size=%s tam=%s' % (eid(i), e.Category.Name if e.Category else u'', name(t) if t else u'', lv.Name if lv else u'-', size, mid))
