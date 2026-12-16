"""Assemble a clean Windows x64 distribution after npm run build."""
from pathlib import Path
import shutil, argparse, json, zipfile

root = Path(__file__).resolve().parents[1]
src = root / 'HIO4 Studio'
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('output', type=Path, help='A new staging directory')
parser.add_argument('--python', type=Path, required=True, help='Standalone Python 3.12 x64 folder with Lib and DLLs')
parser.add_argument('--build', type=Path, default=src, help='Directory containing dist and node_modules')
args = parser.parse_args()
out = args.output.resolve()
build = args.build.resolve()
assert (build/'dist/index.html').is_file()
assert (args.python/'Lib/sqlite3').is_dir() and (args.python/'LICENSE.txt').is_file()
assert (build/'node_modules/electron/dist/electron.exe').is_file()
out.mkdir(parents=True, exist_ok=False)
ignore = shutil.ignore_patterns('*.pyc','__pycache__','.hoi4skill','.git','*.log','site-packages','.env')
def copy(source,target):
    shutil.copytree(source, target, ignore=ignore)
for name in ['desktop','server','kernel','shared','samples']:
    copy(src/name, out/src.name/name)
copy(build/'dist', out/src.name/'dist')
# Country validation is also used during local directory changes.
(out/src.name/'src').mkdir()
shutil.copy2(src/'src/countryNames.json',out/src.name/'src/countryNames.json')
shutil.copy2(src/'package.json', out/src.name/'package.json')
copy(root/'deps', out/'deps')
copy(build/'node_modules/electron/dist', out/'runtime/electron')
py = out/'runtime/python'
copy(args.python, py)
(py/'python312._pth').write_bytes(b'.\r\nLib\r\nDLLs\r\n../../HIO4 Studio/kernel\r\n')
for name in ['README.md','README.en.md','README.zh-CN.md','Host-mappings.md','UTT-E.md','Catalog-rules.md','Catalog-rules.en.md','Start.cmd','启动软件.cmd']:
    shutil.copy2(root/name, out/name)
lock = json.loads((src/'package-lock.json').read_text('utf8'))
notices = []
for path,meta in lock['packages'].items():
    if not path or meta.get('dev'):continue
    mod = build/path
    if not mod.is_dir():continue
    notices.append('\n'+path.split('node_modules/')[-1]+' '+meta['version']+' '+meta.get('license','')+'\n')
    for f in sorted(mod.iterdir()):
        if f.is_file() and f.stem.lower() in ('license','licence','notice','copyright','license-mit'):
            notices.append(f.read_text('utf-8-sig',errors='replace'))
(out/'THIRD-PARTY-NOTICES.txt').write_text('\n'.join(notices),'utf-8')
for doc in ['routes.md','routes.zh-CN.md','images/planned.png','images/publish.png','images/roles.png','images/source-tree.png']:
    (out/'docs'/doc).parent.mkdir(parents=True,exist_ok=True)
    shutil.copy2(root/'docs'/doc,out/'docs'/doc)
zip_path = out.with_name(out.name+'.zip')
with zipfile.ZipFile(zip_path,'x',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
    for f in sorted(out.rglob('*')):
        if f.is_file():
            assert f.suffix.lower() not in {'.mesh','.dds','.sqlite','.xlsm','.pyc','.anim'}
            z.write(f,f.relative_to(out.parent))
print(zip_path, zip_path.stat().st_size)
