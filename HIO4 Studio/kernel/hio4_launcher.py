"""Register only the current project's published package; never execute package scripts."""
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path
from hio4_builder import MODEL_PACK_DIR, MODEL_PACK_SUFFIX, digest


def documents_path():
    result=subprocess.run(['powershell.exe','-NoProfile','-Command',"[Console]::OutputEncoding=[System.Text.UTF8Encoding]::new();[Environment]::GetFolderPath('MyDocuments')"],capture_output=True,encoding='utf-8',timeout=15,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    value=result.stdout.strip()
    if result.returncode or not value:raise ValueError('无法读取 Windows 文档目录：'+result.stderr.strip())
    return Path(value)


def context(state,db_path):
    project=state['project'];prefix=project['file_prefix'];uid=project['project_uid']
    if not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]*',prefix) or not re.fullmatch(r'[a-fA-F0-9-]+',uid):raise ValueError('项目安装标识无效')
    output=Path(project.get('output_dir') or Path(db_path).parent/'published').resolve()
    target=documents_path()/'Paradox Interactive/Hearts of Iron IV/mod'/(prefix.upper()+'_'+uid.replace('-','')+'.mod')
    return output,target,'HIO4_MODEL_MANAGER_PROJECT='+uid


def published_descriptor(output,uid):
    try:manifest=json.loads((output/'mapping/build_manifest.json').read_text('utf-8'))
    except (OSError,ValueError):raise ValueError('当前输出目录没有已发布包，请先暂存生成并发布')
    if manifest.get('project_uid')!=uid:raise ValueError('输出目录属于其他项目')
    descriptor=output/'descriptor.mod'
    if not descriptor.is_file() or manifest.get('files',{}).get('descriptor.mod')!=digest(descriptor):raise ValueError('发布包描述文件已变化，请重新发布')
    return descriptor.read_text('utf-8-sig')


def owns_registration(previous, marker, uid):
    old = previous.decode('utf-8-sig') if previous is not None else None
    owned=old is not None and ('# '+marker) in old.splitlines()
    # The Paradox launcher rewrites .mod files and removes comments.
    if old is not None and not owned and 'HIO4_MODEL_MANAGER_PROJECT=' not in old:
        match=re.search(r'^\s*path\s*=\s*"([^"]+)"',old,re.M)
        if match:
            try:
                registered=json.loads((Path(match.group(1))/'mapping/build_manifest.json').read_text('utf-8'))
                owned=registered.get('project_uid')==uid
            except (OSError,ValueError):pass
    return owned


def write_registration(target, data):
    with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as temporary:
        backup = Path(temporary.name)
        temporary.write(data)
    try:
        os.replace(backup, target)
    finally:
        backup.unlink(missing_ok=True)


def launcher_action(state,db_path,action):
    output,target,marker=context(state,db_path)
    uid = state['project']['project_uid']
    companion_dir = output / MODEL_PACK_DIR
    companion_target = target.with_name(state['project']['file_prefix'].upper() + MODEL_PACK_SUFFIX
                                        + '_' + uid.replace('-', '') + '.mod')
    ready, reason = True, ''
    try:
        content = published_descriptor(output, uid)
        manifest = json.loads((output/'mapping/build_manifest.json').read_text('utf-8'))
        companion = manifest.get('model_pack')
        packages = {target: (output, content)}
        if companion:
            pack_manifest = companion_dir / 'mapping/build_manifest.json'
            if (companion.get('path') != MODEL_PACK_DIR or not pack_manifest.is_file()
                    or manifest['files'].get(f'{MODEL_PACK_DIR}/mapping/build_manifest.json') != digest(pack_manifest)):
                raise ValueError('模型整合包清单已变化，请重新发布')
            packages[companion_target] = (companion_dir, published_descriptor(companion_dir, uid))
    except ValueError as exc:
        ready, reason, packages = False, str(exc), {}

    targets = list(packages) if packages else [target]
    if action == 'launcher_uninstall' and companion_target not in targets and companion_target.is_file():
        targets.append(companion_target)
    originals = {item: item.read_bytes() if item.is_file() else None for item in targets}
    owned = {item: owns_registration(previous, marker, uid) for item, previous in originals.items()}
    conflicts = [item for item, previous in originals.items() if previous is not None and not owned[item]]
    if action=='launcher_status':
        return dict(published=ready,installed=all(owned.values()),conflict=bool(conflicts),
                    output_dir=str(output),registration=str(target),reason=reason)
    if conflicts:
        raise ValueError('启动器注册文件属于其他项目，未修改：'+str(conflicts[0]))
    if action=='launcher_install':
        if not ready:
            raise ValueError(reason)
        target.parent.mkdir(parents=True,exist_ok=True)
        changes = {}
        for item, (root, content) in reversed(tuple(packages.items())):
            content = re.sub(r'^\s*path\s*=.*(?:\r?\n|$)', '', content, flags=re.M)
            changes[item] = (content.rstrip()+'\n# '+marker+'\npath="'+root.as_posix()+'"\n').encode('utf-8')
        message = ('已注册模型整合包和兼容补丁。请重启启动器，将它们与宿主 Mod 加入播放集。'
                   if len(changes) > 1 else '已安装到启动器。请重启启动器，并将 Mod 添加到播放集。')
    elif action=='launcher_uninstall':
        changes = {item: None for item in targets if owned[item]}
        message='已从启动器卸载，发布文件和项目数据均保留。'
    else:raise ValueError('未知启动器操作')
    applied = []
    try:
        for item, data in changes.items():
            if data is None:
                item.unlink()
            else:
                write_registration(item, data)
            applied.append(item)
    except OSError:
        for item in reversed(applied):
            if originals[item] is None:
                item.unlink(missing_ok=True)
            else:
                write_registration(item, originals[item])
        raise
    return dict(message=message,registration=str(target),installed=action=='launcher_install')
