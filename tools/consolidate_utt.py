from collections import defaultdict
import re
from copy import deepcopy

def series(m):
    n=re.sub('[^A-Z0-9]','',m['name_en'].upper())
    n=re.sub('^(LOCKHEED|MCDONNELLDOUGLAS|NORTHAMERICAN|REPUBLIC|DASSAULT|FIAT|PANAVIA|MIL(?=MI))','',n)
    n=n.replace('FA18','F18').replace('MIRAGEIII','MIRAGE3')
    n=re.sub('^LEO(?=[12])','LEOPARD',n)
    x=re.match(r'(?:MIG|SU|MI|AH|BO|SH|KA|TU|YAK|IL|UH|F|A|B|J|G|MIRAGEF?|BMP|BTR|LVTP|MARDER|LEOPARD|M|T|TYPE|FV|ZTZ|AMX|SA|CH|WZ|ZSD|2S)\d+',n)
    if x:return x[0]
    for stem in ('TORNADO','HARRIER','LYNX','CHIEFTAIN','CENTURION','CHALLENGER','BUCCANEER','CANBERRA','SEALYNX'):
        if n.startswith(stem):return stem
    return n

def consolidate(s):
    from hio4_bindings import sync_bindings
    from hio4_defaults import stock
    bysig=defaultdict(list)
    families=defaultdict(list)
    link={}
    for m in s['models']:
        if m['recipient_tag']=='GEN' or len(m['route_uids'])!=1:continue
        r=m['registration_record']
        key=(m['recipient_tag'],m['route_uid'],m['reality_role'])
        bysig[key,r.get('外观签名') or m['model_uid']].append(m)
    def order(m):
        return (not m['enabled'],m['first_service_year'],not m['is_base'],not m['preferred_default'],len(m['name_en']),m['name_en'])
    for (key,sig),group in bysig.items():
        first,*removed=sorted(group,key=order)
        if removed:
            first['merged_sources']=[dict(uid=m['model_uid'],entity=m['source_entity'],record=m['registration_record']) for m in removed]
            for m in removed:link[m['model_uid']]=first['model_uid']
        families[key,series(first)].append(first)
    s['models']=[m for m in s['models'] if m['model_uid'] not in link]
    s['deployments']=[d for d in s['deployments'] if d['model_uid'] not in link]
    for (key,stem),group in families.items():
        if len(group)<2:continue
        base,*others=sorted(group,key=order)
        r=base['registration_record']
        base['preferred_default']=any(m['preferred_default'] and m['enabled'] for m in group) and r['母型'] not in stock()
        for m in group:
            assert m['registration_record']['定位']==r['定位']
            m.setdefault('tech_choices',{}).setdefault('utt',{})[r['定位']]=r['科技']+'/'+r['具体装备']
            m.update(family_uid=base['family_uid'],is_base=m is base)
            if m is not base:
                m.update(preferred_default=False,independent_variant_name=True,variant_suffix=m['name_en'],variant_suffix_zh=m['name_zh'])
    models={m['model_uid']:m for m in s['models']}
    used=set()
    for m in sorted(models.values(),key=order):
        if not m['preferred_default'] or not m['enabled']:continue
        k=(m['recipient_tag'],m['registration_record']['母型'],m['registration_record']['sprite'])
        if k in used:m['preferred_default']=False
        used.add(k)
    for group in families.values():
        if len(group)<2:continue
        m=min(group,key=order)
        if not m["enabled"]:continue
        r=m['registration_record']
        k=m['recipient_tag'],r['母型'],r['sprite']
        if m['enabled'] and r['母型'] not in stock() and k not in used:
            m['preferred_default']=True
            used.add(k)
    refs={m['family_uid'] for m in s['models']}
    s['families']=[f for f in s['families'] if f['family_uid'] in refs]
    refs={m['appearance_uid'] for m in s['models']}
    s['appearances']=[f for f in s['appearances'] if f['appearance_uid'] in refs]
    icons={}
    for i in sorted(s['icons'],key=lambda i:i['model_uid'] in link):
        uid=link.get(i['model_uid'],i['model_uid'])
        i.update(model_uid=uid,family_uid=models[uid]['family_uid'])
        icons.setdefault((uid,i['archetype'],i['game_tag'],i['relative_path']),i)
    s['icons']=list(icons.values())
    sync_bindings(s)
    return link

def refresh(s,rows):
    byid={m['model_uid']:m for m in s['models']}
    for a in rows:
        m=byid[a['uid']]
        if len(m['route_uids'])!=1:continue
        r=m['registration_record']
        m.setdefault('prior_registration',deepcopy(r))
        r.update(科技年=str(a['y']),科技=a['te'],具体装备=a['h'],母型=a['k'],视觉等级=str(a['level']),类别='高段默认' if a['main'] else '低段附加',实际解锁项=a['grant'],隐藏科技=a['hidden'],新别名=a['aliasname'],本地化键=a['t']+'_'+a['nk'],中文卡名=a['title'],旧视觉等级=a['vl'])
    for i in s['icons']:
        m=byid[i['model_uid']]
        if m['enabled'] and len(m['route_uids'])==1:i['equipment']=m['registration_record']['具体装备']



