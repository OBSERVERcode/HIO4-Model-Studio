import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'HIO4 Studio/kernel'))
from hio4_designation import spelling,series,normalize_labels
assert {series(x) for x in ('E-75 Standardpanzer','E75 Standardpanzer Woodland','E‑75','E 75')}=={'E-75'}
assert {spelling(x) for x in ('F-16C','F16C','F 16C','F‑16C')}=={'F-16C'}
for x in ('M113A3','M1A2','Luchs A2','F-16A Block 15'):
    assert spelling(x)==x
for host in ('utt','vanilla'):
    state=dict(project={'host_kind':host},families=[],models=[dict(name_en='F16C',series_name='F16',series_family_label='F16C',source_entity='F16C_entity')])
    normalize_labels(state)
    m=state['models'][0]
    assert (m['series_name'],m['series_family_label'],m['source_entity'])==('F-16','F-16C','F16C_entity')
print('IV/V spelling OK')

from hio4_designation import designation_first
from hio4_variant_names import sync_variant_names
assert designation_first('荆棘林 MIM-72','MIM-72 Chaparral')=='MIM-72 荆棘林'
assert designation_first('百夫长 Mk5','Centurion Mk5')=='百夫长 Mk5'
base=dict(family_uid='x',is_base=True,name_zh=designation_first('埃勃拉姆斯 M1A2','M1A2 Abrams'),name_en='M1A2 Abrams')
member=dict(family_uid='x',variant_suffix='SEP3 TUSK')
sync_variant_names(dict(families=[],models=[base,member]))
assert member['name_zh']=='M1A2 埃勃拉姆斯 SEP3 TUSK'
