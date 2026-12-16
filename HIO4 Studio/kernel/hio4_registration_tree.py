"""Read-only registration inspector. Use the exporter's in-memory output, never a published copy."""
import re
from pathlib import Path
from collections import defaultdict


def plan(state):
    from hio4_preview_graph import PreviewGraph
    from hio4_source_scan import scalar
    from hio4_utt_routes import render
    from hio4_model_import import import_settings
    project=state['project']
    options=import_settings(project.get('model_import'))
    if options['host_kind']!='utt' or project.get('utt_assignment_version')!=2:
        return {'error':'此工程未使用 UTTNH 登记表'}
    host=Path(options['host_path'])
    if not options['host_path'] or not host.is_dir():
        return {'error':'请先连接 UTTNH 目录'}
    standalone=options['package_mode']=='standalone'
    dest=project.get('output_dir')
    graph=PreviewGraph(host,[project['game_root']])
    result=defaultdict(lambda:{'sources':[], 'targets':[]})
    def file(path,line=None):
        return dict(path=str(path),line=line)
    def source_chain(name):
        chain=[];seen=set()
        while name and name not in seen:
            seen.add(name)
            asset=graph.definition('entity',name)
            body=asset['node']['value']
            clone=scalar(body,'clone')
            mesh=scalar(body,'pdxmesh')
            chain.append(dict(**file(asset['path'],asset['node'].get('line')),name=name,clone=clone,mesh=mesh))
            if mesh:
                definition=graph.definition('pdxmesh',mesh)
                raw=scalar(definition['node']['value'],'file')
                chain[-1]['definition']=file(definition['path'],definition['node'].get('line'))
                chain[-1]['physical']=file(graph.file(raw,definition['relative'])['path'])
                break
            name=clone
        return chain

    tech_dir=Path('common/technologies')
    eq_dir=Path('common/units/equipment')
    pool=Path('gfx/interface/equipmentdesigner/graphic_db')
    texts={}
    def lookup(folder,token):
        if not token:return None
        if folder not in texts:
            table=texts[folder]={}
            for f in sorted((host/folder).glob('*.txt')):
                body=f.read_text('utf-8-sig',errors='replace')
                if folder==eq_dir and not re.search(r'(?m)^\s*(?:equipments|duplicate_archetypes)\s*=',body):continue
                unlock=False
                for i,line in enumerate(body.splitlines(),1):
                    line=line.partition('#')[0]
                    if folder==eq_dir:
                        match=re.match(r'\s*(\w+)\s*=\s*\{',line)
                        if match:table.setdefault(match[1],file(f,i))
                    else:
                        if 'enable_equipments' in line:
                            unlock=True
                            line=line.partition('enable_equipments')[2]
                        if unlock:
                            for name in re.findall(r'\w+',line.partition('}')[0]):table.setdefault(name,file(f,i))
                            if '}' in line:unlock=False
        return texts[folder].get(token)

    for model in state['models']:
        if model.get('deleted'):continue
        item=result[model['model_uid']]
        record=model.get('registration_record') or {}
        records=[r['record'] for r in model.get('original_registrations',[]) if r.get('record')] or [record]
        for r in records:
            h=r.get('UTT原装备') or r.get('具体装备')
            if not isinstance(h,str):continue
            origin=str(r.get('原登记或文件及行号',''))
            path,_,line=origin.rpartition('#')
            source=None
            if line.isdigit() and path:
                f=host/pool/Path(path).name
                if f.is_file():source=file(f,int(line))
            item['sources'].append(dict(h=h,y=r.get('UTT原年') or r.get('科技年'),role=r.get('定位'),source=source,
                tech=lookup(tech_dir,h),base=lookup(eq_dir,r.get('母型')),family=lookup(eq_dir,r.get('定位'))))
        try:item['chain']=source_chain(model.get('source_entity'))
        except (ValueError,OSError,KeyError) as exc:item['issue']=str(exc)
        icon=record.get('设计器图标')
        if isinstance(icon,str) and icon.lower().endswith('.dds') and (host/icon).is_file():
            item['icon']=file(host/icon)
    answer=dict(models=result,standalone=standalone,host=str(host),dest=dest)
    if (options['method']!='auxiliary' or options['trigger']!='technology' or
        not all(options.get(k) for k in ('add_models','add_icons','shield_host','shield_icons','shield_shared')) or
        any(options.get(k) for k in ('shield_game_models','shield_game_icons','debug_names','blank_designer','joint_medium_mask'))):
        return dict(answer,error='当前设置未采用 UTT 标准 E 导出')
    evidence={}
    try:out,rows=render(state,evidence=evidence)
    except (ValueError,AssertionError,KeyError,OSError) as exc:
        return dict(answer,error=str(exc) or '导出校验未通过')
    index={}
    for f,body in out.items():
        if f.suffix not in ('.txt','.asset','.gfx','.yml'):continue
        if f.suffix=='.yml' and 'simp_chinese' not in f.parts:continue
        for i,line in enumerate(body.splitlines(),1):
            for token in re.findall(r'\b[\w]+(?=\s*(?:=\s*\{|:0))|\bname\s*=\s*"[^"]+"',line):
                key=token.split('"')[1] if '"' in token else token
                index['interface' if f.suffix=='.gfx' else f.parent.as_posix(),key]=(f,i,line)
    def find(folder,key):
        hit=index.get((str(folder).replace(chr(92),'/'),key))
        if not hit:return None
        f,i,line=hit
        return dict(**file(Path(dest)/f if dest else f,i),code=line.strip())
    aliases={k:find(folder,k) for folder,k in index if folder.startswith('gfx/entities') and k.endswith('_entity')}
    for r in rows:
        alias=aliases.get(r['aliasname'])
        match=re.search(r'clone\s*=\s*"([^"]+)"',alias['code']) if alias else None
        clone=match[1] if match else r['m']
        output=dict(r,alias=alias,clone=clone,tech=find(tech_dir,r['te']) or lookup(tech_dir,r['te']),
            unlock=find(tech_dir,r['hidden']),base=find(eq_dir,r['k']),picker=find(eq_dir,r['grant']),
            loc=find('localisation/simp_chinese/replace',r['t']+'_'+r['nk']))
        if not output['picker'] and r['h']!=r['k']:
            family=r['k'].rsplit('_',1)[0]
            origin=r['grant'].replace(r['role'],family,1)
            output.update(picker=find(eq_dir,origin),origin=origin,
                          duplicate=find(eq_dir,r['role']) or lookup(eq_dir,r['role']))
        for field in ('production_gfx','gallery_gfx'):
            if not r.get(field):continue
            hit=find('interface',r[field])
            defs=evidence['definitions'].get(r[field].lower(),[])
            kind='新增'
            if defs:
                kind='覆盖' if hit else '引用'
                if not hit:
                    _,relative,line=defs[-1]
                    hit=file((Path(dest) if standalone and dest else host)/relative,line)
            output[field+'_file']=hit
            output[field+'_kind']=kind
        result[r['uid']]['targets'].append(output)
    for row in result.values():
        if row.get('chain') and not row['targets']:
            token=row['chain'][0]['name']
            f=pool/'hm_majors_icons_and_ships.txt'
            for i,line in enumerate(out.get(f,'').splitlines(),1):
                if token in line.split():
                    row['pool']=file(Path(dest)/f if dest else f,i)
                    break
    return answer
