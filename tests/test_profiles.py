"""Offline catalog and host-switch tests. No game files or mod output required."""
import copy, json, os, sys, tempfile
from pathlib import Path
root = Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'HIO4 Studio/kernel'))
os.environ['HIO4_OFFLINE']='1'
from hio4_bridge import dispatch
from hio4_bindings import sync_bindings
from hio4_host_profiles import roles_by_id, effective_routes, HOST_FAMILIES, SHARED
from hio4_preparation import infer_preparation_defaults
from hio4_utt_routes import registration_targets

with tempfile.TemporaryDirectory() as tmp:
    db=Path(tmp)/'project.sqlite'
    def call(action,**kw):return dispatch(dict(db=str(db),action=action,**kw))
    call('seed_utt')
    snap=call('load')
    assert not snap['errors']
    state=snap['state']
    numbers=snap['numbers']
    for host in ('utt','vanilla','utt'):
        state['project']['model_import'].update(host_kind=host,shield_host=host=='utt',shield_icons=host=='utt')
        call('save',revision=state['project']['revision'],state=state)
        snap=call('load')
        state=snap['state']
        assert not snap['errors'] and numbers==snap['numbers']
        assert not any(m.get('host_unmapped') for m in state['models'])
        rows=effective_routes(state)
        roles=roles_by_id(state['project'])
        dest={i:r['archetype'] for r in rows for i in r['reality_roles']}
        assert len(roles)==240 and set(roles)==set(dest)
        assert not any(r['archetype'] in HOST_FAMILIES['utt'] for r in rows) if host=='vanilla' else len(HOST_FAMILIES['utt'])==9
        assert dest['ifv']==('heavy_mechanized_equipment' if host=='utt' else 'mechanized_equipment')
        assert dest['attack_helicopter']==('helicopter_cas_airframe' if host=='utt' else 'helicopter_equipment')
        assert dest['command_vehicle']=='armored_support_vehicle'
        m=next(m for m in state['models'] if m['name_zh'].startswith('M577G'))
        assert m['reality_role']=='command_vehicle' and m['enabled']
        assert m['registration_record']['定位']=='infantry_equipment'
        assert [r['archetype'] for r in rows if r['route_uid'] in m['route_uids']]==['armored_support_vehicle']
        assert len(m['route_uids'])==1
        if host=='utt':
            targets={r['route_uid']:r['archetype'] for r in rows}
            assert {m['source_entity']:targets[m['route_uid']] for m in state['models']
                    if m['enabled'] and targets[m['route_uid']]!=m['registration_record']['定位']}=={
                        'ger_m577g_entity':'armored_support_vehicle',
                        'USA_jet_tac_bomber_equipment_6_entity':'medium_plane_airframe',
                        'usa_f117_nighthawk_entity':'medium_plane_airframe'}
        print(host,len(dest),'mapped roles, unchanged numbering')
    probe=copy.deepcopy(state)
    probe['models']=[dict(source_inventory={'memberships':[{'equipment':e}]})
                     for e in ('heavy_mechanized_equipment_1','helicopter_equipment_1','infantry_equipment_7')]
    infer_preparation_defaults(probe)
    unique,shared,many=probe['models']
    assert unique['reality_role']=='ifv'
    assert len(shared['reference_game_positions'])==1
    assert len(many['reality_candidates'])>1 and not many.get('reality_role')
    base=next(r for r in rows if r['archetype']=='heavy_mechanized_equipment')
    extra=next(r for r in rows if r['archetype']=='mechanized_equipment')
    probe['project']['role_links']={'utt':{'ifv':[base['route_uid'],extra['route_uid']]}}
    model=copy.deepcopy(next(m for m in state['models'] if m['enabled'] and m.get('reality_role')=='ifv'))
    model.update(first_service_year=1990,preferred_default=True)
    probe['models']=[model]
    probe['deployments']=[dict(model_uid=model['model_uid'],game_tag='USA')]*2
    probe['icons']=[]
    sync_bindings(probe)
    assert len(model['equipment_bindings'])==2
    catalog=json.loads((SHARED/'utt_positions.json').read_text('utf8'))
    tech={tier['equipment']:(tier['base'],role,item['sprite'],tier['year'],tier['tech_file'],tier['technology'],tier['level'])
          for role,item in catalog.items() for tier in item['tiers']}
    emitted=registration_targets(probe,tech,{},[model['source_entity']],Path(tmp))
    assert len(emitted)==2 and sum(bool(r['main']) for r in emitted)==1
    probe['project']['model_import']['host_kind']='vanilla'
    sync_bindings(probe)
    assert model['route_uids']==[extra['route_uid']]
    probe['project']['model_import']['host_kind']='utt'
    sync_bindings(probe)
    assert len(model['route_uids'])==2 and model['route_uid']==base['route_uid']
    from hio4_years import tier_floor
    assert tier_floor(1987,[1990,1985,1980])==1985
    assert tier_floor(1987,[1980,1990])==1980
    assert tier_floor(1985,[1985])==1985 and tier_floor(1930,[1940]) is None
    prc=[m for m in state['models'] if m.get('recipient_tag')=='PRC']
    helicopter,=[m for m in prc if m['source_entity']=='sov_mi_24d_entity']
    assert len(helicopter['route_uids'])==4 and len(helicopter['original_registrations'])==17
    base,=[m for m in prc if m['source_entity']=='SOV_jet_fighter_equipment_8_entity']
    sk,=[m for m in prc if m['source_entity']=='china_su27sk_entity']
    assert base['family_uid']==sk['family_uid'] and base['is_base'] and not sk['is_base']
    probe=copy.deepcopy(state)
    probe['icons']=[]
    allowed={m['source_entity'] for m in probe['models']}
    from collections import defaultdict
    direct=defaultdict(set)
    actual=registration_targets(probe,tech,{},allowed,Path(tmp),direct)
    assert direct=={('GER','armored_support_vehicle_1'):{'ger_m577g_entity'}}
    assert len(actual)==1059 and len({(a['uid'],a['t'],a['role']) for a in actual})==1059
    assert sum('shared_from' in a for a in actual)==104
    assert all(a['shared_from'].replace('_cas_','_naval_bomber_')==a['h'] for a in actual if 'shared_from' in a)
    h=next(m for m in probe['models'] if m['model_uid']==helicopter['model_uid'])
    h['first_service_year']=1987
    h['registration_record']['科技年']='1987'
    probe['models']=[h]
    assert {a['y'] for a in registration_targets(probe,tech,{},allowed,Path(tmp))}=={1950}
    h.pop('original_registrations')
    assert {a['y'] for a in registration_targets(probe,tech,{},allowed,Path(tmp))}=={1980}
    probe['project']['model_import']['host_kind']='vanilla'
    sync_bindings(probe)
    assert len(h['route_uids'])==1
    print('Local evidence, multiple destinations and duplicate suppression OK')


