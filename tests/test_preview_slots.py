"""Mesh settings can omit the shape and index in a single-slot PDX mesh."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'HIO4 Studio/kernel'))
from hio4_mesh_preview import preview_overrides
from hio4_source_scan import parse


def shape(name, count):
    return dict(name=name, children=[dict(name='mesh') for _ in range(count)])


body = shape('body', 1)
anon = parse('texture_diffuse = "replacement.dds"')
named = parse('name = "body" texture_diffuse = "paint.dds"')
indexed = parse('index = 1 texture_diffuse = "trim.dds"')
assert preview_overrides([body], [anon]) == {('body', 0): anon}
assert preview_overrides([body, shape('other', 1)], [anon]) == {}
assert preview_overrides([shape('body', 2)], [anon]) == {}
assert preview_overrides([shape('body', 2)], [named, indexed]) == {
    ('body', 0): named, ('body', 1): indexed}
assert preview_overrides([body], [indexed]) == {}
try:
    preview_overrides([body], [named, anon])
except ValueError:
    pass
else:
    raise AssertionError('Conflicting slot declarations must not silently overwrite each other')
print('Mesh preview slot checks passed')
