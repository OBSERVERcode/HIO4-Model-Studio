"""Defaults and sprite bindings, without a game install or mod output."""
import json,sys,tempfile
from pathlib import Path
src=Path(__file__).resolve().parents[1]/'HIO4 Studio'
sys.path.insert(0,str(src/'kernel'))
from hio4_defaults import preview
from hio4_utt_routes import production_defaults
from hio4_chassis_icons import emit_sprite_defaults

state=json.loads((src/'samples/utt.json').read_text('utf8'))
d=preview(state)
for index,icon in [(7,'usa_m1_abrams_icon.dds'),(9,'usa_m1a2_abrams_icon.dds')]:
    key='modern_tank_chassis_'+str(index)
    assert d[key]['level']==90000+index
    usa,=[r for r in d[key]['targets'] if r['tag']=='USA']
    assert usa['icon'].endswith('/'+icon)
    assert usa['gfx']=='GFX_USA_'+key+'_medium'
default=dict(t='USA',h=key,explicit=False,production='gfx/base.dds')
manual=dict(default,explicit=True,production='gfx/selected.dds')
bindings=production_defaults([manual,default])
assert bindings[usa['gfx']]=='gfx/selected.dds'
with tempfile.TemporaryDirectory() as temp:
    f=Path(temp)/'sample.gfx'
    text='spriteTypes = { spriteType = { name = "'+usa['gfx']+'" texturefile = "gfx/old.dds" } spriteType = { name = "GFX_USA_main_battle_tank_chassis_9_medium" texturefile = "gfx/tech.dds" } }'
    f.write_text(text,'utf-8-sig')
    results={}
    emit_sprite_defaults(bindings,[(f.name,f)],'check',results.__setitem__)
    assert results[f.name].decode('utf-8-sig')==text.replace('old.dds','selected.dds')
    assert f.read_text('utf-8-sig')==text
    emit_sprite_defaults(bindings,[],'check',results.__setitem__)
    assert b'gfx/selected.dds' in results['interface/check_chassis_default_icons.gfx']
print('Default tiers, production overrides, separate technology key and missing sprite fallback OK')


from hio4_tier_plan import project_plan
p=project_plan(state)
us=[m for m in state['models'] if m['recipient_tag']=='USA' and m['enabled']]
for i,yr in enumerate([1980,1985,1990],7):
    h='modern_tank_chassis_'+str(i)
    model,=[m for m in us if 'Abrams' in m['name_en'] and m['first_service_year']==yr]
    assert model['is_base'] and model['preferred_default']
    pick=p[model['model_uid'],'USA','modern_tank_chassis']
    assert (pick['equipment'],pick['year'])==(h,yr)
role='small_plane_airframe'
jets=[m for m in us if m['name_en'].replace('F16','F-16').startswith('F-16')]
assert len(jets)==4 and len({m['family_uid'] for m in jets})==2
for m in jets:
    assert m['is_base']==m['preferred_default']
    assert p[m['model_uid'],'USA',role]['year']==(1990 if '16C' in m['name_en'] else 1980)
base=next(m for m in jets if m['is_base'] and '16C' in m['name_en'])
base['first_service_year']=1987
assert project_plan(state)[base['model_uid'],'USA',role]['year']==1990
record=base.pop('registration_record')
assert project_plan(state)[base['model_uid'],'USA',role]['year']==1980
base['registration_record']=record
base['tech_choices']={'utt':{role:'modern_small_airframe_5/small_plane_airframe_9'}}
assert {project_plan(state)[m['model_uid'],'USA',role]['year'] for m in jets if m['family_uid']==base['family_uid']}=={1970}
