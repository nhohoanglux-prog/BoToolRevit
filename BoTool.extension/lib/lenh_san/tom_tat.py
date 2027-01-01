# Tóm tắt mô hình: cao độ, số lượng theo loại, tên type (thay cho chụp màn hình)
name = DB.Element.Name.__get__
levels = sorted(DB.FilteredElementCollector(doc).OfClass(DB.Level), key=lambda l: l.Elevation)
print(u'Cao độ: ' + u', '.join(u'%s=%d' % (l.Name, round(l.Elevation * 304.8)) for l in levels))
for cat in ('Grids', 'Walls', 'Columns', 'StructuralColumns', 'StructuralFraming', 'Floors', 'Roofs', 'Doors', 'Windows', 'Stairs', 'Rooms'):
    bic = getattr(DB.BuiltInCategory, 'OST_' + cat)
    items = list(DB.FilteredElementCollector(doc).OfCategory(bic).WhereElementIsNotElementType())
    types = [name(t) for t in DB.FilteredElementCollector(doc).OfCategory(bic).WhereElementIsElementType()]
    if items or cat in ('Walls', 'Columns', 'Floors'):
        print(u'%s: %d | type: %s' % (cat, len(items), u', '.join(types[:8])))
