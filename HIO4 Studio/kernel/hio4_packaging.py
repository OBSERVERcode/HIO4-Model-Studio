"""Assemble a single overlay or a local snapshot of the gameplay host."""
from pathlib import Path
import shutil
from hio4_source_graph import iter_source_files
from hio4_source_scan import fields, parse
from hio4_model_import import EquipmentHost

CONTENT = set('common events gfx history interface localisation sound music map portraits fonts tutorial bookmarks decisions country_flags scripted_localisation'.split())


def package_host(project, options, stage, ownership, dependencies, bindings):
    from hio4_builder import digest
    names = set(dependencies)
    names.update(name for binding in bindings for name in binding.get('template', {}).get('dependencies', []))
    if options['package_mode'] == 'patch':
        return sorted(names), ''
    if options['host_kind'] == 'vanilla':
        if names:
            raise ValueError('独立版仍引用其他 Mod，请选择正确宿主或补丁模式：'+str(sorted(names)))
        return [], ''
    host = EquipmentHost(project.get('game_root'), options)
    if host.dependency_issues:
        raise ValueError('独立版宿主依赖未解析：'+str(host.dependency_issues))
    files, masks = {}, set()
    for root in host.roots:
        if root == host.game:
            continue
        if stage.resolve().is_relative_to(root):
            raise ValueError('独立版暂存目录不能位于宿主内')
        nodes = parse((root/'descriptor.mod').read_text('utf-8-sig'))
        names.difference_update(fields(nodes,'name'))
        for mask in fields(nodes, 'replace_path'):
            mask = mask.replace(chr(92),'/').strip('/')
            if not mask or '..' in mask or any(c in mask for c in '"\r\n'):
                raise ValueError('宿主 replace_path 无效')
            masks.add(mask)
            files = {k:v for k,v in files.items() if k != mask.lower() and not k.startswith(mask.lower()+'/')}
        for folder in root.iterdir():
            if not folder.is_dir() or folder.name.lower() not in CONTENT:
                continue
            for path in iter_source_files(folder,root):
                if path.suffix.lower() in {'.exe','.cmd','.ps1','.dll','.bat','.vbs','.lnk','.py','.js'}:
                    continue
                rel = path.relative_to(root).as_posix()
                files[rel.lower()] = (rel, path)
    if names:
        raise ValueError('独立版仍有未合并的定位依赖：'+str(sorted(names)))
    generated = {s.lower() for s in ownership}
    for key, (rel,path) in files.items():
        if key in generated:
            continue
        target = stage/rel
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(path,target)
        ownership[rel] = digest(target)
    return [], ''.join(f'replace_path="{mask}"\n' for mask in sorted(masks))
