"""Exercise the local publication materials only. No build, game or network needed."""
from pathlib import Path
import tempfile, sys, hashlib
root=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'HIO4 Studio/kernel'))
from hio4_workshop import workshop_files, write_workshop

with tempfile.TemporaryDirectory() as folder:
    stage=Path(folder)
    options={}
    project=dict(name='Example',workshop=options)
    def files(named=True):
        return workshop_files(project,['UTT'],named)
    assert files(False)==('',{})
    assert files()[0]=='thumbnail.png'
    zh=files()[1]['thumbnail.png']
    options.update(cover='en',language='both')
    pic,output=files()
    md='创意工坊说明.md'
    assert output[pic]!=zh
    text=output[md].decode()
    assert text.index('简体中文')<text.index('English')
    assert 'UTT' in text
    custom=stage/'custom.png'
    custom.write_bytes(zh)
    desc=stage/'en.md'
    desc.write_text('# Hello','utf-8-sig')
    options.update(cover='custom',image=str(custom),language='en',markdown_en=str(desc))
    assert files()[1][md]==b'# Hello\n'
    ledger={}
    descriptor=stage/'settings.txt'
    write_workshop(project,stage,descriptor,ledger,[],True)
    assert descriptor.read_text('utf8')=='picture="thumbnail.png"\n'
    assert set(ledger)=={md,pic}
    for path,digest in ledger.items():
        assert hashlib.sha256((stage/path).read_bytes()).hexdigest()==digest
    options.update(cover='none',language='zh')
    assert '简体中文' in files()[1][md].decode() and b'Hello' not in files()[1][md]
    options.update(language='none')
    assert files()==('',{})
    for invalid in [dict(language='en',markdown_en=str(custom)),dict(cover='custom',image=str(desc)),dict(language='xyz')]:
        options.clear()
        options.update(invalid)
        try:files()
        except ValueError:pass
        else:raise AssertionError(invalid)
    print('Local Workshop settings OK')

    options.clear()
    options.update(cover='en',titles={'zh':'中文标题','en':'Example'},languages=['zh','en','japanese'],
                   descriptions={'zh':'中文内容','en':'English text','japanese':'紹介'},
                   gallery=[str(custom),str(root/'HIO4 Studio/samples/thumbnail-en.png')])
    ledger={}
    write_workshop(project,stage,descriptor,ledger,[],True)
    assert (stage/'workshop/titles/zh.txt').read_text('utf8').strip()=='中文标题'
    assert (stage/'workshop/descriptions/japanese.md').read_text('utf8').strip()=='紹介'
    assert (stage/'workshop/images/001.png').read_bytes()==zh
    assert (stage/'workshop/images/002.png').read_bytes()!=zh
    for name,digest in ledger.items():assert hashlib.sha256((stage/name).read_bytes()).hexdigest()==digest

from hio4_steam_text import validated,submit_one,Result
import ctypes as c
item,entries=validated(dict(item='123',entries=[dict(lang=l,title='title',description='body') for l in ['zh','en']]))
assert [x[0] for x in entries]==[b'schinese',b'english']
calls=[]
def stub(name,*types):
    def invoke(*args):
        calls.append(name)
        if name.endswith('GetAPICallResult'):
            result=c.cast(args[2],c.POINTER(Result)).contents
            result.result=1
            result.item=item
        return 1
    return invoke
for row in entries:submit_one(stub,None,None,item,row)
assert calls.count('ISteamUGC_SubmitItemUpdate')==2
assert not any('Content' in name or 'Visibility' in name for name in calls)
print('Localized materials, ordered media and simulated Steam callbacks OK')
