from pathlib import Path
import tempfile,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'HIO4 Studio/kernel'))
from hio4_utt_icon_match import trace,fill
with tempfile.TemporaryDirectory() as td:
    root=Path(td)
    (root/'gfx').mkdir()
    for f in ('toy_9_icon','different'):
        (root/'gfx'/(f+'.dds')).write_bytes(b'DDS '+f.encode())
    state=dict(models=[dict(author='UTT',model_uid='m',family_uid='f',recipient_tag='ABC',
        source_entity='toy',name_en='Toy 9',registration_record={'定位':'chassis','具体装备':'chassis_9','科技年':1990})],
        sources=[dict(name='3413890094',source_uid='src',root_path=td)],resources=[],icons=[])
    defs={'gfx_abc_chassis_9_medium':[('gfx/toy_9_icon.dds','file.gfx',9)],
          'gfx_abc_research_medium':[('gfx/different.dds','file.gfx',1)]}
    ev=dict(definitions=defs,roles={'chassis_9':('chassis_9','chassis','toy',1990,'file.txt','research','409')},
            assets={'ABC_toy_409_entity':('toy','file.asset')},pools=[])
    rows=trace(state,root,ev)
    assert rows[0]['path']=='gfx/toy_9_icon.dds'
    defs['gfx_abc_chassis_9_medium'].append(('gfx/different.dds','other.gfx',1))
    assert trace(state,root,ev)[0]['status']=='待核实'
    assert fill(state,root,rows)==1 and fill(state,root,rows)==0
    assert trace(state,root,ev)[0]['status']=='保留原绑定'
print('UTT original icon matching OK')
