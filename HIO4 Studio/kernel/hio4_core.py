"""Project state and V5 numbering for HIO4 Model Manager.

The database is authoritative. Generated files and spreadsheets are projections.
No function here writes to the game or a source package.
"""
from __future__ import annotations

import copy
import json
import re
import sqlite3
from hio4_portable import storage_dumps, storage_loads, bind_catalog
import uuid
from pathlib import Path

SCHEMA_VERSION = 1
RULE_VERSION = "V1.1"
CLASSES = "TASVIH"
V5_TAGS = "GER SOV USA ENG JAP ITA FRA CHI POL AFG ARG ARM AST BEL BOS BRA BUL CAN CHL CZE DEN EST FIN GEN GEO GRE HOL HUN IND IRQ JPN KEN KOR LAT LBA LIT MAL MAN MODERN MOL MOR NOR PAK PRC RAJ ROM SAU SER SIA SLO SPR SWE SYR TAI TUN TUR UAE UKR USMC VIE YUG".split()
SUBRANGES = {
    "T": {"light": (0, 199), "medium": (200, 499), "heavy": (500, 599), "modern": (600, 899), "amphibious": (900, 949)},
    "A": {"carrier": (0, 99), "light": (100, 199), "medium": (200, 299), "heavy": (300, 399), "transport": (400, 499)},
    "S": {"submarine": (0, 99), "destroyer": (100, 199), "cruiser": (200, 299), "battleship": (300, 399), "carrier": (400, 499)},
    "V": {"apc": (0, 199), "ifv": (200, 399), "motorized": (400, 599), "recon": (600, 799)},
    "I": {"infantry": (0, 599), "special": (600, 799), "marine": (800, 899)},
    "H": {"attack": (0, 299), "transport": (300, 599), "recon": (600, 899)},
}
COLLECTIONS = ("sources", "countries", "routes", "families", "appearances", "resources", "attachments", "icons", "models", "deployments")
IDS = {"sources": "source_uid", "countries": "country_uid", "routes": "route_uid", "families": "family_uid", "appearances": "appearance_uid", "resources": "resource_uid", "attachments": "binding_uid", "icons": "icon_uid", "models": "model_uid", "deployments": "binding_uid"}


def new_uid() -> str:
    return str(uuid.uuid4())

def known_subranges(state):
    known = {major: set(subs) for major, subs in SUBRANGES.items()}
    for entry in state.get('project', {}).get('classification_catalog', []):
        known.setdefault(entry.get('code'), set()).update(c.get('key') for c in entry.get('children', []))
    return known


def empty_project(name: str, output_dir: str = "") -> dict:
    from hio4_model_import import import_settings
    state = {"project": {"project_uid": new_uid(), "name": name, "schema_version": SCHEMA_VERSION,
            "rule_version": RULE_VERSION, "file_prefix": "hio4", "symbol_prefix": "GEO",
            "output_dir": output_dir, "game_root": "", "numbering_mode": "strict", "revision": 0,
            "model_import": import_settings(None)},
            **{key: [] for key in COLLECTIONS}}
    for position, tag in enumerate(V5_TAGS, 1):
        state["countries"].append({"country_uid": new_uid(), "source_tag": tag,
                                   "range_start": position * 1000, "range_end": position * 1000 + 999,
                                   "game_tag": tag if position <= 9 else ""})
    from hio4_reality import apply_defaults
    from hio4_game_install import apply_game_default
    return apply_game_default(apply_defaults(state))


def open_db(path: Path) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path)
    db.execute("PRAGMA foreign_keys=ON")
    db.execute("CREATE TABLE IF NOT EXISTS state (id INTEGER PRIMARY KEY CHECK(id=1), payload TEXT NOT NULL)")
    db.execute("CREATE TABLE IF NOT EXISTS changes (revision INTEGER PRIMARY KEY, action TEXT NOT NULL, before_json TEXT NOT NULL, after_json TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP)")
    db.execute("CREATE TABLE IF NOT EXISTS builds (build_uid TEXT PRIMARY KEY, revision INTEGER NOT NULL, manifest_json TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP)")
    db.commit()
    return db


def initialize(db: sqlite3.Connection, name: str, output_dir: str = "") -> dict:
    if db.execute("SELECT 1 FROM state WHERE id=1").fetchone():
        raise ValueError("项目数据库已经存在")
    state = empty_project(name, output_dir)
    with db:
        db.execute("INSERT INTO state VALUES(1,?)", (storage_dumps(state, ensure_ascii=False),))
    return state


def load(db: sqlite3.Connection) -> dict:
    row = db.execute("SELECT payload FROM state WHERE id=1").fetchone()
    if not row:
        raise ValueError("数据库尚未建立项目")
    from hio4_reality import apply_defaults
    from hio4_order import order_state
    from hio4_numbering import freeze_symbols
    from hio4_bindings import sync_bindings
    from hio4_game_install import apply_game_default
    state=bind_catalog(apply_game_default(apply_defaults(storage_loads(row[0]))))
    from hio4_family_sync import normalize_family_bases
    from hio4_designation import normalize_labels
    normalize_labels(state)
    normalize_family_bases(state)
    from hio4_catalog_rules import merge_families
    sync_bindings(state)
    merge_families(state)
    return freeze_symbols(order_state(state))


def save(db: sqlite3.Connection, state: dict, action: str, expected_revision: int) -> dict:
    """Validate and replace the entire state in one transaction."""
    stored_json = db.execute("SELECT payload FROM state WHERE id=1").fetchone()[0]
    before = storage_loads(stored_json)
    if before["project"]["revision"] != expected_revision:
        raise ValueError("项目修订已变化，请刷新并合并冲突")
    draft = copy.deepcopy(state)
    from hio4_game_install import apply_game_default
    apply_game_default(draft)
    bind_catalog(draft,check=True)
    from hio4_bindings import sync_bindings
    from hio4_family_sync import sync_base_families, normalize_family_bases
    from hio4_designation import normalize_labels
    normalize_labels(draft)
    normalize_family_bases(draft,before)
    sync_base_families(draft)
    sync_bindings(draft)
    from hio4_visual_identity import reconcile_visuals
    if action != 'undo' and reconcile_visuals(draft,before):
        sync_base_families(draft)
        sync_bindings(draft)
    from hio4_catalog_rules import merge_families
    if action != 'undo':merge_families(draft)
    from hio4_source_icons import sync_auto_icon_families
    sync_auto_icon_families(draft)
    from hio4_class_locks import validate_class_names
    validate_class_names(before, draft)
    from hio4_numbering import freeze_symbols
    freeze_symbols(draft, load(db))
    from hio4_position_sync import stamp_position_changes
    stamp_position_changes(before, draft)
    from hio4_reality import apply_defaults, validate_locks
    validate_locks(apply_defaults(copy.deepcopy(before)), draft)
    from hio4_countries import validate_country_catalog
    validate_country_catalog(before, draft)
    draft["project"]["revision"] = expected_revision + 1
    from hio4_order import order_state
    order_state(draft)
    errors = validate(draft)
    if errors:
        raise ValueError("\n".join(errors))
    old_json = storage_dumps(before, ensure_ascii=False, sort_keys=True)
    new_json = storage_dumps(draft, ensure_ascii=False, sort_keys=True)
    with db:
        result = db.execute("UPDATE state SET payload=? WHERE id=1 AND payload=?", (new_json, stored_json))
        if result.rowcount != 1:
            raise ValueError("项目在保存时已被其他操作修改")
        db.execute("INSERT INTO changes(revision,action,before_json,after_json) VALUES(?,?,?,?)",
                   (expected_revision + 1, action, old_json, new_json))
    return draft


def undo(db: sqlite3.Connection) -> dict:
    state = load(db)
    row = db.execute("SELECT before_json FROM changes WHERE revision=?", (state["project"]["revision"],)).fetchone()
    if not row:
        raise ValueError("没有可撤销的操作")
    previous = storage_loads(row[0])
    previous["project"]["revision"] = state["project"]["revision"] + 1
    return save(db, previous, "undo", state["project"]["revision"])


def record_build(db: sqlite3.Connection, manifest: dict, backup_path: Path | None = None) -> str:
    build_uid = new_uid()
    with db:
        db.execute("INSERT INTO builds(build_uid,revision,manifest_json) VALUES(?,?,?)",
                   (build_uid, manifest["revision"], storage_dumps(manifest, ensure_ascii=False, sort_keys=True)))
    if backup_path:
        backup_path.parent.mkdir(parents=True, exist_ok=True)
        if backup_path.exists():
            raise FileExistsError(backup_path)
        destination = sqlite3.connect(backup_path)
        try:
            db.backup(destination)
        finally:
            destination.close()
    return build_uid


def _index(state: dict, collection: str) -> dict:
    key = IDS[collection]
    return {item[key]: item for item in state[collection]}


def validate(state: dict) -> list[str]:
    errors = []
    project = state.get("project", {})
    if project.get("schema_version") != SCHEMA_VERSION:
        errors.append("schema_version 不受支持")
    for field in ("project_uid", "name", "file_prefix", "symbol_prefix"):
        if not project.get(field):
            errors.append(f"Project.{field} 为空")
    for field in ("file_prefix", "symbol_prefix"):
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", project.get(field, "")):
            errors.append(f"Project.{field} 含非法符号")
    seen_global = set()
    for collection in COLLECTIONS:
        local = set()
        for row in state.get(collection, []):
            ident = row.get(IDS[collection], "")
            try:
                if uuid.UUID(ident).version != 4:
                    raise ValueError("not UUID v4")
            except (ValueError, AttributeError, TypeError):
                errors.append(f"{collection}: 无效 UUID {ident}")
            if ident in local or ident in seen_global:
                errors.append(f"{collection}: 重复 UUID {ident}")
            local.add(ident)
            seen_global.add(ident)
    countries = _index(state, "countries")
    tags = set()
    ranges = []
    for row in state["countries"]:
        tag = row.get("source_tag", "")
        if not re.fullmatch(r"[A-Z0-9_]+", tag) or tag in tags:
            errors.append(f"CountryAllocation.source_tag 无效或重复: {tag}")
        tags.add(tag)
        low, high = row.get("range_start"), row.get("range_end")
        if not isinstance(low, int) or not isinstance(high, int) or low > high or low % 1000 or high != low + 999:
            errors.append(f"{tag}: 号段必须为完整千位段")
        else:
            if any(not (high < a or low > b) for a, b in ranges):
                errors.append(f"{tag}: 与其他来源标签号段重叠")
            ranges.append((low, high))
    family_ids = _index(state, "families")
    appearances = _index(state, "appearances")
    routes = _index(state, "routes")
    models_by_family = {uid: [] for uid in family_ids}
    for row in state["families"]:
        uid = row["family_uid"]
        if row.get("country_uid") not in countries:
            errors.append(f"Family {uid}: 来源标签不存在")
        major, sub = row.get("major_class"), row.get("subrange")
        if sub not in known_subranges(state).get(major, set()):
            errors.append(f"Family {uid}: 非法或保留编号子段 {major}/{sub}")
        elif sub not in __import__('hio4_numbering').ranges(state).get(major, {}) and row.get('numbering_member', True):
            errors.append(f"Family {uid}: 自定义类别 {major}/{sub} 尚无正式编号规则，请保存为未编号草稿")
        if row.get("sort_mode", "auto") not in ("auto", "manual"):
            errors.append(f"Family {uid}: sort_mode 无效")
        year = row.get("first_service_year")
        if year not in (None, "") and (not isinstance(year, int) or not 1800 <= year <= 2200):
            errors.append(f"Family {uid}: 首次服役年无效")
    for row in state["models"]:
        uid = row["model_uid"]
        pending=bool(row.get('host_unmapped') and row.get('reality_role') and not row.get('route_uid'))
        if row.get('source_recipe') and row.get('enabled') and not row.get('deleted') and not pending:
            from hio4_source_build import model_bindings
            try:
                model_bindings(row)
            except ValueError as exc:
                errors.append(f'Model {uid}: {exc}')
        family_uid = row.get("family_uid")
        if family_uid not in family_ids:
            errors.append(f"Model {uid}: 家族不存在")
            continue
        models_by_family[family_uid].append(row)
        if row.get("appearance_uid") and row["appearance_uid"] not in appearances:
            errors.append(f"Model {uid}: 外观组合不存在")
        if row.get("route_uid") and row["route_uid"] not in routes:
            errors.append(f"Model {uid}: 路线不存在")
        if row.get("route_uid") in routes:
            route = routes[row["route_uid"]]
            if row.get("enabled") and family_ids[family_uid]["major_class"] == "S" and route.get("kind") == "auxiliary":
                errors.append(f"Model {uid}: 海军辅助装备路线未验证，不可启用")
            if route.get("kind") not in ("auxiliary", "direct_pool"):
                errors.append(f"Model {uid}: 候选路线类型不受支持")
        if row.get("enabled") and not row.get("route_uid") and not pending:
            errors.append(f"Model {uid}: 已启用但缺少路线")
    for uid, rows in models_by_family.items():
        if sum(bool(r.get("is_base")) for r in rows if not r.get("deleted")) > 1:
            errors.append(f"Family {uid}: 基础外观超过一个")
        if sum(not r.get("is_base") for r in rows if r.get("numbering_member", True) and not r.get("deleted")) > 9:
            errors.append(f"Family {uid}: 超过九个衍生")
    for row in state["appearances"]:
        parent = row.get("inherits_uid")
        visited = {row["appearance_uid"]}
        while parent:
            if parent not in appearances:
                errors.append(f"Appearance {row['appearance_uid']}: 继承来源不存在")
                break
            if parent in visited:
                errors.append(f"Appearance {row['appearance_uid']}: 继承循环")
                break
            visited.add(parent)
            parent = appearances[parent].get("inherits_uid")
    for row in state["deployments"]:
        if row.get("model_uid") not in _index(state, "models"):
            errors.append(f"Deployment {row['binding_uid']}: 型号不存在")
        if not re.fullmatch(r"[A-Z0-9_]+", row.get("game_tag", "")):
            errors.append(f"Deployment {row['binding_uid']}: 游戏国家 tag 无效")
    for row in state["resources"]:
        path = row.get("relative_path", "")
        if not path or Path(path).is_absolute() or ".." in Path(path).parts or "\\" in path:
            errors.append(f"Resource {row['resource_uid']}: 路径必须是安全的来源相对路径")
    resource_ids = _index(state, "resources")
    source_ids = _index(state, "sources")
    for row in state["icons"]:
        uid = row["icon_uid"]
        if row.get('model_uid'):
            model = next((m for m in state['models'] if m['model_uid'] == row['model_uid'] and not m.get('deleted')), None)
            if not model or model.get('family_uid') != row.get('family_uid'):
                errors.append(f"Icon {uid}: 关联型号或基础型号家族无效")
        if not re.fullmatch(r"[A-Z0-9_]+", row.get("game_tag", "")):
            errors.append(f"Icon {uid}: 游戏国家 tag 无效")
        if not re.fullmatch(r"[A-Za-z0-9_]+", row.get("archetype", "")):
            errors.append(f"Icon {uid}: 装备族键无效")
        if row.get("resource_uid"):
            resource = resource_ids.get(row["resource_uid"])
            if not resource or resource.get("source_uid") != row.get("source_uid"):
                errors.append(f"Icon {uid}: 图标资源或来源不存在")
            elif not resource.get("relative_path", "").lower().endswith(".dds"):
                errors.append(f"Icon {uid}: 装备设计器图标必须是 DDS")
        elif row.get("source_uid") and row["source_uid"] not in source_ids:
            errors.append(f"Icon {uid}: 来源不存在")
    if not errors:
        try:
            numbers = calculate_numbers(state)
            aliases = {}
            symbols = {}
            for model in state["models"]:
                if not model.get("enabled") or model.get("deleted") or model["model_uid"] not in numbers:
                    continue
                route = routes.get(model.get("route_uid"), {})
                ident = model.get("technical_ident") or numbers[model["model_uid"]]
                if route.get("kind") == "auxiliary":
                    sprite = route.get("sprite")
                    if not sprite:
                        errors.append(f"Model {model['model_uid']}: 辅助路线缺少 sprite")
                    else:
                        alias = f"{sprite}_{ident[1:]}_entity"
                        appearance = model.get("appearance_uid")
                        if alias in aliases and aliases[alias] != appearance:
                            errors.append(f"{alias}: 被不同外观组合占用")
                        aliases[alias] = appearance
                slug = model.get("symbol_slug", "")
                if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", slug):
                    errors.append(f"Model {model['model_uid']}: symbol_slug 非法")
                symbol = f"{project.get('symbol_prefix')}_{ident}_{slug}"
                if symbol in symbols and symbols[symbol] != model["model_uid"]:
                    errors.append(f"{symbol}: 输出符号冲突")
                symbols[symbol] = model["model_uid"]
        except ValueError as exc:
            errors.append(str(exc))
    return errors


def calculate_numbers(state: dict) -> dict[str, str]:
    from hio4_numbering import ranges
    configured = ranges(state)
    countries = _index(state, "countries")
    groups = {}
    for family in state["families"]:
        if family.get("numbering_member", True) and not family.get("deleted"):
            key = (family["country_uid"], family["major_class"], family["subrange"])
            groups.setdefault(key, []).append(family)
    result = {}
    for (country_uid, major, sub), families in groups.items():
        if sub not in configured.get(major, {}):
            raise ValueError(f'{major}/{sub}: 尚未配置正式编号规则')
        low, high = configured[major][sub]
        capacity = (high - low + 1) // 10
        mode = families[0].get("sort_mode", "auto")
        if any(f.get("sort_mode", "auto") != mode for f in families):
            raise ValueError(f"{major}/{sub}: 同子段排序模式不一致")
        if mode == "manual":
            families.sort(key=lambda f: (f.get("manual_order", 10**9), f["family_uid"]))
        else:
            families.sort(key=lambda f: (f.get("sort_year_override") or f.get("first_service_year") or 10**9,
                                         f.get("same_year_order", 10**9), f.get("name_en", "").casefold(), f["family_uid"]))
        if len(families) > capacity:
            raise ValueError(f"{countries[country_uid]['source_tag']} {major}/{sub}: 家族数 {len(families)} 超过容量 {capacity}")
        for position, family in enumerate(families):
            base_number = countries[country_uid]["range_start"] + low + position * 10
            rows = [r for r in state["models"] if r.get("family_uid") == family["family_uid"] and r.get("numbering_member", True) and not r.get("deleted")]
            bases = [r for r in rows if r.get("is_base")]
            derivs = [r for r in rows if not r.get("is_base")]
            if mode == "manual":
                derivs.sort(key=lambda r: (r.get("manual_order", 10**9), r["model_uid"]))
            else:
                derivs.sort(key=lambda r: (r.get("name_en", "").casefold(), r["model_uid"]))
            if bases:
                result[bases[0]["model_uid"]] = f"{major}{base_number}"
            for offset, row in enumerate(derivs, 1):
                if offset > 9:
                    raise ValueError(f"Family {family['family_uid']}: 第十个衍生超出整十家族")
                result[row["model_uid"]] = f"{major}{base_number + offset}"
    return result


def add_record(state: dict, collection: str, values: dict) -> dict:
    if collection not in COLLECTIONS:
        raise ValueError(collection)
    row = {IDS[collection]: new_uid(), **values}
    state[collection].append(row)
    return row


def soft_delete_model(state: dict, model_uid: str) -> None:
    row = _index(state, "models")[model_uid]
    row["deleted"] = True
    row["enabled"] = False
    row["is_base"] = False
    row["numbering_member"] = False


def reorder_family(state: dict, family_uid: str, before_uid: str | None) -> None:
    families = _index(state, "families")
    family = families[family_uid]
    key = (family["country_uid"], family["major_class"], family["subrange"])
    group = [f for f in state["families"] if (f["country_uid"], f["major_class"], f["subrange"]) == key]
    if before_uid and before_uid not in {f["family_uid"] for f in group}:
        raise ValueError("只能在相同来源标签、大类和子段内移动家族")
    group.sort(key=lambda f: (f.get("manual_order", 10**9), f["family_uid"]))
    group = [f for f in group if f["family_uid"] != family_uid]
    at = next((i for i, f in enumerate(group) if f["family_uid"] == before_uid), len(group))
    group.insert(at, family)
    for order, item in enumerate(group):
        item["manual_order"] = order
        item["sort_mode"] = "manual"
