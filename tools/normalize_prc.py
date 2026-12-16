"""One-time, scope-limited correction for the bundled UTT 4.3.5 catalog."""
from copy import deepcopy


def normalize(state):
    models=state['models']
    prc=[m for m in models if m.get('recipient_tag')=='PRC' and not m.get('deleted')]
    def one(name, entity):
        result, = [m for m in prc if m.get('name_zh')==name and m['source_entity']==entity]
        return result

    base=one('SU27 战斗机','SOV_jet_fighter_equipment_8_entity')
    sk=one('Su-27SK 战斗机','china_su27sk_entity')
    group=[m for m in prc if m['source_entity']=='sov_mi_24d_entity']
    if len(group)==1 and base['family_uid']==sk['family_uid']:
        return
    if len(group)!=17 or len({m['registration_record']['外观签名'] for m in group})!=1:
        raise ValueError('Unexpected PRC source registrations')
    if base['route_uid']!=sk['route_uid'] or base['reality_role']!=sk['reality_role']:
        raise ValueError('Incompatible family roles')
    group.sort(key=lambda m:(m['reality_role']!='utility_helicopter',m['first_service_year'],m['reality_role']))
    first=group[0]
    by_role={}
    for m in group:
        by_role.setdefault(m['reality_role'],m)
    if len(by_role)!=4 or any(m['first_service_year']!=first['first_service_year'] for m in by_role.values()):
        raise ValueError('Check unlock years before merging')
    removed={m['model_uid'] for m in group[1:]}
    unused={m['family_uid'] for m in group[1:]+[sk]}
    if len(unused)!=17 or any(m['family_uid'] in unused and m['model_uid'] not in removed and m!=sk for m in models):
        raise ValueError('Family has additional members')
    if any(not m['enabled'] or not m['is_base'] for m in group+[sk,base]):
        raise ValueError('Review edited entries before migration')
    if any(d['game_tag']!='PRC' for d in state['deployments'] if d['model_uid'] in removed):
        raise ValueError('Unexpected foreign assignment')

    first['additional_roles']=list(by_role)[1:]
    first['original_registrations']=[dict(model_uid=m['model_uid'],record=deepcopy(m['registration_record']))
                                     for m in group]
    first['linked_names']={m['registration_record']['定位']:m['name_zh'] for m in list(by_role.values())[1:]}
    first['registration_record']['原登记数']=len(group)
    first['registration_record']['UTT原登记位置']=[m['registration_record']['具体装备'] for m in group]
    sk.update(family_uid=base['family_uid'],is_base=False,independent_variant_name=True,
              variant_suffix='SK',variant_suffix_zh='SK')
    keep={m['model_uid'] for m in by_role.values()}
    icons=[]
    for icon in state['icons']:
        uid=icon.get('model_uid')
        if uid==sk['model_uid']:
            icon['family_uid']=base['family_uid']
        if uid in removed:
            if uid not in keep:
                continue
            icon.update(model_uid=first['model_uid'],family_uid=first['family_uid'])
        icons.append(icon)
    state['icons']=icons
    state['models']=[m for m in models if m['model_uid'] not in removed]
    state['families']=[f for f in state['families'] if f['family_uid'] not in unused]
    state['deployments']=[d for d in state['deployments'] if d['model_uid'] not in removed]
    references={m.get('appearance_uid') for m in state['models']}
    redundant={m['appearance_uid'] for m in group[1:]}-references
    state['appearances']=[a for a in state['appearances'] if a['appearance_uid'] not in redundant]
    from hio4_bindings import sync_bindings
    sync_bindings(state)
