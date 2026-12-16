"""Local release files. No Steam API or network access."""
from pathlib import Path
import hashlib,re

COVERS = {'zh':'thumbnail.png', 'en':'thumbnail-en.png'}
SAMPLES = Path(__file__).resolve().parents[1] / 'samples'


def _read(filename, extensions, label):
    path = Path(filename)
    if path.suffix.lower() not in extensions or not path.is_file():
        raise ValueError(f'{label}文件无效 / Invalid {label} file: {path}')
    return path.read_bytes()


def _section(project, options, lang, dependencies, utt_named):
    text = options.get('descriptions',{}).get(lang,'').strip()
    if text:
        if '\0' in text:raise ValueError('无效说明 / Invalid description')
        return text
    source = options.get('markdown_'+lang,'').strip()
    if source:
        raw = _read(source, {'.md','.txt','.bbcode'}, 'BBCode')
        try:
            body = raw.decode('utf-8-sig').strip()
        except UnicodeDecodeError as exc:
            raise ValueError('说明文件请使用 UTF-8 / Description must use UTF-8') from exc
        if not body or '\0' in body:
            raise ValueError('说明为空或格式不正确 / Empty or invalid description')
        return body
    if lang not in ('zh','en'):raise ValueError('请填写说明 / Missing description: '+lang)
    en = lang == 'en'
    name = options.get('titles',{}).get(lang,'').strip() or project.get('mod_name') or project['name']
    parts = ['## '+('English' if en else '简体中文'), '### '+name]
    if utt_named:
        parts.append('Named land and air models are grouped by country and year. Modern carriers and battleships use shared hull pools. The game supplies ship names.' if en else
                     '陆军和空军模型按国家、年份具名展示。现代航母与现代战列舰分别使用通用船体池，舰船名称由游戏决定。')
    else:
        parts.append('Equipment graphics for Hearts of Iron IV.' if en else '《钢铁雄心 IV》装备外观模组。')
    if dependencies:
        parts.append(('Load these dependencies first' if en else '请先加载以下依赖')+'\n\n'+'\n'.join('- '+d for d in dependencies))
    parts.append('Generated with HIO4 Studio.' if en else '由 HIO4 Studio 生成。')
    return '\n\n'.join(parts)


def _image(path):
    raw = _read(path, {'.png','.jpg','.jpeg'}, '封面 / cover')
    if path.suffix.lower()=='.png' and raw.startswith(b'\x89PNG\r\n\x1a\n') and raw[12:16]==b'IHDR' and b'IEND' in raw[-16:]:
        picture = 'thumbnail.png'
    elif path.suffix.lower() in ('.jpg','.jpeg') and raw.startswith(b'\xff\xd8\xff') and raw.rstrip().endswith(b'\xff\xd9'):
        picture = 'thumbnail.jpg'
    else:
        raise ValueError('封面格式与扩展名不符 / Invalid image or mismatched extension')
    return picture,raw


def shared_cover(project, utt_named):
    options = project.get('workshop') or {}
    mode = options.get('cover','auto')
    if mode=='auto':
        mode = 'zh' if utt_named else 'none'
    if mode=='none':
        return '', b''
    if mode not in (*COVERS,'custom'):
        raise ValueError('无效的封面选项 / Invalid cover option')
    path = Path(options.get('image','')) if mode=='custom' else SAMPLES/COVERS[mode]
    return _image(path)


def workshop_files(project, dependencies, utt_named):
    options = project.get('workshop') or {}
    picture, raw = shared_cover(project, utt_named)
    output = {picture:raw} if picture else {}
    language = options.get('language','none')
    if language not in ('none','zh','en','both'):
        raise ValueError('无效的说明语言 / Invalid description language')
    gallery=options.get('gallery',[])
    if not isinstance(gallery,list):raise ValueError('无效的图片列表 / Invalid gallery')
    for index,filename in enumerate(gallery,1):
        picture_name,data=_image(Path(filename))
        output[f'workshop/images/{index:03d}'+Path(picture_name).suffix]=data
    langs=options.get('languages')
    if langs is None:
        langs=['zh','en'] if language=='both' else ([] if language=='none' else [language])
    if not isinstance(langs,list) or any(lang not in ('zh','en','tchinese','japanese','koreana','french','german','spanish','latam','brazilian','portuguese','russian','polish','italian','turkish','ukrainian','dutch','swedish','thai','vietnamese','indonesian','czech','danish','finnish','greek','hungarian','norwegian','romanian','bulgarian') for lang in langs):
        raise ValueError('无效的说明语言 / Invalid description language')
    if langs:
        sections = [_section(project,options,lang,dependencies,utt_named) for lang in langs]
        if 'languages' in options:
            for lang,text in zip(langs,sections):
                header=re.search(r'^#[ \t]+(.+)$',text,re.M) or re.search(r'^\[h[12]\](.+?)\[/h[12]\]',text,re.M|re.I)
                title=options.get('titles',{}).get(lang,'').strip() or (header[1].strip() if header else '') or project.get('mod_name') or project['name']
                output['workshop/descriptions/'+lang+'.md']=(text+'\n').encode('utf-8')
                output['workshop/titles/'+lang+'.txt']=(title+'\n').encode('utf-8')
        output['创意工坊说明.md'] = ('\n\n---\n\n'.join(sections)+'\n').encode('utf-8')
    return picture,output


def write_workshop(project, stage, descriptor, ownership, dependencies, utt_named):
    picture,files = workshop_files(project, dependencies, utt_named)
    for name,data in files.items():
        (stage/name).parent.mkdir(parents=True,exist_ok=True)
        (stage/name).write_bytes(data)
        ownership[name] = hashlib.sha256(data).hexdigest()
    if picture:
        with descriptor.open('a', encoding='utf8') as fp:
            fp.write(f'picture="{picture}"\n')
