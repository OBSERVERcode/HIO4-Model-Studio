from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'HIO4 Studio/kernel'))
from hio4_catalog_rules import merge_families,chronology
from hio4_designation import normalize_labels
from hio4_tier_plan import project_plan

def fixture(host='utt'):
    s=dict(project=dict(model_import=dict(host_kind=host)),families=[],models=[],deployments=[],
           icons=[],routes=[dict(route_uid='r',archetype='modern_tank_chassis')])
    for i,(name,year) in enumerate([('X-20',1970),('X20',1965),('X20A2',1980),('X-3',1965)]):
        uid=str(i)
        common=dict(family_uid=uid,name_en=name,first_service_year=year,route_uid='r',reality_role='test')
        s['families'].append(dict(common,country_uid='country'))
        s['models'].append(dict(common,model_uid=uid,recipient_tag='USA',is_base=True,preferred_default=True,enabled=True))
        s['deployments'].append(dict(model_uid=uid,game_tag='USA'))
        s['icons'].append(dict(family_uid=uid,model_uid=uid))
    return normalize_labels(s)

for host in ('utt','vanilla'):
    s=fixture(host)
    assert merge_families(s)=={'0':'1'}
    assert not merge_families(s)
    assert s['icons'][0]['family_uid']=='1' and len(s['models'])==4
    f,m=chronology(s)
    assert [r['model_uid'] for r in sorted(s['models'],key=m)]==['3','1','0','2']
    if host=='utt':
        key=('0','USA','modern_tank_chassis')
        assert project_plan(s)[key]['year']==1970
        s['models'][0]['tech_choices']={}
        assert project_plan(s)[key]['year']==1965
for field in ('country_uid','series_name','series_family_label'):
    s=fixture()
    s['families'][0][field]='other'
    assert not merge_families(s)
s=fixture()
s['models'][0]['reality_role']='other'
assert not merge_families(s)
s=fixture()
s['models'][0].update(first_service_year=1989,preferred_default=False)
s['models'][1].update(first_service_year=1985)
s['models'][2].update(first_service_year=1965)
assert project_plan(s)['0','USA','modern_tank_chassis']['year']==1990
print('Catalog grouping, identity boundaries, chronology, overrides and gap filling OK')
