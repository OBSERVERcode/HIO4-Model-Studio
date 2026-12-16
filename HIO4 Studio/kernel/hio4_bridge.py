"""UTF-8 JSON IPC for the WPF client. Reuses the authoritative Python core.

One request per process; stdout is reserved for the response. No shell commands.
"""
from __future__ import annotations
import contextlib
import copy
import io
import json
import shutil
import sys
import tempfile
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent
# The bundled Windows interpreter also lists its installation's kernel in _pth.
# Keep the modules for the selected bridge together for staging and relocated apps.
sys.path.insert(0, str(ROOT))

from hio4_core import (open_db, load, initialize, save, calculate_numbers, validate,
                       record_build, undo, soft_delete_model, reorder_family)
from hio4_builder import build_stage, publish, rollback, digest, _safe_publish_path
from hio4_exchange import export_xlsx, preview_import, import_xlsx
from hio4_game import country_names, scan_equipment, country_flags
from hio4_symbols import model_labels
from hio4_physical import import_physical
from hio4_routes import resolve_route

def snapshot(db):
    state = load(db)
    root = state['project'].get('game_root', '')
    names = country_names(Path(root), 'simp_chinese', 'base') if root and Path(root).is_dir() else {}
    from hio4_catalog_export import visual_preview
    from hio4_defaults import preview
    defaults=preview(state)
    return {'chassis_preview':defaults,'visual_preview':visual_preview(state,defaults), 'state': state, 'numbers': calculate_numbers(state), 'errors': validate(state),
            'country_names': names, 'model_labels': model_labels(state, calculate_numbers(state)),
            'country_flags': country_flags(Path(root), {c.get('game_tag') for c in state['countries'] if c.get('game_tag')}) if root and Path(root).is_dir() else {},
            'builds': [dict(zip(('build_uid','revision','created_at'), r)) for r in db.execute(
                'SELECT build_uid,revision,created_at FROM builds ORDER BY rowid DESC LIMIT 100')]}

def resolve_publish_folder(project):
    parent=project.get('output_parent')
    if not parent:return
    import re
    version=project.get('publish_version') or '1.0.1'
    if not re.fullmatch(r'[0-9]+(?:\.[0-9]+){1,3}',version):raise ValueError('无效的 Mod 版本号')
    title=(project.get('mod_name') or project['name']).strip()
    folder=re.sub(r'[<>:"/\\|?*\x00-\x1f]', '-', title).rstrip('. ')
    if not folder or not Path(parent).is_absolute():raise ValueError('请选择有效的 Mod 输出父目录')
    target=Path(parent)/(folder+' v'+version)
    if target.resolve().parent!=Path(parent).resolve():raise ValueError('无效的 Mod 输出目录')
    project['output_dir']=str(target)
    project['publish_version']=version


def dispatch(q):
    from hio4_portable import transform
    q = transform(q)
    action = q['action']
    if action == 'asset_game_library':
        from hio4_game_library import library_query
        return library_query(q)
    if action in ('asset_scan', 'asset_detail', 'asset_export'):
        from hio4_asset_resources import asset_action
        return asset_action(q)
    if action == 'source_catalog':
        from hio4_source_catalog import catalog_source
        return catalog_source(q)
    if action == 'source_resolve':
        from hio4_source_graph import resolve_sources
        return resolve_sources(q['source_path'], q.get('dependency_roots', []), q['entries'])
    if action == 'source_build':
        from hio4_source_build import build_sources
        return build_sources(q)
    if action == 'source_scan':
        if q.get('entries'):
            from hio4_source_graph import resolve_sources
            return resolve_sources(q['source_path'], q.get('dependency_roots', []), q['entries'])
        from hio4_source_scan import scan_source
        return scan_source(q['source_path'], q.get('dependency_roots', []))
    path = Path(q['db']).resolve()
    if action=='find_utt':
        from hio4_portable import utt_root
        return {'path':utt_root()}
    if action=='seed_utt':
        # The server supplies a fresh path. Never write into a pre-existing project.
        sample=Path(__file__).resolve().parents[1]/'samples/utt.json'
        payload=sample.read_text('utf8')
        seed=json.loads(payload)
        if not seed.get('models') or seed['project'].get('utt_assignment_version')!=2:
            raise ValueError('Invalid UTT sample')
        path.parent.mkdir(parents=True,exist_ok=True)
        path.touch(exist_ok=False)
        db=open_db(path)
        try:
            with db:db.execute('INSERT INTO state VALUES(1,?)',(payload,))
            return {'created':True}
        finally:db.close()
    if action != 'init' and not path.is_file():
        raise ValueError('项目不存在，请先新建或打开项目')
    db = open_db(path)
    try:
        if action == 'model_preview':
            from hio4_mesh_preview import preview_model
            return preview_model(db,q)
        if action.startswith('preparation_'):
            from hio4_preparation import dispatch_preparation
            return dispatch_preparation(db,q)
        if action == 'init':
            initialize(db, q['name'], str(path.parent / (path.stem + '_published')))
        if action in ('init', 'load'):
            return snapshot(db)
        s = load(db)
        if action not in ('export', 'scan', 'route_inspect', 'route_discover', 'host_preview', 'host_review') and q.get('revision') != s['project']['revision']:
            raise ValueError('项目修订已变化，请刷新后重新操作')
        if action=='match_utt_icons':
            from hio4_utt_icon_match import trace,fill,bind_game_ships
            from hio4_portable import valid_utt
            options=s['project'].get('model_import') or {}
            root=options.get('host_path')
            if options.get('host_kind')!='utt' or not valid_utt(root) or s['project'].get('utt_assignment_version')!=2:
                raise ValueError('请在选择 Mod 中连接 UTT 3.0 目录')
            report=trace(s,root)
            count=fill(s,root,report)+bind_game_ships(s,s['project'].get('game_root'))
            if count:save(db,s,'UTT 原科技和生产图标匹配',q['revision'])
            return dict(project=snapshot(db),added=count)
        if action=='registration_tree':
            from hio4_registration_tree import plan
            resolve_publish_folder(s['project'])
            return plan(s)
        if action=='model_tech_choices':
            from hio4_tier_plan import editor_choices
            return editor_choices(s,q['model'])
        if action in ('host_preview', 'host_review'):
            from hio4_model_import import host_preview
            return host_preview(s['project'], q.get('options', s['project'].get('model_import')),
                                q.get('route', {}), q.get('service_year', 1990), review=action == 'host_review')
        if action in ('launcher_status','launcher_install','launcher_uninstall'):
            from hio4_launcher import launcher_action
            return launcher_action(s,path,action)
        if action == 'route_inspect':
            from hio4_routes import inspect_route
            return inspect_route(q['route'])
        if action in ('route_resolve', 'route_discover'):
            from hio4_routes import verify_position
            from hio4_preparation import route_source_roots
            route = q['route']
            roots = route_source_roots(db) if not route.get('official_catalog_key') else []
            return resolve_route(verify_position(route, s, roots))
        if action == 'delete_preview':
            from hio4_delete import cascade
            return cascade(s,q['scope'])
        if action == 'reorder_preview':
            draft = copy.deepcopy(s)
            family = next(f for f in draft['families'] if f['family_uid'] == q['uid'])
            group = [f for f in draft['families'] if all(f[k] == family[k] for k in ('country_uid', 'major_class', 'subrange'))]
            if family.get('sort_mode', 'auto') == 'auto':
                group.sort(key=lambda f: (f.get('sort_year_override') or f.get('first_service_year') or 10**9,
                                          f.get('same_year_order', 10**9), f.get('name_en', '').casefold(), f['family_uid']))
                for i, f in enumerate(group):
                    f['manual_order'] = i
            reorder_family(draft, q['uid'], q.get('before'))
            before, after = calculate_numbers(s), calculate_numbers(draft)
            return {'state': draft, 'changes': [{'uuid': k, 'before': before.get(k), 'after': after.get(k)}
                     for k in sorted(set(before) | set(after)) if before.get(k) != after.get(k)]}
        if action == 'preview':
            from hio4_family_sync import normalize_family_bases, sync_base_families
            from hio4_variant_names import sync_variant_names
            normalize_family_bases(q['state'],s)
            from hio4_visual_identity import reconcile_visuals
            reconcile_visuals(q['state'],s)
            from hio4_catalog_rules import merge_families
            from hio4_designation import normalize_labels
            normalize_labels(q['state'])
            sync_base_families(q['state'])
            merge_families(q['state'])
            sync_variant_names(q['state'])
            errors = validate(q['state'])
            if errors:
                raise ValueError('\n'.join(errors))
            before, after = calculate_numbers(s), calculate_numbers(q['state'])
            return {'changes': [{'uuid': k, 'before': before.get(k), 'after': after.get(k)}
                                for k in sorted(set(before) | set(after)) if before.get(k) != after.get(k)]}
        if action == 'physical_import':
            report = import_physical(s, q['paths'], ROOT.parent / 'data/library', q.get('name',''), q.get('usage','base'), q.get('config'))
            save(db, s, 'physical_import', q['revision'])
            return {'snapshot': snapshot(db), 'report': report}
        if action == 'save':
            if q['state']['project']['project_uid'] != s['project']['project_uid']:
                raise ValueError('不能替换项目身份')
            resolve_publish_folder(q['state']['project'])
            save(db, q['state'], q.get('label', 'wpf_edit'), q['revision'])
        elif action == 'delete':
            soft_delete_model(s, q['uid'])
            save(db, s, 'wpf_soft_delete', q['revision'])
        elif action == 'undo':
            undo(db)
        elif action == 'export':
            kind=q.get('kind','project')
            if kind not in ('project','routes','classification'):raise ValueError('Unknown report type')
            target = Path(q['path']) if q.get('path') else Path(s['project'].get('maintenance_output_dir') or path.parent / 'exports') / f'hio4-{kind}.xlsx'
            target = target.resolve()
            mod_dir = Path(s['project'].get('output_dir') or path.parent / 'published').resolve()
            if target.is_relative_to(mod_dir):
                raise ValueError('维护数据表目录不能放在 Mod 输出目录内')
            target.parent.mkdir(parents=True, exist_ok=True)
            if kind!='project':
                from hio4_exchange import export_report
                counts=export_report(s,target,kind,q.get('language','zh'))
                return {'path':str(target),'counts':counts}
            export_xlsx(s, target)
            return {'path': str(target)}
        elif action == 'import_preview':
            _, report = preview_import(s, Path(q['path']))
            return {'report': report, 'sha256': digest(Path(q['path']))}
        elif action == 'import':
            if digest(Path(q['path'])) != q['sha256']:
                raise ValueError('表格在预览后已变化，请重新预览')
            import_xlsx(db, Path(q['path']))
        elif action == 'scan':
            root = Path(s['project'].get('game_root') or '')
            if not (root / 'common/units/equipment').is_dir():
                raise ValueError('请在项目设置中指定游戏根目录')
            return {'rows': scan_equipment([root] + [Path(x['root_path']) for x in s['sources']
                   if x.get('kind') in ('mod', 'workshop') and x.get('root_path')])}
        elif action == 'build':
            current=(s['project'].get('model_import') or {}).get('package_mode','patch')
            if q.get('package_mode',current)!=current:
                raise ValueError('输出方式已变化，请刷新后再暂存生成')
            if s['project'].get('ui_test_only'):
                raise ValueError('此项目仅用于界面测试，禁止生成 Mod')
            target = Path(s['project'].get('output_dir') or path.parent / 'published').resolve()
            _safe_publish_path(s, target)
            if path.is_relative_to(target):
                raise ValueError('发布目录不能包含项目数据库')
            target.parent.mkdir(parents=True, exist_ok=True)
            stage = Path(tempfile.mkdtemp(prefix='.hio4_stage_', dir=target.parent))
            # build_stage requires a fresh directory.
            stage.rmdir()
            try:
                from hio4_visual_identity import reconcile_visuals
                reconcile_visuals(s)
                manifest = build_stage(s, stage)
            except Exception:
                if stage.exists():
                    shutil.rmtree(stage)
                raise
            old_file = target / 'mapping/build_manifest.json'
            old = json.loads(old_file.read_text('utf-8')) if old_file.exists() else {}
            oldfiles, files = old.get('files', {}), manifest['files']
            return {'stage': str(stage), 'target': str(target), 'manifest': manifest,
                    'overwrite_hash': digest(old_file) if old_file.is_file() else None,
                    'manifest_hash': digest(stage / 'mapping/build_manifest.json'),
                    'diff': {'added': sorted(set(files)-set(oldfiles)),
                             'removed': sorted(set(oldfiles)-set(files)),
                             'changed': sorted(k for k in set(files)&set(oldfiles) if files[k]!=oldfiles[k])},
                    'number_changes': {k: [old.get('numbers',{}).get(k), v] for k,v in manifest['numbers'].items()
                                       if old.get('numbers',{}).get(k)!=v}}
        elif action in ('publish', 'discard_stage'):
            stage = Path(q['stage']).resolve()
            target = Path(s['project'].get('output_dir') or path.parent / 'published').resolve()
            if stage.parent != target.parent or not stage.name.startswith('.hio4_stage_'):
                raise ValueError('无效的暂存目录')
            file = stage / 'mapping/build_manifest.json'
            manifest = json.loads(file.read_text('utf-8'))
            if manifest['project_uid'] != s['project']['project_uid']:
                raise ValueError('暂存包不属于此项目')
            if action == 'discard_stage':
                shutil.rmtree(stage)
                return {'discarded': True}
            if manifest['revision'] != s['project']['revision'] or digest(file) != q['manifest_hash']:
                raise ValueError('构建后输入或暂存清单已变化，请重新生成')
            for rel, expected in manifest['files'].items():
                f = (stage / rel).resolve()
                if not f.is_relative_to(stage) or not f.is_file() or digest(f) != expected:
                    raise ValueError('暂存包文件变化：' + rel)
            publish(s, stage, target, confirmed_manifest=q.get('overwrite_hash'))
            backup = path.parent / 'backups' / ('project_' + str(uuid.uuid4()) + '.sqlite')
            record_build(db, manifest, backup)
        elif action == 'rollback':
            rollback(s, Path(s['project'].get('output_dir') or path.parent / 'published'))
        else:
            raise ValueError('未知操作：' + action)
        return snapshot(db)
    finally:
        db.close()

def main():
    sys.stdin.reconfigure(encoding='utf-8')
    sys.stdout.reconfigure(encoding='utf-8')
    try:
        request = json.load(sys.stdin)
        with contextlib.redirect_stdout(io.StringIO()):
            result = dispatch(request)
        response = {'ok': True, 'result': result}
    except Exception as e:
        response = {'ok': False, 'error': str(e), 'type': type(e).__name__}
    print(json.dumps(response, ensure_ascii=False))

if __name__ == '__main__':
    main()
