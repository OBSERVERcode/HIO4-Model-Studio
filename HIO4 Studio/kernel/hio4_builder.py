"""Staged package builder using the verified GEO compiler and direct ship pool.

The legacy adapter intentionally accepts only registered, closed source chains.
Unsupported templates fail before publication instead of producing partial mods.
"""
from __future__ import annotations

import csv
from datetime import datetime
import hashlib
import importlib.util
import json
import os
import re
import shutil
import tempfile
from pathlib import Path

from hio4_core import calculate_numbers, validate
from hio4_symbols import semantic_stem, author_namespace, localized_name

WORKSPACE = Path(__file__).resolve().parents[2] / 'deps'
COMPILER = WORKSPACE / "GEO5.0/automation/geo_compiler.py"
NAVAL_SOURCE = WORKSPACE / "GEO 3.0/mod_usa_geo_ship_role_proxy_v23"
LAND_AIR_PROBE = WORKSPACE / "GEO5.0/tests/GEO5_FULL_LAND_AIR_USA"
NAVAL_KEYS = {"ship_hull_heavy", "ship_hull_cruiser", "ship_hull_carrier", "ship_hull_light", "ship_hull_submarine"}
MODEL_PACK_DIR = "model_pack"
MODEL_PACK_SUFFIX = "_MODELS"


class _Utf8StagingPath(type(Path())):
    """Legacy temporary CMD files are discarded; allow Unicode project titles there.

    Preserve the verified compiler and its game/localisation bytes unchanged.
    The manager writes the final UTF-8 installers separately.
    """
    def write_text(self, data, encoding=None, errors=None, newline=None):
        return super().write_text(data, encoding='utf-8' if encoding == 'ascii' else encoding,
                                  errors=errors, newline=newline)


def _legacy_compiler():
    spec = importlib.util.spec_from_file_location("geo_verified_compiler", COMPILER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    legacy_check = module.check_manifest
    def check_stable_manifest(country, models, roles):
        # Only adapt the legacy naming contract. All source-chain/game checks remain.
        problems = legacy_check(country, models, roles)
        for row in models:
            if row.get('country') != country.get('country') or row.get('enabled','').lower() != 'yes':continue
            # Accept the current semantic stem while retaining all source/role/range checks.
            current_pattern = (re.escape(row.get('target_id','')) + r'_[A-Za-z][A-Za-z0-9_]*_' +
                               re.escape(country.get('country','')) + r'_[A-Za-z][A-Za-z0-9_]*')
            if re.fullmatch(current_pattern, row.get('target_stem','')) or re.fullmatch(r'[A-Za-z][A-Za-z0-9_]*_[0-9a-f]{32}', row.get('target_stem','')):
                message = f"{row['target_id']}: target stem does not match ID and country"
                problems = [p for p in problems if p != message]
        return problems
    module.check_manifest = check_stable_manifest
    def equipment_blocks(text):
        result={}
        for match in re.finditer(r'(?m)^\s*([A-Za-z][A-Za-z0-9_]*_equipment)\s*=\s*\{',text):
            key=match.group(1)
            if key in result:raise ValueError(f'Duplicate equipment: {key}')
            result[key]=module.balanced(text,match.start())
        return result
    def variant_blocks(text):
        result={}
        for match in re.finditer(r'\bcreate_equipment_variant\s*=\s*\{',text):
            block=module.balanced(text,match.start())
            typed=re.search(r'\btype\s*=\s*([A-Za-z][A-Za-z0-9_]*_equipment)\b',block)
            if typed:result.setdefault(typed.group(1),block.strip())
        return result
    module.equipment_blocks=equipment_blocks
    module.variant_blocks=variant_blocks
    return module


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _inside(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


def _safe_publish_path(state: dict, output: Path) -> None:
    resolved = output.resolve()
    if not str(resolved).isascii():
        raise ValueError("Mod 输出完整路径必须使用英文字符；请将交接包或输出目录移到英文路径")
    protected = [WORKSPACE, WORKSPACE / "GEO5.0", WORKSPACE / "GEO5.0/GEO5_USA",
                 WORKSPACE / "GEO5.0/tests", WORKSPACE / "GEO5.0/generated", NAVAL_SOURCE]
    game = state["project"].get("game_root")
    if game:
        protected.append(Path(game))
    for source in state["sources"]:
        if source.get("root_path"):
            protected.append(Path(source["root_path"]))
    if any(resolved == p.resolve() for p in protected):
        raise ValueError(f"发布目标是受保护目录: {resolved}")
    if any(_inside(resolved, p) for p in protected if p != WORKSPACE and p.name not in ("generated", "tests")):
        raise ValueError(f"发布目标位于源包、游戏或成功基线内: {resolved}")
    if resolved == Path(resolved.anchor):
        raise ValueError("不能发布到磁盘根目录")


def _load_legacy_tables(g):
    tables = g.workbook_rows(g.DEFAULT_BOOK)
    return {r["role"]: r for r in tables["Roles"]}


def _land_air_72_rows() -> dict:
    with (LAND_AIR_PROBE / "mapping/test_results.csv").open(encoding="utf-8-sig", newline="") as stream:
        return {row["role"]: row for row in csv.DictReader(stream)}


def _extract_block(g, text: str, key: str) -> str:
    match = re.search(r"(?m)^\s*" + re.escape(key) + r"\s*=\s*\{", text)
    if not match:
        raise ValueError(f"已测入口缺少配置块: {key}")
    return g.balanced(text, match.start())


def _build_land_air_72(g, state: dict, numbers: dict, item: tuple, country: dict,
                       source: dict, legacy_roles: dict, stage: Path, ownership: dict) -> None:
    """Use one V14 resource closure and the exact tested 72-route config blocks."""
    model, route, deployment = item
    from hio4_routes import validate_template_fields
    validate_template_fields(route)
    templates = _land_air_72_rows()
    probe_role = route.get("probe_role") or route.get("archetype")
    if probe_role not in templates:
        raise ValueError(f"{model['model_uid']}: 72 入口模板中没有 {probe_role}")
    template = templates[probe_role]
    if route.get("archetype") != template["archetype"] or route.get("sprite") != template["sprite"]:
        raise ValueError(f"{model['model_uid']}: 路线原型或 sprite 与已测模板不一致")
    base_role = model.get("source_route_role", "MBT")
    if base_role not in legacy_roles:
        raise ValueError(f"{model['model_uid']}: 资源链基础路线 {base_role} 不在成功编译表")
    ident = numbers[model["model_uid"]]
    stem = semantic_stem(model, ident, country['source_tag'], base_role)
    prefix = f"{state['project']['file_prefix']}_{ident.lower()}_{deployment['game_tag'].lower()}"
    source_path = Path(source["root_path"]).resolve()
    if not source_path.is_dir() or not _inside(source_path, WORKSPACE):
        raise ValueError(f"{model['model_uid']}: 72 入口需要工作区内已核实的 V14 成功源包")
    input_country = {"country": country["source_tag"], "game_tag": deployment["game_tag"],
                     "source_package": source_path.relative_to(WORKSPACE).as_posix(), "output_prefix": prefix,
                     "mod_name": (state["project"].get("mod_name") or state["project"]["name"]), "version": "1.0",
                     "supported_version": source.get("supported_version", "*"),
                     "range_start": str(country["range_start"]), "range_end": str(country["range_end"])}
    input_model = {"country": country["source_tag"], "enabled": "yes", "target_id": ident,
                   "target_stem": stem, "source_id": model["legacy_source_id"],
                   "source_stem": model["legacy_source_stem"], "source_entity": model.get("source_entity", ""),
                   "source_mesh": model.get("source_mesh", ""), "role": base_role,
                   "archetype": legacy_roles[base_role]["archetype"]}
    year = next(family['first_service_year'] for family in state['families'] if family['family_uid'] == model['family_uid'])
    for language in ('en', 'zh'):
        input_model['name_' + language] = localized_name(
            model, country['source_tag'], language, year=year, options=state['project'].get('model_import'))
    with tempfile.TemporaryDirectory(prefix="hio4_route72_") as temp:
        package = g.compile_country(input_country, [input_model], legacy_roles, _Utf8StagingPath(temp))
        probe_equipment = g.read_texts(sorted((LAND_AIR_PROBE / "common/units/equipment").glob("*.txt")))
        probe_events = g.read_texts(sorted((LAND_AIR_PROBE / "events").glob("*.txt")))
        equipment = _extract_block(g, probe_equipment, template["equipment"])
        effect = next((g.balanced(probe_events, m.start()) for m in re.finditer(r"create_equipment_variant\s*=\s*\{", probe_events)
                       if re.search(r"\btype\s*=\s*" + re.escape(template["equipment"]) + r"\b", g.balanced(probe_events, m.start()))), None)
        if effect is None:
            raise ValueError(f"72 入口缺少事件模块组合: {probe_role}")
        probe_stem = template["equipment"][:-len("_equipment")]
        equipment = equipment.replace(probe_stem, stem)
        equipment = re.sub(r"\bvisual_level\s*=\s*\d+", f"visual_level = {ident[1:]}", equipment)
        from hio4_years import service_year
        family = next(f for f in state['families'] if f['family_uid']==model['family_uid'])
        equipment = re.sub(r'\byear\s*=\s*\d+', 'year = '+str(service_year(family)), equipment)
        effect = effect.replace(probe_stem, stem)
        alias = f'{template["sprite"]}_{ident[1:]}_entity'
        entities_file = package / f"gfx/entities/zz_{prefix}.asset"
        entities = g.named_blocks(entities_file.read_text(encoding="utf-8-sig"), "entity")
        old_alias = f'{legacy_roles[base_role]["visual_alias_pattern"].split("_<")[0]}_{ident[1:]}_entity'
        entities.pop(old_alias, None)
        entities_file.write_text("\n\n".join(entities.values()) + f'\nentity = {{ name = "{alias}" clone = "{stem}_entity" }}\n', encoding="utf-8")
        equipment_file = package / f"common/units/equipment/zz_{prefix}.txt"
        equipment_file.write_text("equipments = {\n" + equipment + "\n}\n", encoding="utf-8")
        events_file = package / f"events/{prefix}_variants.txt"
        events = events_file.read_text(encoding="utf-8")
        matches = list(re.finditer(r"create_equipment_variant\s*=\s*\{", events))
        for match in reversed(matches):
            old = g.balanced(events, match.start())
            events = events[:match.start()] + effect + events[match.start() + len(old):]
        events_file.write_text(events, encoding="utf-8")
        # Several entries may share one physical model directory while their
        # animation declaration symbols differ after semantic renumbering.
        for animation_file in package.rglob('animations.asset'):
            animation_file.rename(animation_file.with_name(f'animations_{prefix}.asset'))
        if alias not in entities_file.read_text(encoding="utf-8") or stem + "_equipment" not in events_file.read_text(encoding="utf-8"):
            raise ValueError(f"{model['model_uid']}: 路线模板替换后引用不完整")
        _copy_tree(package, stage, ownership)


def _copy_tree(source: Path, target: Path, ownership: dict, *, include=None):
    for file in sorted(source.rglob("*")):
        if not file.is_file() or file.name in ("install.cmd", "uninstall.cmd", "register-mod.ps1", "descriptor.mod", "README.md") or "mapping" in file.relative_to(source).parts:
            continue
        relative = file.relative_to(source).as_posix()
        if include is not None and not include(relative):
            continue
        destination = target / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        sha = digest(file)
        if destination.exists():
            if digest(destination) != sha:
                raise ValueError(f"输出路径内容冲突: {relative}")
        else:
            shutil.copy2(file, destination)
        ownership[relative] = sha


def _copy_direct_source(g, source: Path, rows: list[tuple[dict, dict, dict]], stage: Path,
                        ownership: dict, file_prefix: str, numbers: dict):
    """Extract selected source entities and build country/archetype pools."""
    entities = g.named_blocks(g.read_texts(sorted((source / "gfx/entities").glob("*.asset"))), "entity")
    meshes = g.named_blocks(g.read_texts(sorted((source / "gfx/entities").glob("*.gfx"))), "pdxmesh")
    selected_entities = {}
    selected_meshes = {}
    pools = {}
    for model, route, deployment in rows:
        key = route.get("archetype", "")
        if route.get("kind") != "direct_pool" or (route.get("adapter") == "v23_naval_direct" and key not in NAVAL_KEYS):
            raise ValueError(f"{model['model_uid']}: 直接池原型不受模板支持")
        entity = model.get("source_entity")
        if entity not in entities:
            raise ValueError(f"{model['model_uid']}: v23 源 Entity 不存在: {entity}")
        pending = [entity]
        while pending:
            candidate = pending.pop()
            if candidate in selected_entities:
                continue
            block = entities[candidate]
            selected_entities[candidate] = block
            pending.extend(ref for ref in re.findall(r'\bclone\s*=\s*"([^"]+)"', block) if ref in entities)
        for mesh in {name for block in selected_entities.values() for name in re.findall(r'\bpdxmesh\s*=\s*"([^"]+)"', block)}:
            if mesh not in meshes:
                raise ValueError(f"{entity}: pdxmesh 缺失: {mesh}")
            selected_meshes[mesh] = meshes[mesh]
        tag = deployment["game_tag"]
        pool = pools.setdefault((tag, key), [])
        icon = route.get("icon_gfx") or model.get("icon_gfx")
        if not icon:
            raise ValueError(f"{model['model_uid']}: 成功池模板要求明确 icon GFX")
        candidate = entity
        if model.get('technical_stem'):
            candidate = model["technical_stem"] + "_entity"
            declaration = f'entity = {{ name = "{candidate}" clone = "{entity}" }}'
            if candidate != entity:
                if candidate in entities or candidate in selected_entities and selected_entities[candidate] != declaration:
                    raise ValueError(f'作者语义名称冲突: {candidate}')
                selected_entities[candidate] = declaration
        pool.append((candidate, icon, int(route.get("weight", 1234))))
    for declaration in selected_meshes.values():
        paths = re.findall(r'\b(?:file|diffuse|normal|specular)\s*=\s*"([^"]+)"', declaration)
        for path_text in paths:
            relative = Path(path_text.replace("/", os.sep))
            if relative.is_absolute() or ".." in relative.parts:
                raise ValueError(f"不安全的资源路径: {path_text}")
            origin = source / relative
            if not origin.is_file():
                raise ValueError(f"来源资源缺失: {origin}")
            # The mesh's folder also contains animation declarations and DDS
            # names stored inside the binary mesh. Preserve that known closure.
            for resource in origin.parent.iterdir():
                if not resource.is_file():
                    continue
                if resource.suffix.lower() in ('.obj', '.glb', '.gltf', '.mtl', '.bin'):
                    continue  # Preview interchange assets are not game resources.
                member = resource.relative_to(source)
                destination = stage / member
                destination.parent.mkdir(parents=True, exist_ok=True)
                if destination.exists() and digest(destination) != digest(resource):
                    raise ValueError(f"海军资源路径冲突: {member}")
                if not destination.exists():
                    shutil.copy2(resource, destination)
                ownership[member.as_posix()] = digest(resource)
    asset = stage / f"gfx/entities/zz_{file_prefix}_direct.asset"
    gfx = stage / f"gfx/entities/zz_{file_prefix}_direct.gfx"
    asset.parent.mkdir(parents=True, exist_ok=True)
    asset.write_text("\n\n".join(selected_entities.values()) + "\n", encoding="utf-8", newline="\n")
    gfx.write_text("objectTypes = {\n" + "\n\n".join(selected_meshes.values()) + "\n}\n", encoding="utf-8", newline="\n")
    ownership[asset.relative_to(stage).as_posix()] = digest(asset)
    ownership[gfx.relative_to(stage).as_posix()] = digest(gfx)
    by_tag = {}
    for (tag, archetype), entries in pools.items():
        by_tag.setdefault(tag, []).append((archetype, entries))
    for tag, archetypes in by_tag.items():
        path = stage / f"gfx/interface/equipmentdesigner/graphic_db/{file_prefix}_{tag.lower()}_models.txt"
        path.parent.mkdir(parents=True, exist_ok=True)
        lines = [f"{tag} = {{"]
        for archetype, entries in sorted(archetypes):
            lines.append(f"  {archetype} = {{")
            for entity, icon, weight in entries:
                lines.append(f"    pool = {{ weight = {weight} icons = {{ {icon} }} models = {{ {entity} }} }}")
            lines.append("  }")
        lines.append("}")
        path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
        ownership[path.relative_to(stage).as_posix()] = digest(path)


def _build_icons(state: dict, stage: Path, ownership: dict, sources: dict, auto_targets: dict,
                 model_stage: Path, model_ownership: dict, host_archetypes=None, effective_derived=None, icon_targets=None) -> list[str]:
    from hio4_chassis_icons import ChassisIcons, icon_modes
    from hio4_import_defaults import ICON_DEFAULT, ICON_EXTRA
    from hio4_source_icons import designer_icon_name
    pools = {False: {}, True: {}}
    sprites = {False: [], True: []}
    resources = {r['resource_uid']:r for r in state['resources']}
    families = {f['family_uid']:f for f in state['families'] if not f.get('deleted')}
    base_families = {m['family_uid'] for m in state['models'] if m.get('is_base') and not m.get('deleted')}
    game_root = Path(state["project"].get("game_root") or "")
    chassis_icons = None
    icon_audit = []
    from hio4_model_import import import_settings
    options = import_settings(state['project'].get('model_import'))
    shield_icons = options['shield_icons'] or options['shield_game_icons']
    masks = []
    if shield_icons:
        chassis_icons = ChassisIcons(state['project'], effective_derived)
        if 'mapping/model_import.json' in ownership:
            audit = json.loads((stage/'mapping/model_import.json').read_text('utf-8'))
            targets = audit['registrations'] + [row for row in audit.get('shield_targets', [])
                                                if row['archetype'] == 'modern_tank_chassis']
            masks = [dict(game_tag=row['tag'],equipment=row['equipment'],archetype=row['archetype'])
                     for row in targets
                     if row['archetype'] in options.get('icon_mask_families', [row['archetype']])]
    explicit_icons={(i.get("game_tag"),i.get("archetype"),i.get("equipment")) for i in state["icons"]
                    if i.get("enabled",True) and i.get("default_for_chassis")}
    for icon in state["icons"]:
        if not icon.get("enabled", True):
            continue
        add_to_pool, set_default = icon_modes(icon)
        tech_icon = icon.get('technology_icon', False)
        derived_icon = icon.get('derived_icon', set_default)
        bind = set_default or tech_icon or derived_icon
        if not shield_icons and (not options['add_icons'] or not (add_to_pool or bind)):
            continue
        archetype = icon.get("archetype", "")
        automatic = bool(icon.get('auto_binding'))
        if automatic:
            tags = sorted(auto_targets.get((icon['model_uid'], archetype), ()))
            if not tags:
                continue
        else:
            tags = [icon.get("game_tag", "")]
        auto_default=automatic and add_to_pool and options.get('add_models',True) and options.get('method')!='chassis_pool' and any(
            (icon_targets or {}).get((icon.get('model_uid'),tag,archetype),{}).get('primary') for tag in tags)
        bind=bind or auto_default
        exact = shield_icons or 'add_to_pool' in icon or bind
        if exact and chassis_icons is None:
            chassis_icons = ChassisIcons(state["project"], effective_derived)
        if not exact:
            archetype = (host_archetypes or {}).get(archetype, archetype)
        if any(not re.fullmatch(r"[A-Z0-9_]+", tag) for tag in tags) or not re.fullmatch(r"[A-Za-z0-9_]+", archetype):
            raise ValueError(f"Icon {icon['icon_uid']}: 目标国家或装备键无效")
        if not options['add_icons'] or not (add_to_pool or bind):
            from hio4_years import service_year
            target = chassis_icons.resolve(archetype, service_year(families.get(icon.get('family_uid')) or icon))
            masks.extend(dict(game_tag=tag, **target) for tag in tags)
            continue
        resource = resources.get(icon.get('resource_uid'))
        value = icon.get("gfx_name") or (resource['relative_path'] if resource else icon.get("relative_path"))
        if not value:
            raise ValueError(f"Icon {icon['icon_uid']}: 缺少原 GFX 名或路径")
        texture = None
        if value.lower().startswith("gfx/"):
            relative = Path(value.replace("/", os.sep))
            if ".." in relative.parts or relative.suffix.lower() != ".dds":
                raise ValueError(f"Icon {icon['icon_uid']}: 图标路径无效")
            source = sources.get((resource or icon).get("source_uid"), {})
            origin = Path(source.get("root_path", "")) / relative if source else Path()
            output_relative = relative
            from hio4_game_library import installed_root
            native = installed_root(game_root, origin) if source and origin.is_file() else None
            host_reference = bool(native or (exact and source and origin.is_file() and
                                  origin.resolve() == (chassis_icons.host.root / relative).resolve()))
            if icon.get('auto_binding') and not host_reference:
                slug = icon['icon_uid'].replace('-', '')
                if not re.fullmatch(r'[a-fA-F0-9]{32}', slug):
                    raise ValueError(f"Icon {icon['icon_uid']}: 自动图标标识无效")
                if not source or not origin.resolve().is_relative_to(Path(source['root_path']).resolve()):
                    raise ValueError(f"Icon {icon['icon_uid']}: 图标路径超出来源目录")
                output_relative = Path('gfx/interface/equipmentdesigner/hio4_imported') / (slug + '.dds')
            if origin.is_file():
                if resource and digest(origin) != resource.get('sha256'):
                    raise ValueError(f"Icon {icon['icon_uid']}: 入库资源校验失败")
                if not host_reference:
                    resource_stage, resource_ownership = (model_stage, model_ownership) if icon.get('auto_binding') else (stage, ownership)
                    target = resource_stage / output_relative
                    target.parent.mkdir(parents=True, exist_ok=True)
                    if target.is_file() and digest(target) != digest(origin):
                        raise ValueError(f"图标原路径内容冲突: {relative}")
                    if not target.is_file():
                        shutil.copy2(origin, target)
                    resource_ownership[output_relative.as_posix()] = digest(origin)
            elif icon.get('auto_binding') or not (game_root / relative).is_file():
                raise ValueError(f"Icon {icon['icon_uid']}: 源包与游戏均缺少 {relative}")
            texture = output_relative.as_posix()
            if resource:
                # Match the in-game verified GEO icon chain for imported DDS files.
                value = designer_icon_name(state["project"]["file_prefix"], icon)
                sprites[automatic].append(f'  spriteType = {{ name = "{value}" texturefile = "{output_relative.as_posix()}" legacy_lazy_load = no }}')
            else:
                value = relative.as_posix()
        elif not re.fullmatch(r"GFX_[A-Za-z0-9_]+", value):
            raise ValueError(f"Icon {icon['icon_uid']}: 非法 GFX 名 {value}")
        family = families.get(icon.get('family_uid')) if icon.get('family_uid') else None
        if icon.get('family_uid') and not family:
            raise ValueError(f"Icon {icon['icon_uid']}: 关联的基础型号家族不存在")
        if family and icon['family_uid'] not in base_families:
            raise ValueError(f"Icon {icon['icon_uid']}: 关联的家族缺少基础型号")
        from hio4_years import service_year
        year = service_year(family if family else icon)
        # Only concrete icon pools get explicit icon priority. Keep legacy pool semantics.
        for tag in tags:
            selected=(icon_targets or {}).get((icon.get('model_uid'),tag,archetype))
            target=chassis_icons.resolve(selected['equipment'],selected['year']) if exact and selected and selected.get('equipment') else (
                chassis_icons.resolve(archetype, year) if exact else None)
            follow=bool(auto_default and selected and selected.get('primary') and target
                        and (tag,archetype,target['equipment']) not in explicit_icons)
            production=set_default or follow
            priority=(ICON_DEFAULT if icon.get('prefer_pool_icon', production) else ICON_EXTRA) if exact and add_to_pool else None
            if add_to_pool:
                pool_tag = 'default' if tag == 'GEN' and target else tag
                pools[automatic].setdefault((pool_tag, target['equipment'] if target else archetype), []).append((value, year, priority))
            if (production or derived_icon or tech_icon) and not texture:
                raise ValueError(f"Icon {icon['icon_uid']}: 底盘默认图标需要可读取的 DDS 资源")
            names = chassis_icons.set_default(tag,target,texture,production,derived_icon,tech_icon) if production or derived_icon or tech_icon else []
            if target:
                icon_audit.append(dict(icon_uid=icon['icon_uid'], game_tag=tag, service_year=year,
                                       **target, add_to_pool=add_to_pool, icons_weight=priority, default_sprites=names, texture=texture))
    for automatic, root, tracked in ((False, stage, ownership), (True, model_stage, model_ownership)):
        suffix = 'auto_icons' if automatic else 'icons'
        by_tag = {}
        for (tag, archetype), values in pools[automatic].items():
            by_tag.setdefault(tag, []).append((archetype, values))
        for tag, entries in by_tag.items():
            path = root / f"gfx/interface/equipmentdesigner/graphic_db/{state['project']['file_prefix']}_{tag.lower()}_{suffix}.txt"
            path.parent.mkdir(parents=True, exist_ok=True)
            lines = [f"{tag} = {{"]
            for archetype, values in sorted(entries):
                lines.append(f"  {archetype} = {{")
                for value, weight, priority in sorted(values, key=lambda item: item[2] == ICON_DEFAULT):
                    score = '' if priority is None else f' icons_weight = {priority}'
                    lines.append(f"    pool = {{ weight = {weight}{score} icons = {{ {value} }} }}")
                lines.append("  }")
            lines.append("}")
            with path.open('x', encoding='utf-8', newline='\n') as output:
                output.write('\n'.join(lines) + '\n')
            tracked[path.relative_to(root).as_posix()] = digest(path)
        if sprites[automatic]:
            path = root / 'interface' / f"{state['project']['file_prefix']}_{suffix}.gfx"
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open('x', encoding='utf-8', newline='\n') as output:
                output.write('spriteTypes = {\n' + '\n'.join(sprites[automatic]) + '\n}\n')
            tracked[path.relative_to(root).as_posix()] = digest(path)
    if not chassis_icons:
        return []

    def write(relative, data):
        target = stage / relative
        if target.exists() and relative not in ownership:
            raise ValueError('默认图标输出路径已有其他文件：' + relative)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        ownership[relative] = digest(target)

    if shield_icons:
        populated = {key for pool in pools.values() for key in pool}
        chassis_icons.shield(stage, icon_audit + masks, write, populated)
    chassis_icons.emit_defaults(stage, state['project']['file_prefix'], write)
    write('mapping/chassis_icons.json', json.dumps(icon_audit, ensure_ascii=False, indent=2).encode('utf-8'))
    return [chassis_icons.host.name] if chassis_icons.host.name else []


def runtime_numbers(state, display_numbers):
    # Runtime aliases use the semantic country-range number, not the internal registry ID.
    # Keep UUIDs and frozen semantic stems intact.
    numbers = {}
    country_by_uid={c['country_uid']:c for c in state['countries']}
    family_by_uid={f['family_uid']:f for f in state['families']}
    for model in state['models']:
        uid=model['model_uid']
        if uid not in display_numbers:continue
        match=re.match(r'^([A-Z]+)(\d+)_',model.get('technical_stem',''))
        country=country_by_uid[family_by_uid[model['family_uid']]['country_uid']]
        if match and country['range_start']<=int(match.group(2))<=country['range_end']:
            numbers[uid]=match.group(1)+match.group(2)
        else:numbers[uid]=display_numbers[uid]
    return numbers


def build_stage(state: dict, stage: Path) -> dict:
    from hio4_routes import export_routes
    import copy
    from hio4_numbering import freeze_symbols
    from hio4_bindings import sync_bindings
    state = freeze_symbols(sync_bindings(export_routes(copy.deepcopy(state))))
    errors = validate(state)
    missing=[m for m in state['models'] if m.get('host_unmapped') and m.get('enabled') and not m.get('deleted')]
    if missing:
        errors.append(f"当前宿主有 {len(missing)} 个已启用型号缺少定位映射，请在现实定位中补充或切换宿主")
    if errors:
        raise ValueError("\n".join(errors))
    if any(stage.iterdir()) if stage.exists() else False:
        raise ValueError("暂存目录必须为空")
    stage.mkdir(parents=True, exist_ok=True)
    display_numbers = calculate_numbers(state)
    numbers = runtime_numbers(state, display_numbers)
    model_index = {m["model_uid"]: m for m in state["models"]}
    routes = {r["route_uid"]: r for r in state["routes"]}
    families = {f["family_uid"]: f for f in state["families"]}
    countries = {c["country_uid"]: c for c in state["countries"]}
    sources = {s["source_uid"]: s for s in state["sources"]}
    appearances = {a["appearance_uid"]: a for a in state["appearances"]}
    selected = []
    enabled_ids = {m["model_uid"] for m in state["models"] if m.get("enabled") and not m.get("deleted")}
    deployed_ids = {d["model_uid"] for d in state["deployments"] if d.get("enabled", True)}
    if enabled_ids - deployed_ids:
        raise ValueError("已启用型号缺少接收国家绑定: " + ", ".join(sorted(enabled_ids - deployed_ids)))
    for deployment in state["deployments"]:
        model = model_index[deployment["model_uid"]]
        if model.get("enabled") and not model.get("deleted") and deployment.get("enabled", True):
            if model["model_uid"] not in numbers:
                raise ValueError(f"{model['model_uid']}: 已启用但没有正式编号")
            appearance = appearances.get(model.get("appearance_uid"), {})
            if appearance.get('resource_status')=='needs_metadata':
                raise ValueError(f"{model['model_uid']}: 物理模型缺少可确定的材质或动画状态配置，请补充原始声明目录")
            if any(appearance.get(field) for field in ("inherits_uid", "mesh_override", "texture_overrides", "animation_overrides", "attachment_uids")):
                raise ValueError(f"{model['model_uid']}: 当前适配器尚不能生成外观覆盖或附件配置")
            if any(a.get("appearance_uid") == model.get("appearance_uid") for a in state["attachments"]):
                raise ValueError(f"{model['model_uid']}: 附件绑定尚未接入生成器")
            selected.append((model, routes[model["route_uid"]], deployment))
    from hio4_model_import import import_settings
    settings = import_settings(state['project'].get('model_import'))
    joint = settings['joint_medium_mask'] or (settings['designer_scope'] != 'selected'
            and (settings['shield_game_icons'] or settings['shield_icons']))
    if not selected and not joint and not any(i.get('enabled', True) and not i.get('auto_binding') and
                                (i.get('add_to_pool', True) or i.get('default_for_chassis') or i.get('technology_icon') or i.get('derived_icon')
                                 or any((state['project'].get('model_import') or {}).get(k) for k in ('shield_icons','shield_game_icons'))) for i in state['icons']):
        raise ValueError("没有已启用模型或图标")
    if state["project"].get("symbol_prefix") != "GEO":
        raise ValueError("当前成功链适配器的语义符号仍为 GEO；自定义 symbol_prefix 需要新版符号重建适配器")
    catalog_selected = [item for item in selected if item[0].get('source_recipe')]
    legacy_selected = [item for item in selected if not item[0].get('source_recipe')]
    import_config = state["project"].get("model_import")
    if import_config is not None:
        options = settings
        if (not any(options[k] for k in ('add_models','shield_host','shield_game_models','shield_icons','shield_game_icons','debug_names'))
                and not any(icon.get('enabled', True) and not icon.get('auto_binding') for icon in state['icons'])):
            raise ValueError('请至少开启添加模型、屏蔽宿主或 test 本地化诊断之一')
        if legacy_selected and (options['method'] != 'auxiliary' or options['trigger'] != 'event'
                                or options['event_timing'] != 'startup' or not options['add_models']
                                or options['shield_host'] or options['shield_game_models'] or options['debug_names'] or options['host_kind'] != 'vanilla'):
            raise ValueError('旧适配器模型需要通过预备导入登记来源，才能使用 4.3 的宿主、池、屏蔽或诊断设置')
    if any(len(item[0].get('equipment_bindings',[]))>1 for item in legacy_selected):
        raise ValueError('旧适配器型号尚不支持多装备绑定，请通过预备导入识别来源后使用共享外观生成链')
    g = _legacy_compiler() if legacy_selected else None
    roles = _load_legacy_tables(g) if legacy_selected else {}
    ownership, model_ownership = {}, {}
    model_stage = stage / MODEL_PACK_DIR
    if import_config is not None:
        # A 4.3 package has one descriptor and one ownership ledger.
        model_stage, model_ownership = stage, ownership
    from hio4_catalog_export import export_catalog
    utt_named = (state['project'].get('utt_assignment_version') == 2 and
                 settings['host_kind']=='utt' and settings['method']=='auxiliary' and settings['trigger']=='technology'
                 and settings['add_models'] and settings['add_icons'] and settings['shield_host'] and settings['shield_icons']
                 and settings['shield_shared'] and not settings['shield_game_models'] and not settings['shield_game_icons']
                 and not settings['debug_names'] and not joint and not settings['blank_designer']
                 and not legacy_selected and all(m.get('registration_record') for m,_,_ in catalog_selected))
    if utt_named:
        from hio4_utt_routes import export_utt
        host_mods,source_cutoffs=export_utt(state,stage,ownership)
    else:
        host_mods, source_cutoffs = export_catalog(state,catalog_selected,numbers,stage,ownership,model_stage,model_ownership,_copy_tree)
    legacy_groups = {}
    land_air_72 = []
    direct_groups = {}
    for model, route, deployment in legacy_selected:
        if route.get('adapter') == 'source_named':
            raise ValueError('来源识别的具名定位需要通过预备导入登记模型资源')
        family = families[model["family_uid"]]
        country = countries[family["country_uid"]]
        source = sources.get(model.get("source_uid"))
        if not source:
            raise ValueError(f"{model['model_uid']}: 来源包不存在")
        if route.get("kind") == "auxiliary" and route.get("adapter") == "geo_verified_v14":
            legacy_groups.setdefault((country["country_uid"], deployment["game_tag"], source["source_uid"]), []).append((model, route))
        elif route.get("kind") == "auxiliary" and route.get("adapter") == "land_air_72":
            land_air_72.append(((model, route, deployment), country, source))
        elif route.get("kind") == "direct_pool" and route.get("adapter") in ("v23_naval_direct", "source_direct_pool"):
            source_path = Path(source["root_path"]).resolve()
            if route.get("adapter") == "v23_naval_direct" and source_path != NAVAL_SOURCE.resolve():
                raise ValueError(f"{model['model_uid']}: 海军适配器来源不是已验证 v23 包")
            if route.get("adapter") == "source_direct_pool" and family["major_class"] == "S":
                raise ValueError(f"{model['model_uid']}: 海军须使用已验证 v23 模板")
            direct_groups.setdefault(source_path, []).append((model, route, deployment))
        else:
            raise ValueError(f"{model['model_uid']}: 路线适配器尚未实现或未验证: {route.get('adapter')}")
    for (country_uid, tag, source_uid), items in legacy_groups.items():
        country = countries[country_uid]
        source = sources[source_uid]
        source_path = Path(source["root_path"]).resolve()
        if not source_path.is_dir() or not _inside(source_path, WORKSPACE):
            raise ValueError(f"{source_path}: GEO 适配器须指向工作区内已核实成功源包")
        relative = source_path.relative_to(WORKSPACE).as_posix()
        prefix = f"{state['project']['file_prefix']}_{tag.lower()}"
        input_country = {"country": country["source_tag"], "game_tag": tag, "source_package": relative,
                         "output_prefix": prefix, "mod_name": (state["project"].get("mod_name") or state["project"]["name"]),
                         "version": "1.0", "supported_version": source.get("supported_version", "*"),
                         "range_start": str(country["range_start"]), "range_end": str(country["range_end"])}
        input_models = []
        for model, route in items:
            ident = numbers[model["model_uid"]]
            stem = semantic_stem(model, ident, country['source_tag'], route['role'])
            input_models.append({"country": country["source_tag"], "enabled": "yes", "target_id": ident,
                                 "target_stem": stem, "source_id": model["legacy_source_id"],
                                 "source_stem": model["legacy_source_stem"], "source_entity": model.get("source_entity", ""),
                                 "source_mesh": model.get("source_mesh", ""), "role": route["role"],
                                 "archetype": route["archetype"], "name_en": localized_name(
                                     model, country["source_tag"], "en", year=families[model["family_uid"]].get('first_service_year'), options=import_config),
                                 "name_zh": localized_name(
                                     model, country["source_tag"], "zh", year=families[model["family_uid"]].get('first_service_year'), options=import_config)})
        with tempfile.TemporaryDirectory(prefix="hio4_compile_") as temp:
            package = g.compile_country(input_country, input_models, roles, _Utf8StagingPath(temp))
            from hio4_years import service_year, set_equipment_years
            set_equipment_years(package, {semantic_stem(m,numbers[m['model_uid']],country['source_tag'],r['role'])+'_equipment':service_year(families[m['family_uid']]) for m,r in items})
            _copy_tree(package, stage, ownership)
    for item, country, source in land_air_72:
        _build_land_air_72(g, state, numbers, item, country, source, roles, stage, ownership)
    if len(direct_groups) > 1:
        raise ValueError("当前直接池只支持一个来源包；跨来源声明合并尚需冲突校验")
    for source_path, rows in direct_groups.items():
        _copy_direct_source(g, source_path, rows, stage, ownership, state["project"]["file_prefix"], numbers)
    if not utt_named:
        from hio4_source_icons import auto_icon_targets
        auto_targets = auto_icon_targets(catalog_selected) if (not import_config or options['add_models']) else {}
        host_archetypes = {}
        effective_derived = {}
        icon_targets = {}
        if 'mapping/model_import.json' in ownership:
            audit = json.loads((stage / 'mapping/model_import.json').read_text('utf-8'))
            icon_targets={(r.get('model_uid'),r['tag'],r['canonical_archetype']):r for r in audit['registrations']}
            host_archetypes = {row['canonical_archetype']: row['archetype'] for row in audit['registrations']}
            effective_derived = {row['equipment']: row['derived_variant_name'] for row in audit['registrations']
                                 if row.get('derived_variant_name')}
        icon_hosts = _build_icons(state, stage, ownership, sources, auto_targets, model_stage,
                                 model_ownership, host_archetypes, effective_derived, icon_targets)
        host_mods = sorted(set(host_mods) | set(icon_hosts))
    if import_config is not None and not any(not key.startswith('mapping/') for key in ownership):
        raise ValueError('没有生成有效内容。请检查屏蔽来源、共享池和目标，Mod 同路径覆盖的原版记录归 Mod。')
    prefix = state["project"]["file_prefix"]
    name = (state["project"].get("mod_name") or state["project"]["name"])
    if not name.strip() or any(c in name for c in '"\r\n'):
        raise ValueError("Mod 名称不能为空，也不能包含引号或换行")
    versions = {sources[m["source_uid"]].get("supported_version") for m, _, _ in selected if sources[m["source_uid"]].get("supported_version")}
    if len(versions) > 1:
        raise ValueError("来源包支持的游戏版本不一致，需明确项目目标版本")
    supported_version = next(iter(versions), state["project"].get("supported_version", "*"))
    descriptor = stage / "descriptor.mod"
    version_line = f'supported_version="{supported_version}"\n' if supported_version != '*' else ''
    from hio4_named_routes import descriptor_dependencies
    bindings = [binding for model, _, _ in catalog_selected for binding in model['equipment_bindings']]
    companion = None
    masks = ''
    if import_config is not None:
        from hio4_packaging import package_host
        host_mods, masks = package_host(state['project'], options, stage, ownership, host_mods, bindings)
        model_ownership = {}
    if model_ownership:
        overlap = {relative.casefold() for relative in model_ownership} & {relative.casefold() for relative in ownership}
        if overlap:
            raise ValueError('整合包和兼容补丁的资源路径冲突：' + sorted(overlap)[0])
        pack_name = name + ' - 模型整合包'
        pack_prefix = prefix + MODEL_PACK_SUFFIX
        pack_descriptor = model_stage / "descriptor.mod"
        pack_dependencies = descriptor_dependencies(bindings, host_mods if import_config is not None else ())
        pack_descriptor.write_text(f'version="1.0"\nname="{pack_name}"\ntags={{ "Graphics" }}\n{version_line}{pack_dependencies}', encoding="utf-8")
        from hio4_workshop import shared_cover
        picture, cover_data = shared_cover(state['project'], utt_named)
        if picture:
            (model_stage / picture).write_bytes(cover_data)
            model_ownership[picture] = digest(model_stage / picture)
            with pack_descriptor.open('a', encoding='utf8') as fp:
                fp.write(f'picture="{picture}"\n')
        model_ownership['descriptor.mod'] = digest(pack_descriptor)
        _write_installers(model_stage, pack_prefix, pack_name, state["project"]["project_uid"], supported_version)
        for filename in ("install.cmd", "uninstall.cmd", "register-mod.ps1"):
            model_ownership[filename] = digest(model_stage / filename)
        pack_manifest_path = 'mapping/build_manifest.json'
        (model_stage / pack_manifest_path).parent.mkdir(exist_ok=True)
        pack_manifest = dict(managed_by="HIO4 Model Manager", schema_version=1,
                             project_uid=state["project"]["project_uid"], revision=state["project"]["revision"],
                             files=model_ownership, package_role="model_pack")
        (model_stage / pack_manifest_path).write_text(json.dumps(pack_manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        ownership.update({f'{MODEL_PACK_DIR}/{relative}': checksum for relative, checksum in model_ownership.items()})
        ownership[f'{MODEL_PACK_DIR}/{pack_manifest_path}'] = digest(model_stage / pack_manifest_path)
        companion = dict(path=MODEL_PACK_DIR, name=pack_name)
    root_dependencies = host_mods + ([companion['name']] if companion and import_config is not None else [])
    dependencies = descriptor_dependencies((), root_dependencies)
    version='1.2.2' if utt_named else '1.0'
    version=state['project'].get('publish_version') or version
    if not re.fullmatch(r'[0-9]+(?:\.[0-9]+){1,3}',version):raise ValueError('无效的 Mod 版本号')
    if utt_named:version_line='supported_version="1.20.*"\n'
    descriptor.write_text(f'version="{version}"\nname="{name}"\ntags={{ "Graphics" "Military" }}\n{version_line}{dependencies}{masks}', encoding="utf-8")
    from hio4_workshop import write_workshop
    write_workshop(state['project'], stage, descriptor, ownership, root_dependencies, utt_named)
    ownership["descriptor.mod"] = digest(descriptor)
    _write_installers(stage, prefix, name, state["project"]["project_uid"], supported_version, companion=companion)
    for filename in ("install.cmd", "uninstall.cmd", "register-mod.ps1"):
        ownership[filename] = digest(stage / filename)
    mapping = stage / "mapping"
    mapping.mkdir(exist_ok=True)
    manifest = {"managed_by": "HIO4 Model Manager", "schema_version": 1,
                "project_uid": state["project"]["project_uid"], "revision": state["project"]["revision"],
                "numbers": display_numbers, "technical_numbers": numbers, "visual_numbering": "semantic_country_range_v1", "technical_registry": state["project"]["technical_registry"], "files": ownership, "runtime_status": "not_tested_in_this_build"}
    if import_config is not None:
        manifest.update(package_mode=options['package_mode'], visual_numbering='year_family_v2',
                        host_mod_dependencies=host_mods)
    if source_cutoffs:
        manifest['host_mod_dependencies'] = host_mods
        manifest['source_registration_cutoff'] = source_cutoffs
    if 'mapping/model_import.json' in ownership:
        manifest['model_import'] = 'mapping/model_import.json'
        manifest['host_mod_dependencies'] = host_mods
    if 'mapping/icon_shield.json' in ownership:
        manifest['icon_shield'] = 'mapping/icon_shield.json'
    if 'mapping/designer_fallback.json' in ownership:
        manifest['designer_fallback'] = 'mapping/designer_fallback.json'
    if 'mapping/chassis_icons.json' in ownership:
        manifest['chassis_icons'] = 'mapping/chassis_icons.json'
        manifest['host_mod_dependencies'] = host_mods
    if companion:
        manifest['model_pack'] = companion
    (mapping / "build_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")
    return manifest


def _write_installers(stage: Path, prefix: str, name: str, project_uid: str, supported_version: str, *, companion=None) -> None:
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", prefix) or not re.fullmatch(r"[a-fA-F0-9-]+", project_uid):
        raise ValueError("无效的安装包标识")
    launcher = prefix.upper() + "_" + project_uid.replace("-", "") + ".mod"
    companion_launcher = prefix.upper() + MODEL_PACK_SUFFIX + "_" + project_uid.replace("-", "") + ".mod"
    marker = "HIO4_MODEL_MANAGER_PROJECT=" + project_uid
    script = r'''param(
  [ValidateSet('Install','Uninstall')][string]$Mode = 'Install',
  [string]$DocumentsPath = [Environment]::GetFolderPath('MyDocuments')
)
$ErrorActionPreference = 'Stop'
$applied = @()
try {
  if (-not $DocumentsPath) { throw 'Documents folder was not found.' }
  $registerDir = Join-Path $DocumentsPath 'Paradox Interactive\Hearts of Iron IV\mod'
  $marker = '__MARKER__'
  $packages = @(
    __COMPANION__
    @{ Root = $PSScriptRoot; File = '__LAUNCHER__' }
  )
  $plan = foreach ($package in $packages) {
  $target = Join-Path $registerDir $package.File
  $previous = $null
  if (Test-Path -LiteralPath $target) {
    $previous = [IO.File]::ReadAllBytes($target)
    $old = [IO.File]::ReadAllText($target)
    $owned = $old.Contains('# ' + $marker)
    if (-not $owned -and -not $old.Contains('HIO4_MODEL_MANAGER_PROJECT=')) {
      $match = [regex]::Match($old, '(?m)^\s*path\s*=\s*"([^"]+)"')
      if ($match.Success) {
        $manifestPath = Join-Path $match.Groups[1].Value 'mapping/build_manifest.json'
        if (Test-Path -LiteralPath $manifestPath) {
          $manifest = [IO.File]::ReadAllText($manifestPath) | ConvertFrom-Json
          $owned = ('HIO4_MODEL_MANAGER_PROJECT=' + $manifest.project_uid) -eq $marker
        }
      }
    }
    if (-not $owned) { throw ('Registration belongs to another project: ' + $target) }
  }
  $content = $null
  if ($Mode -eq 'Install') {
    $descriptor = Join-Path $package.Root 'descriptor.mod'
    $content = [IO.File]::ReadAllText($descriptor)
    $content = [regex]::Replace($content, '(?m)^\s*path\s*=.*(?:\r?\n|$)', '')
    $modPath = $package.Root.Replace('\','/')
    $content = $content.TrimEnd() + "`n# " + $marker + "`npath=" + [char]34 + $modPath + [char]34 + "`n"
  }
  @{ Target = $target; Previous = $previous; Content = $content }
  }
  if ($Mode -eq 'Install') {
    [IO.Directory]::CreateDirectory($registerDir) | Out-Null
  }
  foreach ($entry in $plan) {
    $applied += $entry
    if ($Mode -eq 'Install') {
      [IO.File]::WriteAllText($entry.Target, $entry.Content, [Text.UTF8Encoding]::new($false))
      Write-Host ('Registered: ' + $entry.Target)
    } elseif ($null -ne $entry.Previous) {
      Remove-Item -LiteralPath $entry.Target
      Write-Host ('Unregistered: ' + $entry.Target)
    }
  }
  if ($Mode -eq 'Install') {
    Write-Host 'Restart the launcher, then add this mod to your playset.'
  }
  exit 0
} catch {
  [Console]::Error.WriteLine($_.Exception.Message)
  foreach ($entry in $applied) {
    try {
      if ($null -ne $entry.Previous) { [IO.File]::WriteAllBytes($entry.Target, $entry.Previous) }
      elseif (Test-Path -LiteralPath $entry.Target) { Remove-Item -LiteralPath $entry.Target }
    } catch { [Console]::Error.WriteLine($_.Exception.Message) }
  }
  exit 1
}
'''.replace('__LAUNCHER__', launcher).replace('__MARKER__', marker)
    companion_entry = f"@{{ Root = (Join-Path $PSScriptRoot '{MODEL_PACK_DIR}'); File = '{companion_launcher}' }}" if companion else ""
    script = script.replace('__COMPANION__', companion_entry)
    (stage/'register-mod.ps1').write_text(script,encoding='utf-8-sig')
    for filename, mode in (('install.cmd','Install'),('uninstall.cmd','Uninstall')):
        lines=['@echo off','setlocal EnableExtensions DisableDelayedExpansion',
               'powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0register-mod.ps1" -Mode '+mode,
               'set "RESULT=%errorlevel%"','if not "%RESULT%"=="0" (',
               '  echo Registration failed. See the error above.',
               '  if /I not "%~1"=="/quiet" pause',')','exit /b %RESULT%']
        (stage/filename).write_bytes(('\r\n'.join(lines)+'\r\n').encode('utf-8'))


def publish(state: dict, stage: Path, target: Path, *, confirmed_manifest=None) -> Path:
    _safe_publish_path(state, target)
    if not (stage / "mapping/build_manifest.json").is_file():
        raise ValueError("暂存包缺少构建清单")
    if os.name == "nt":
        target_root = target.resolve()
        for gfx in (stage / "gfx", stage / MODEL_PACK_DIR / "gfx"):
            for asset in gfx.rglob("*"):
                if not asset.is_file():
                    continue
                output_asset = target_root / asset.relative_to(stage)
                if len(str(output_asset).encode("utf-16-le")) // 2 >= 260:
                    raise ValueError(f"游戏无法加载达到 260 字符的图形资源路径，请选择较短的导出目录：{output_asset}")
    # A folder chosen in the directory picker may already exist on first publish.
    existed = target.exists()
    empty = existed and target.is_dir() and not target.is_symlink() and not any(target.iterdir())
    if existed and not empty:
        prior = target / "mapping/build_manifest.json"
        if not prior.is_file():
            raise ValueError(f"目标缺少构建清单且非空，请选择空目录或新的输出路径：{target}")
        manifest = json.loads(prior.read_text(encoding="utf-8"))
        if manifest.get("project_uid") != state["project"]["project_uid"]:
            raise ValueError("目标属于其他项目")
        if not confirmed_manifest or confirmed_manifest != digest(prior):
            raise ValueError("请重新暂存并确认覆盖当前版本")
        for relative, expected in manifest.get("files", {}).items():
            path = target / relative
            if not path.is_file() or digest(path) != expected:
                raise ValueError(f"已发布文件被手动修改: {relative}")
        actual = {f.relative_to(target).as_posix() for f in target.rglob("*") if f.is_file()}
        managed = set(manifest.get("files", {})) | {"mapping/build_manifest.json"}
        if actual - managed:
            raise ValueError("目标含未受管文件，需迁移到新包或先明确归属")
    target.parent.mkdir(parents=True, exist_ok=True)
    backup = target.with_name(target.name + ".previous")
    archive = None
    if existed and not empty and backup.exists():
        prior_backup = backup / "mapping/build_manifest.json"
        if (backup.resolve() != backup.absolute() or not prior_backup.is_file()
                or json.loads(prior_backup.read_text("utf-8")).get("project_uid") != state["project"]["project_uid"]):
            raise ValueError(f"备份不属于当前项目: {backup}")
        archive = backup.with_name(backup.name + datetime.now().strftime(".%Y%m%d-%H%M%S-%f"))
        if archive.exists():
            raise ValueError(f"备份路径已存在: {archive}")
        backup.rename(archive)
    moved_old = False
    try:
        if empty:
            # Non-recursive. If a file appeared after inspection, fail safely.
            target.rmdir()
        elif existed:
            target.rename(backup)
            moved_old = True
        stage.rename(target)
    except Exception:
        if moved_old and not target.exists():
            backup.rename(target)
        elif empty and not target.exists():
            target.mkdir()
        if archive and not backup.exists():
            archive.rename(backup)
        raise
    return backup if moved_old else target


def rollback(state: dict, target: Path) -> Path:
    """Swap the current and previous complete managed packages on one volume."""
    _safe_publish_path(state, target)
    backup = target.with_name(target.name + ".previous")
    if not target.is_dir() or not backup.is_dir():
        raise ValueError("当前包或上一版本备份不存在")
    for directory in (target, backup):
        file = directory / "mapping/build_manifest.json"
        if not file.is_file():
            raise ValueError(f"缺少受管清单: {directory}")
        manifest = json.loads(file.read_text(encoding="utf-8"))
        if manifest.get("project_uid") != state["project"]["project_uid"]:
            raise ValueError(f"备份不属于当前项目: {directory}")
        for relative, expected in manifest["files"].items():
            actual = directory / relative
            if not actual.is_file() or digest(actual) != expected:
                raise ValueError(f"包文件已变化，拒绝回退: {actual}")
    temporary = target.with_name(target.name + ".rollback_tmp")
    if temporary.exists():
        raise ValueError(f"回退中间目录已经存在: {temporary}")
    target.rename(temporary)
    try:
        backup.rename(target)
        temporary.rename(backup)
    except Exception:
        if not target.exists() and temporary.exists():
            temporary.rename(target)
        raise
    return target
