"""Normalize imported UTT display labels only. Original evidence and asset IDs stay intact."""
import re

ROLE = re.compile(
    r'(?:轻型坦克&90毫米炮|自行反坦克导弹车|防空导弹系统|无后坐力炮载车|无后坐力炮|'
    r'两栖装甲运兵车|装甲运兵车|装甲运兵车爆炸反应装甲型|型两栖侦察车|步兵战斗\s*车辆|'
    r'主战坦克|轻型坦克|标准坦克|两栖坦克|底盘|步兵战车|伞兵战车|自行火箭炮|自行火炮|'
    r'自行榴弹炮|自行防空炮|防空炮|坦克歼击车|导弹载车|护航驱逐舰|战斗机|'
    r'\s+(?:MLRS|Howitzer|IFV|SPAA|APC|SPG|Infantry|Family|Recon|Command|Cargo|Transport|'
    r'reconnaissance vehicle|self-propelled howitzer|recoilless rifle|Vehicle|carrier))$',re.I)
def clean(label):
    if not label or label.lower() in ('modern carrier','现代航空母舰','现代战列舰'):
        return label
    name,sep,skin=label.partition('（')
    name=name.removeprefix('自行榴弹炮 ').replace('艾布拉姆斯','埃勃拉姆斯')
    name=re.sub(r'^E10 (?:Anti Aircraft|Light Tank|Self Propelled GUN|Tank Destroyer) Camouflage$', 'E10 Camouflage',name)
    name=ROLE.sub('',name).strip() or name
    name=name.replace('BM-21冰雹','BM-21 冰雹')
    return name+sep+skin

def update(state):
    from hio4_family_sync import sync_base_families
    log=[]
    for m in state['models']:
        r=m.get('registration_record') or {}
        if m.get('author')!='UTT' or not r:continue
        old=m['name_zh'];en=m['name_en']
        m['name_zh']=clean(old)
        m['name_en']=clean(en)
        if m['name_en']!=en:m.setdefault('registration_sort_name',en)
        if m.get('independent_variant_name'):
            m.update(variant_suffix_zh=m['name_zh'],variant_suffix=m['name_en'])
        linked=m.get('linked_names') or {}
        for role in linked:
            linked[role]=m['name_zh']
        if (old,en)!=(m['name_zh'],m['name_en']) or linked:
            r['中文卡名']=r.get('中文卡名','').replace(old,m['name_zh'])
            log.append((m['recipient_tag'],old,m['name_zh'],en,m['name_en'],m['source_entity']))
    sync_base_families(state)
    return log
