"""Refresh vanilla metadata from a local game directory. No models or textures are copied."""
import json, sys
from pathlib import Path
from collections import defaultdict

dst = Path(__file__).resolve().parents[1] / 'HIO4 Studio'
sys.path.insert(0,str(dst/'kernel'))
from hio4_model_import import EquipmentHost,import_settings,scalar,blocks,parse

if len(sys.argv)!=2:
    raise SystemExit("Usage: python tools/vanilla_tiers.py GAME_ROOT")
g=Path(sys.argv[1]).resolve(strict=True)
if not (g/'common/technologies').is_dir():
    raise SystemExit("Missing common/technologies")
host=EquipmentHost(g,import_settings({'host_kind':'vanilla'}))
regs=json.loads((dst/'shared/official_registry.json').read_text('utf8'))
catalog={}
for r in regs:
 if r['definition_kind']=='equipment': continue
 a=r['name']
 tiers=host.tiers(a)
 if not tiers: continue
 info=catalog[a]=dict(family=a,sprite=next(iter(sorted(host.sprites[a])),''),tiers=[])
 for year,tech,e in tiers:
    _,path,node=host.types[a][e]
    _,tf,tech_node,_=host.technologies[a][tech]
    info['tiers'].append(dict(year=year,technology=tech,equipment=e,base=e,parent=scalar(node['value'],'parent') or '',level=scalar(node['value'],'visual_level') or '',tech_file=tf.name,equipment_file=path.name))
special=defaultdict(list)
for path in sorted((g/'common/special_projects/projects').glob('*.txt')):
 for node in parse(path.read_text('utf-8-sig')):
    if not isinstance(node['value'],list):continue
    for output in blocks(node['value'],'project_output'):
     for group in blocks(output,'enable_equipments'):
      for item in group:
        if isinstance(item['value'],str):special[item['value']].append((node['key'],path.name))
for r in regs:
 if r['definition_kind']=='equipment': continue
 a=r['name']
 for e in host.types.get(a,{}):
    for project,path in special.get(e,[]):
        row=catalog.setdefault(a,dict(family=a,sprite=next(iter(sorted(host.sprites[a])),''),tiers=[]))
        row.setdefault('special',[]).append(dict(project=project,equipment=e,file=path))

if not catalog:
    raise SystemExit("No vanilla routes were found")
(dst/'shared/vanilla_positions.json').write_text(json.dumps(catalog,ensure_ascii=False,indent=2)+'\n','utf8')
print("Vanilla routes",len(catalog))
