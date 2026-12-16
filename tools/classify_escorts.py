"""Update only the eight unassigned UTT shared escort entries in the catalog."""
from hio4_bindings import sync_bindings

TARGETS={f'{region}_escort_{year}_{variant}_entity':(year,ship)
         for year,ship in [(1970,8),(1980,9),(1990,10)]
         for region in ('western','eastern')
         for variant in ('ab' if region=='western' and year>1970 else 'a')}


def normalize(state):
    models=[m for m in state['models'] if m.get('source_entity') in TARGETS and m.get('recipient_tag')=='GEN']
    if len(models)!=8 or {m['source_entity'] for m in models}!=set(TARGETS):
        raise ValueError('Expected eight distinct GEN escorts')
    families={f['family_uid']:f for f in state['families']}
    for m in models:
        rec=m['registration_record']
        family=families[m['family_uid']]
        year,index=TARGETS[m['source_entity']]
        hull=f'ship_hull_light_{index}'
        if rec['类别']=='海军通用池' and rec.get('船体族')=='ship_hull_light':
            continue
        if (m.get('deleted') or m['enabled'] or rec['类别']!='未分类' or rec['具体装备']!=hull
                or family['major_class']!='X' or m['first_service_year']!=year):
            raise ValueError('Unexpected project edit: '+m['source_entity'])
        deployment,=[d for d in state['deployments'] if d['model_uid']==m['model_uid']]
        if deployment['game_tag']!='GEN':raise ValueError('Unexpected recipient')
        deployment['enabled']=True
        family.update(major_class='S',subrange='destroyer')
        for obj in (m,family):
            obj.update(reality_major='S',reality_group='驱逐舰',reality_role='escort_destroyer',numbering_member=True)
        rec.update({'类别':'海军通用池','船体族':'ship_hull_light','定位':'ship_hull_light','现实定位':'护航驱逐舰',
                    'weight':'0.0001','定位依据':'UTT · default · '+hull+' · sub_units = { destroyer }',
                    '关联方式':'Shared naval 组，清单未列出实体键','资产组':'Shared naval','署名表范围':'599–606',
                    'UTT原登记位置':hull,'示例':[v for v in rec.get('示例',[]) if '未分类' not in v and '参考共享位置' not in v]})
        for item in m['source_inventory']['memberships']:
            item['country']='default'
    sync_bindings(state)
