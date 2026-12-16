from collections import defaultdict
from copy import deepcopy
import re

def designation(name):
    # Preserve alphanumeric revision suffixes. Block/livery text does not define a new family.
    n=re.sub(r'^(?:Lockheed|McDonnell Douglas|North American|Republic|Dassault|Panavia|MIL)\s+','',name.upper(),flags=re.I)
    n=n.replace('F/A-','F-').replace('MIRAGE III','MIRAGE 3')
    n=re.sub('^LEO(?=[12])','LEOPARD',n)
    n=re.sub(r'^([A-Z]+)[ -]+(?=\d)',r'\1',n)
    n=re.sub(r'^([A-Z]+\d+) (A\d+[A-Z]*)\b',r'\1\2',n)
    match=re.match(r'^([A-Z]+\d+)([A-Z]*\d*[A-Z]*)',n)
    if not match:return n.split(' MK')[0].split(' BLOCK')[0]
    stem,revision=match.groups()
    if stem=='F16' and revision=='A':revision=''
    if stem=='SU27' and revision=='SK':revision=''
    return stem+revision

def split(state,old,baseline):
    original={m['model_uid']:m for m in old['models']}
    oldfam={f['family_uid']:f for f in old['families']}
    initial={m['model_uid']:m for m in baseline['models']}
    fam={f['family_uid']:f for f in state['families']}
    groups=defaultdict(list)
    for m in state['models']:
        uid=m['model_uid']
        if uid not in initial or m['recipient_tag']=='GEN' or len(m['route_uids'])!=1:continue
        origin=original[uid]
        r=origin['registration_record']
        if not r.get('具体装备') or not r.get('科技'):continue
        groups[m['family_uid'],designation(origin['name_en']),r['科技'],r['具体装备']].append(m)
        if m.get('tech_choices')==initial[uid].get('tech_choices'):
            m.pop('tech_choices',None)
        m['registration_record']=deepcopy(r)
        m['registration_record']['UTT原科技']=r['科技']
        m['registration_record']['UTT原装备']=r['具体装备']
        m['registration_record']['UTT原年']=r['科技年']
    for (fid,code,technology,equipment),members in groups.items():
        base=min(members,key=lambda m:(not m['enabled'],not m['is_base'],m['first_service_year'],not original[m['model_uid']]['preferred_default'],len(m['name_en'])))
        keep=any(m['is_base'] for m in members)
        oldbase=original[base['model_uid']]
        target=fid if keep else oldbase['family_uid']
        if target!=fid:
            assert target not in fam
            fam[target]=deepcopy(oldfam[target])
        default=any(original[m['model_uid']]['preferred_default'] for m in members if m['enabled'])
        for m in members:
            m.update(family_uid=target,is_base=m is base,preferred_default=m is base and default)
            if m is base:
                for k in ('variant_suffix','variant_suffix_zh','independent_variant_name'):m.pop(k,None)
            else:
                m.update(independent_variant_name=True,variant_suffix=m['name_en'],variant_suffix_zh=m['name_zh'])
    state['families']=list(fam.values())
    byuid={m['model_uid']:m for m in state['models']}
    for i in state['icons']:
        i['family_uid']=byuid[i['model_uid']]['family_uid']
    from hio4_family_sync import sync_base_families
    sync_base_families(state)
    from hio4_tier_plan import project_plan
    from hio4_defaults import stock
    byslot=defaultdict(list)
    plan=project_plan(state)
    for (uid,tag,role),p in plan.items():
        m=byuid[uid]
        if not m['enabled'] or not m['is_base'] or len(m['route_uids'])!=1:continue
        r=m['registration_record']
        if r['母型'] in stock():continue
        byslot[tag,r['母型'],r['sprite']].append(m)
    for candidates in byslot.values():
        winner=min(candidates,key=lambda m:(not m['preferred_default'],not original[m['model_uid']]['preferred_default'],m['first_service_year'],m['name_en']))
        for m in candidates:m['preferred_default']=m is winner

