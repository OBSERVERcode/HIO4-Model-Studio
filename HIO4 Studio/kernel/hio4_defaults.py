"""Project-specific chassis defaults. The role table is shared with the UTT exporter."""
import json
from collections import defaultdict
from functools import lru_cache
from hio4_import_defaults import PRIMARY_BASE, PRIMARY_COUNT
from hio4_host_profiles import SHARED,host
from hio4_tier_plan import catalog,project_plan


def high_levels(roles,managed):
    bybase=defaultdict(set)
    for h,(k,ro,sp,y,tf,te,vl) in roles.items():
     bybase[k].add(sp)
     if ro.endswith('_aa_chassis'):bybase[k].add(sp.replace('_brigade','_support'))
     if ro=='helicopter_airframe':bybase[k].add('medium_armor')
     if ro=='light_tank_chassis':bybase[k].add('infantry')
    
    allfam=defaultdict(list)
    for h,v in roles.items():
     if h==v[0]:allfam[v[1]].append(h)
    hi={};occupied=set()
    for fam in sorted(allfam,key=lambda f:(f!='modern_tank_chassis',f)):
     group=sorted(allfam[fam],key=lambda h:int(h.split('_')[-1]))
     start=PRIMARY_BASE+(len(group)<10)
     while any((sp,start+i) in occupied for i,h in enumerate(group) for sp in bybase[h]):start+=20
     for i,h in enumerate(group):
      if h not in managed:continue
      hi[h]=start+i
      occupied.update((sp,hi[h]) for sp in bybase[h])
    return hi,bybase


@lru_cache(maxsize=1)
def stock():
    return {r['name'] for r in json.loads((SHARED/'official_registry.json').read_text('utf8'))
            if r['source'].split('/')[-1] in ('tank_chassis.txt','plane_airframes.txt')
            and r['name']!='modern_tank_chassis_1'}


def production_key(tag,equipment):
    prefix='' if tag in ('default','GEN') else tag+'_'
    return f'GFX_{prefix}{equipment}_medium'


def preview(state):
    project=state['project']
    options=project.get('model_import') or {}
    kind=host(project)
    if not options.get('add_models',True) or options.get('method')=='chassis_pool' or (
            options.get('method')!='hybrid' and options.get('trigger')=='event'):
        return {}
    named=(kind=='utt' and project.get('utt_assignment_version')==2
           and options.get('method')=='auxiliary' and options.get('trigger')=='technology'
           and all(options.get(k) for k in ('add_icons','shield_host','shield_icons','shield_shared'))
           and not any(options.get(k) for k in ('shield_game_models','shield_game_icons','debug_names','blank_designer','joint_medium_mask')))
    table=catalog(kind)
    if named:
        table=json.loads((SHARED/'utt_positions.json').read_text('utf8'))
    roles={}
    indices={}
    for role,info in table.items():
        tiers=info.get('tiers',[])
        for i,t in enumerate(tiers):
            h=t['equipment']
            roles[h]=(t['base'],role,info['sprite'],t['year'],t['tech_file'],t['technology'],t['level'])
            if len(tiers)<=PRIMARY_COUNT:
                indices[h]=PRIMARY_BASE+i+int(len(tiers)<10)
    models={m['model_uid']:m for m in state['models']}
    routes={r['route_uid']:r.get('archetype') for r in state['routes']}
    icons=defaultdict(list)
    for icon in state['icons']:
        if icon.get('enabled',True) and icon.get('auto_binding') and options.get('add_icons',True):
            icons[icon.get('model_uid'),icon.get('archetype')].append(icon)
    rows=defaultdict(list)
    managed=set()
    schedule=project_plan(state)
    explicit={}
    for (uid,tag,role),pick in schedule.items():
        for icon in icons[uid,role]:
            if icon.get('default_for_chassis'):
                explicit[tag,pick.get('equipment')]=icon
    for (uid,tag,role),pick in schedule.items():
        h=pick.get('equipment')
        m=models[uid]
        if h not in roles or not m.get('preferred_default') or routes.get(m.get('route_uid'))!=role:
            continue
        base=roles[h][0] if named else h
        if named and base in stock():
            continue
        managed.add(base)
        icon=explicit.get((tag,h)) or next((i for i in reversed(icons[uid,role]) if i.get('add_to_pool',True)),{})
        rows[h].append(dict(uid=uid,tag=tag,name=m.get('name_zh') or m.get('name_en'),
                            icon=icon.get('relative_path',''),gfx=production_key(tag,h)))
    hi=high_levels(roles,managed)[0] if named else indices
    result={}
    for h,info in roles.items():
        base=info[0] if named else h
        if base not in managed or base not in hi:continue
        targets=sorted(rows[h],key=lambda r:r['tag'])
        result[h]=dict(level=hi[base],targets=targets,conflict=len(targets)!=len({r['tag'] for r in targets}))
    return result
