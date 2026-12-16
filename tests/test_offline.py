"""Run against the source tree or pass an extracted release directory."""
from pathlib import Path
import tempfile, os, sys, json, zipfile, re
root=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'HIO4 Studio/kernel'))
os.environ['HIO4_OFFLINE']='1'
from hio4_bridge import dispatch
from hio4_exchange import read_xlsx, preview_import
with tempfile.TemporaryDirectory() as tmp:
    db=Path(tmp)/'test.sqlite'
    def call(action,**kw):return dispatch(dict(db=str(db),action=action,**kw))
    call('seed_utt')
    snap=call('load')
    assert not snap['errors'],snap['errors'][:3]
    s=snap['state']
    assert len(s['models'])==963 and len(s['icons'])==870
    assert len({i['model_uid'] for i in s['icons']})==865
    assert any(i.get('origin',{}).get('icon')=='GFX_USA_small_plane_cas_airframe_9_medium' and i['relative_path'].endswith('usa_a7_corsair_ii.dds') for i in s['icons'])
    assert len(s['appearances'])==755
    f80=[m for m in s['models'] if m['name_en']=='F-80']
    assert len({m['appearance_uid'] for m in f80})==1
    assert len([m for m in f80 if m['recipient_tag']=='USA' and m['reality_role']=='fighter'])==1
    assert len({m['route_uid'] for m in f80 if m['recipient_tag']=='USA'})==3
    assert not s['project']['game_root']
    assert sum(m['enabled'] for m in s['models'])==953
    for key in ('china_ptz89_entity','china_ztz_88a_entity'):
        assert [m['recipient_tag'] for m in s['models'] if m.get('source_entity')==key]==['PRC']
    shared=[m for m in s['models'] if m.get('registration_record',{}).get('类别')=='海军通用池']
    assert sorted((m['recipient_tag'],m['registration_record']['船体族']) for m in shared)==[('GEN','ship_hull_carrier'),('GEN','ship_hull_heavy')]+[('GEN','ship_hull_light')]*8
    from hio4_utt_routes import shared_pools
    escorts=[m for m in shared if m['registration_record']['船体族']=='ship_hull_light']
    assert all(m['reality_role']=='escort_destroyer' and m['source_recipe']['source_path']!='@game' for m in escorts)
    pools=shared_pools(s,{m['source_entity'] for m in escorts})
    assert pools['ship_hull_light','0.001','']=={m['source_entity'] for m in escorts}
    from hio4_tier_plan import project_plan
    m109=[m for m in s['models'] if m['recipient_tag']=='USA' and m['name_en']=='M109']
    assert len(m109)==2 and len({m['family_uid'] for m in m109})==1
    assert sum(m['is_base'] for m in m109)==1 and all(m['preferred_default'] for m in m109)
    schedule=project_plan(s)
    assert {schedule[m['model_uid'],'USA','modern_tank_artillery_chassis']['year'] for m in m109}=={1965,1970}
    assert any(m['name_zh']=='MIM-72 荆棘林' for m in s['models'])
    m60,=[m for m in s['models'] if m.get('source_entity')=='USA_modern_armor_403_entity']
    assert m60['registration_record']['UTT原装备']=='modern_tank_chassis_3'
    assert any(i['model_uid']==m60['model_uid'] and i['relative_path']=='gfx/interface/technologies/USA/LAND/m3.dds' for i in s['icons'])
    assert len(set.union(*pools.values()))==10
    for kind in ('classification','routes','project'):
        info=call('export',kind=kind)
        f=Path(info['path'])
        sheets=read_xlsx(f)
        print(f.name,{k:len(rows) for k,rows in sheets.items()})
        with zipfile.ZipFile(f) as z:
            assert not z.testzip()
            for n in z.namelist():
                text=z.read(n).decode()
                assert not re.search(r'(?<![A-Za-z])[a-zA-Z]:[\\/]|@package/',text)
                assert '<f>' not in text
        assert max(len(v) for rows in sheets.values() for r in rows for v in r.values())<32767
        if kind=='project':
            draft,counts=preview_import(s,f)
            print(counts)
            assert counts['new']==counts['changed']==counts['deleted']==0
            assert draft['project']==s['project']
        else:
            assert len(next(iter(sheets.values())))==(966 if kind=='routes' else 963)
            assert {r['家族'] for r in next(iter(sheets.values())) if r['来源国家']=='USA' and r['IV 型号系列']=='F-16'}=={'F-16A','F-16C'}
            if kind=='routes':
                assert len(sheets['图标链路'])==870
                assert len([r for r in sheets['模型链路'] if r['登记视觉等级']])==950
            else:
                assert '模型 UUID' not in sheets['分类'][0] and '源实体' not in sheets['分类'][0]
                assert sum(r['状态']=='未分类' for r in sheets['分类'])==0
            try:preview_import(s,f)
            except ValueError as exc:assert '只读报表' in str(exc)
            else:raise AssertionError('Report must not import')
            en=read_xlsx(Path(call('export',kind=kind,language='en')['path']))
            assert list(en)==(['Classification'] if kind=='classification' else ['Model routes','Icon routes'])
    try:call('seed_utt')
    except FileExistsError:pass
    else:raise AssertionError('sample overwrote existing DB')
    assert call('load')['state']['project']['revision']==0
    assert s['project']['model_import']['name_format']=='[year] {name}'
    assert any(label['display']=='[1970] A-7 Corsair II' for label in snap['model_labels'].values())
    assert all(not label['display'].startswith('[UTT]') for label in snap['model_labels'].values())
    answer=call('host_preview',options=s['project']['model_import'],revision=0,route={'archetype':'modern_tank_chassis'},service_year=1990)
    assert answer['position']['sprite']=='modern_armor'
    assert answer['position']['equipment']=='modern_tank_chassis_9'
    try:call('model_preview',model_uid=s['models'][0]['model_uid'])
    except ValueError as exc:assert '3413890094' in str(exc)
    else:raise AssertionError('Offline model request not blocked')
    assert call('save',revision=0,state=s)['state']['project']['revision']==1
    print('Offline OK')



