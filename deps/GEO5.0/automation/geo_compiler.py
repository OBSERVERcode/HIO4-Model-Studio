"""Compile country GEO mods from one workbook and a verified resource package.

The compiler contains no country ID mapping. A country becomes buildable when
its workbook row names a complete source package and its enabled model rows
identify source stems and target stems. The USA V14 package is the first such
resource package; other V7 candidates remain disabled until their chains are
reviewed and staged.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import shutil
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_BOOK = ROOT / "GEO5.0/automation/outputs/geo5_manifest/GEO5_模型编译表.xlsx"
DEFAULT_OUTPUT = ROOT / "GEO5.0/generated"
DEFAULT_SHARED_MOD = ROOT / "GEO5.0/GEO5_MAIN"
IMPORT_INDEX = Path("mapping/geo_country_imports.json")
NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
      "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships"}
REL = "http://schemas.openxmlformats.org/package/2006/relationships"


def workbook_rows(path: Path) -> dict[str, list[dict[str, str]]]:
    """Read values, not formatting or formulas, from ordinary XLSX tables."""
    with zipfile.ZipFile(path) as book:
        shared = []
        if "xl/sharedStrings.xml" in book.namelist():
            strings = ET.fromstring(book.read("xl/sharedStrings.xml"))
            shared = ["".join(node.itertext()) for node in strings.findall("m:si", NS)]
        wb = ET.fromstring(book.read("xl/workbook.xml"))
        rels = ET.fromstring(book.read("xl/_rels/workbook.xml.rels"))
        targets = {node.get("Id"): node.get("Target") for node in rels.findall(f"{{{REL}}}Relationship")}
        result = {}
        for sheet in wb.findall(".//m:sheet", NS):
            target = targets[sheet.get(f"{{{NS['r']}}}id")]
            filename = target.lstrip("/") if target.startswith("/") else "xl/" + target
            xml = ET.fromstring(book.read(filename))
            records = []
            for row in xml.findall(".//m:sheetData/m:row", NS):
                values = {}
                for cell in row.findall("m:c", NS):
                    col = re.match(r"[A-Z]+", cell.get("r")).group()
                    value = cell.find("m:v", NS)
                    if cell.get("t") == "s" and value is not None:
                        content = shared[int(value.text)]
                    elif cell.get("t") == "inlineStr":
                        inline = cell.find("m:is", NS)
                        content = "".join(inline.itertext()) if inline is not None else ""
                    else:
                        content = value.text if value is not None and value.text is not None else ""
                    values[col] = content
                records.append(values)
            if not records:
                result[sheet.get("name")] = []
                continue
            header = records[0]
            result[sheet.get("name")] = [
                {field: row.get(col, "").strip() for col, field in header.items() if field}
                for row in records[1:] if any(row.values())]
        return result


def balanced(text: str, start: int) -> str:
    opening = text.index("{", start)
    depth = 0
    quote = False
    escape = False
    for pos in range(opening, len(text)):
        char = text[pos]
        if escape:
            escape = False
        elif char == "\\" and quote:
            escape = True
        elif char == '"':
            quote = not quote
        elif not quote:
            depth += (char == "{") - (char == "}")
            if depth == 0:
                return text[start:pos + 1]
    raise ValueError("Unclosed block")


def named_blocks(text: str, keyword: str) -> dict[str, str]:
    result = {}
    for match in re.finditer(r"(?m)^\s*" + re.escape(keyword) + r"\s*=\s*\{", text):
        block = balanced(text, match.start())
        name = re.search(r'\bname\s*=\s*"([^"]+)"', block)
        if name:
            if name.group(1) in result:
                raise ValueError(f"Duplicate {keyword}: {name.group(1)}")
            result[name.group(1)] = block
    return result


def equipment_blocks(text: str) -> dict[str, str]:
    result = {}
    for match in re.finditer(r"(?m)^\s*(GEO_[A-Z]\d+_\w+_equipment)\s*=\s*\{", text):
        if match.group(1) in result:
            raise ValueError(f"Duplicate equipment: {match.group(1)}")
        result[match.group(1)] = balanced(text, match.start())
    return result


def variant_blocks(text: str) -> dict[str, str]:
    result = {}
    for match in re.finditer(r"\bcreate_equipment_variant\s*=\s*\{", text):
        block = balanced(text, match.start())
        typed = re.search(r"\btype\s*=\s*(GEO_[A-Z]\d+_\w+_equipment)", block)
        if typed:
            result.setdefault(typed.group(1), block.strip())
    return result


def read_texts(paths: list[Path]) -> str:
    return "\n".join(path.read_text(encoding="utf-8-sig") for path in paths)


def check_manifest(country: dict[str, str], models: list[dict[str, str]], roles: dict[str, dict[str, str]]) -> list[str]:
    problems = []
    tag = country["country"]
    active = [row for row in models if row["country"] == tag and row["enabled"].lower() == "yes"]
    invalid_enabled = [row["target_id"] for row in models if row["country"] == tag and row["enabled"].lower() not in {"yes", "no"}]
    if invalid_enabled:
        problems.append(f"invalid enabled value: {invalid_enabled[:3]}")
    if not active:
        problems.append("no enabled model rows")
    for key in ("game_tag", "source_package", "output_prefix", "mod_name", "version", "supported_version"):
        if not country.get(key):
            problems.append(f"Countries.{key} is blank")
    source_path = ROOT / country.get("source_package", "")
    if country.get("source_package") and not source_path.is_dir():
        problems.append(f"source package missing: {source_path}")
    if not re.fullmatch(r"[A-Z0-9_]+", tag) or not re.fullmatch(r"[A-Z0-9_]+", country.get("game_tag", "")):
        problems.append("invalid country/game tag")
    prefix = country.get("output_prefix", "")
    if not re.fullmatch(r"[a-z][a-z0-9_]*_" + re.escape(tag.lower()), prefix):
        problems.append("invalid output_prefix: use a lowercase prefix ending in _<country>")
    if re.search(r'["\r\n&|<>]', country.get("mod_name", "")):
        problems.append("unsafe mod_name for launcher script")
    try:
        low, high = int(country["range_start"]), int(country["range_end"])
    except ValueError:
        low, high = -1, -1
        problems.append("invalid country range")
    for row in active:
        ident = row["target_id"]
        match = re.fullmatch(r"([TASVIH])([0-9]+)", ident)
        if not match or not low <= int(match.group(2)) <= high:
            problems.append(f"{ident}: outside country range")
        for field in ("target_stem", "source_id", "source_stem", "name_en", "name_zh", "role", "archetype"):
            if not row.get(field):
                problems.append(f"{ident}: Models.{field} is blank")
        if row["role"] not in roles:
            problems.append(f"{ident}: unknown role {row['role']}")
        else:
            role = roles[row["role"]]
            if role["archetype"] != row["archetype"]:
                problems.append(f"{ident}: archetype differs from Roles sheet")
            if role["game_has_archetype"] != "yes" or role["game_has_parent"] != "yes":
                problems.append(f"{ident}: archetype or parent absent from inspected game definitions")
            if not role["visual_alias_pattern"] or "<" not in role["visual_alias_pattern"]:
                problems.append(f"{ident}: no numeric visual alias pattern")
        if not re.fullmatch(rf"GEO_{re.escape(ident)}_{re.escape(tag)}_{re.escape(row['role'])}_[A-Za-z0-9_]+", row["target_stem"]):
            problems.append(f"{ident}: target stem does not match ID and country")
        if row.get("source_id") and row.get("source_stem") and not row["source_stem"].startswith("GEO_" + row["source_id"] + "_"):
            problems.append(f"{ident}: source stem does not match source ID")
    for field in ("target_id", "target_stem", "source_stem"):
        duplicates = [value for value, count in Counter(row[field] for row in active).items() if value and count > 1]
        if duplicates:
            problems.append(f"duplicate {field}: {duplicates[:3]}")
    return problems


def compile_country(country: dict[str, str], models: list[dict[str, str]], roles: dict[str, dict[str, str]],
                    out_root: Path, selected_id: str | None = None,
                    selected_ids: set[str] | None = None, role_probe: bool = False) -> Path:
    problems = check_manifest(country, models, roles)
    if problems:
        raise ValueError("; ".join(problems[:20]))
    tag = country["country"]
    active = [row for row in models if row["country"] == tag and row["enabled"].lower() == "yes"
              and (selected_id is None or row["target_id"] == selected_id)
              and (selected_ids is None or row["target_id"] in selected_ids)]
    if not active:
        raise ValueError(f"No enabled model for {tag}: {selected_id}")
    baseline = (ROOT / country["source_package"]).resolve()
    prefix = country["output_prefix"] + ("_" + selected_id.lower() if selected_id else "") + ("_role_test" if role_probe else "")
    out = out_root / prefix.upper()
    if out.exists():
        raise FileExistsError(f"Output exists: {out}")
    source_equipment = equipment_blocks(read_texts(sorted((baseline / "common/units/equipment").glob("*.txt"))))
    source_entities = named_blocks(read_texts(sorted((baseline / "gfx/entities").glob("*.asset"))), "entity")
    source_meshes = named_blocks(read_texts(sorted((baseline / "gfx/entities").glob("*.gfx"))), "pdxmesh")
    source_variants = variant_blocks(read_texts(sorted((baseline / "events").glob("*.txt"))))
    source_route_file = baseline / "mapping/build_routes.csv"
    source_route_rows = []
    if source_route_file.is_file():
        with source_route_file.open(encoding="utf-8-sig", newline="") as file:
            source_route_rows = list(csv.DictReader(file))
    stem_map = {row["source_stem"]: row["target_stem"] for row in active}
    id_map = {row["source_id"]: row["target_id"] for row in active if row.get("source_id")}
    pattern = re.compile(r"(?<![A-Za-z0-9])(?:" + "|".join(re.escape(s) for s in sorted(stem_map, key=len, reverse=True)) + r"|[TASVIH]\d+)(?!\d)")

    def rename(text: str) -> str:
        return pattern.sub(lambda m: stem_map.get(m.group(), id_map.get(m.group(), m.group())), text)

    selected_equipment, selected_variants = [], []
    for row in active:
        key = row["source_stem"] + "_equipment"
        if key not in source_equipment or key not in source_variants:
            raise ValueError(f"{row['target_id']}: missing baseline equipment or variant {key}")
        block = source_equipment[key]
        if source_route_rows:
            matching = [candidate for candidate in source_route_rows
                        if candidate.get("global_id") == row["source_id"] and candidate.get("role") == row["role"]]
            if matching and row.get("source_entity") and matching[0].get("source_entity", "").lower() != row["source_entity"].lower():
                raise ValueError(f"{row['target_id']}: source Entity differs from baseline mapping")
        original_archetype = re.search(r"\barchetype\s*=\s*(\w+)", block)
        if not original_archetype or original_archetype.group(1) != row["archetype"]:
            raise ValueError(f"{row['target_id']}: baseline archetype mismatch")
        parent = roles[row["role"]]["parent"]
        if parent:
            block, count = re.subn(r"\bparent\s*=\s*\w+", "parent = " + parent, block)
            if count != 1:
                raise ValueError(f"{row['target_id']}: baseline parent missing or repeated")
        block = re.sub(r"\bvisual_level\s*=\s*\d+", "visual_level = " + row["target_id"][1:], block)
        selected_equipment.append(rename(block))
        selected_variants.append(rename(source_variants[key]))
    needed = {row["source_stem"] + "_entity" for row in active}
    while True:
        before = len(needed)
        for name in list(needed):
            block = source_entities.get(name)
            if block is None:
                raise ValueError(f"Missing baseline entity: {name}")
            needed.update(ref for ref in re.findall(r'"([^"\s]+_entity)"', block) if ref in source_entities)
        if len(needed) == before:
            break
    selected_entities = [rename(block) for name, block in source_entities.items() if name in needed]
    mesh_names = {m for block in selected_entities for m in re.findall(r'\bpdxmesh\s*=\s*"([^"]+)"', block)}
    # Entity text was renamed; identify original mesh declarations through the
    # original blocks and then rename their names/animation types together.
    original_mesh_names = {m for name in needed for m in re.findall(r'\bpdxmesh\s*=\s*"([^"]+)"', source_entities[name])}
    if len(mesh_names) != len(original_mesh_names):
        raise ValueError("Mesh name collision during semantic rename")
    chosen_meshes = []
    physical_paths = []
    external_meshes = []
    for name in sorted(original_mesh_names):
        block = source_meshes.get(name)
        if block is None:
            if name.startswith("GEO_"):
                raise ValueError(f"Missing baseline pdxmesh: {name}")
            external_meshes.append(name)
            continue
        mesh_path = re.search(r'\bfile\s*=\s*"([^"]+\.mesh)"', block)
        if mesh_path is None:
            raise ValueError(f"No physical mesh file in {name}")
        physical_paths.append(mesh_path.group(1))
        placeholder = "__PHYSICAL_MESH_PATH__"
        chosen_meshes.append(rename(block.replace(mesh_path.group(1), placeholder)).replace(placeholder, mesh_path.group(1)))
    for row in active:
        if not row.get("source_mesh"):
            continue
        original_entity = source_entities[row["source_stem"] + "_entity"]
        pdx_names = re.findall(r'\bpdxmesh\s*=\s*"([^"]+)"', original_entity)
        actual_meshes = []
        for pdx_name in pdx_names:
            declaration = source_meshes.get(pdx_name, "")
            actual_meshes.extend(re.findall(r'\bfile\s*=\s*"([^"]+\.mesh)"', declaration))
        if not any(PurePosixPath(path.lower()).name == PurePosixPath(row["source_mesh"].lower()).name for path in actual_meshes):
            raise ValueError(f"{row['target_id']}: source mesh differs from baseline declaration")
    aliases = []
    for row in active:
        pattern_text = roles[row["role"]]["visual_alias_pattern"]
        alias = re.sub(r"<[^>]+>", row["target_id"][1:], pattern_text)
        aliases.append(f'entity = {{ name = "{alias}" clone = "{row["target_stem"]}_entity" }}')
    if len(set(a.split('"')[1] for a in aliases)) != len(aliases):
        raise ValueError("Numeric visual alias collision")
    out.mkdir(parents=True)
    namespace, game_tag = prefix.replace("_", ""), country["game_tag"]

    def write(relative: str, content: str, bom: bool = False, cmd: bool = False):
        target = out / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8-sig" if bom else "ascii" if cmd else "utf-8",
                          newline="\r\n" if cmd else "\n")

    write(f"common/units/equipment/zz_{prefix}.txt", "equipments = {\n" + "\n".join(selected_equipment) + "\n}\n")
    write(f"gfx/entities/zz_{prefix}.asset", "\n\n".join(selected_entities + aliases) + "\n")
    write(f"gfx/entities/zz_{prefix}.gfx", "objectTypes = {\n" + "\n\n".join(chosen_meshes) + "\n}\n")
    effects = "\n".join("    " + block for block in selected_variants)
    events = (f"add_namespace = {namespace}\n"
              f"country_event = {{ id = {namespace}.1 hidden = yes is_triggered_only = yes immediate = {{\n"
              f" if = {{ limit = {{ is_ai = no original_tag = {game_tag} NOT = {{ has_country_flag = {namespace}_home_added }} }}\n"
              f"{effects}\n set_country_flag = {namespace}_home_added\n }}\n}} }}\n"
              f"country_event = {{ id = {namespace}.2 hidden = yes is_triggered_only = yes immediate = {{\n"
              f" if = {{ limit = {{ is_ai = no NOT = {{ original_tag = {game_tag} }} NOT = {{ has_country_flag = {namespace}_foreign_added }} }}\n"
              f"{effects}\n set_country_flag = {namespace}_foreign_added\n }}\n}} }}\n")
    write(f"events/{prefix}_variants.txt", events)
    write(f"common/on_actions/zz_{prefix}.txt", f"on_actions = {{ on_startup = {{ effect = {{ every_country = {{ limit = {{ is_ai = no original_tag = {game_tag} }} country_event = {{ id = {namespace}.1 }} }} }} }} }}\n")
    write(f"common/decisions/categories/{prefix}.txt", f"{namespace}_category = {{ visible = {{ is_ai = no }} }}\n")
    decisions = (f"{namespace}_category = {{\n"
                 f" {namespace}_add_home = {{ allowed = {{ always = yes }} visible = {{ is_ai = no original_tag = {game_tag} NOT = {{ has_country_flag = {namespace}_home_added }} }} available = {{ always = yes }} cost = 0 fire_only_once = yes complete_effect = {{ country_event = {{ id = {namespace}.1 }} }} ai_will_do = {{ factor = 0 }} }}\n"
                 f" {namespace}_add_foreign = {{ allowed = {{ always = yes }} visible = {{ is_ai = no NOT = {{ original_tag = {game_tag} }} NOT = {{ has_country_flag = {namespace}_foreign_added }} }} available = {{ always = yes }} cost = 0 fire_only_once = yes complete_effect = {{ country_event = {{ id = {namespace}.2 }} }} ai_will_do = {{ factor = 0 }} }}\n"
                 "}\n")
    write(f"common/decisions/{prefix}.txt", decisions)
    for language, field in (("english", "name_en"), ("simp_chinese", "name_zh")):
        lines = [f"l_{language}:"]
        for row in active:
            stem = row["target_stem"]
            value = row[field]
            if role_probe:
                value += f"（{row['role']} 定位测试）" if language == "simp_chinese" else f" ({row['role']} role test)"
            value = value.replace('"', '\\"')
            for key in (stem + "_variant_name", stem + "_equipment", stem + "_equipment_short",
                        f"{game_tag}_{stem}_equipment", f"{game_tag}_{stem}_variant_name", stem + "_entity"):
                lines.append(f' {key}:0 "{value}"')
        title = (country["mod_name"], f"Import {tag} models") if language == "english" else (country["mod_name"], f"导入 {tag} 模型")
        lines += [f' {namespace}_category:0 "{title[0]}"', f' {namespace}_add_home:0 "{title[1]}"', f' {namespace}_add_foreign:0 "{title[1]}"']
        write(f"localisation/replace/{prefix}_l_{language}.yml", "\n".join(lines) + "\n", bom=True)
    write("descriptor.mod", f'version="{country["version"]}"\nname="{country["mod_name"]}"\ntags={{ "Graphics" "Military" }}\nsupported_version="{country["supported_version"]}"\n')
    launcher = f"{prefix.upper()}.mod"
    install = f'''@echo off
setlocal EnableExtensions
for %%I in ("%~dp0.") do set "MOD_DIR=%%~fI"
for /f "usebackq delims=" %%I in (`powershell -NoProfile -Command "[Environment]::GetFolderPath('MyDocuments')"`) do set "DOCS=%%I"
if not defined DOCS (echo Could not locate Documents.& exit /b 1)
set "REGISTER_DIR=%DOCS%\\Paradox Interactive\\Hearts of Iron IV\\mod"
set "TARGET=%REGISTER_DIR%\\{launcher}"
if exist "%TARGET%" (
  findstr /c:"{country['mod_name']}" "%TARGET%" >nul
  if errorlevel 1 (echo Refusing to replace a different launcher entry.& exit /b 1)
)
if not exist "%REGISTER_DIR%" mkdir "%REGISTER_DIR%"
if errorlevel 1 (echo Could not create launcher directory.& exit /b 1)
>"%TARGET%" (
  echo version="{country['version']}"
  echo name="{country['mod_name']}"
  echo tags={{ "Graphics" "Military" }}
  echo supported_version="{country['supported_version']}"
  echo path="%MOD_DIR:\\=/%"
)
if errorlevel 1 (echo Install failed.& exit /b 1)
echo Installed: "%TARGET%"
exit /b 0
'''
    uninstall = f'''@echo off
setlocal EnableExtensions
for /f "usebackq delims=" %%I in (`powershell -NoProfile -Command "[Environment]::GetFolderPath('MyDocuments')"`) do set "DOCS=%%I"
if not defined DOCS (echo Could not locate Documents.& exit /b 1)
set "TARGET=%DOCS%\\Paradox Interactive\\Hearts of Iron IV\\mod\\{launcher}"
if not exist "%TARGET%" exit /b 0
findstr /c:"{country['mod_name']}" "%TARGET%" >nul
if errorlevel 1 (echo Refusing to remove a different launcher entry.& exit /b 1)
del "%TARGET%"
exit /b %errorlevel%
'''
    write("install.cmd", install, cmd=True)
    write("uninstall.cmd", uninstall, cmd=True)
    # Copy only directories containing selected pdxmesh files. Their mesh and
    # animation filenames remain physical; logical texture names are renamed.
    copied = set()
    required_animations = set(re.findall(r'\banimation\s*=\s*\{[^}]*\btype\s*=\s*"(GEO_[^"]+)"',
                                         "\n".join(chosen_meshes)))
    for path_text in physical_paths:
        relative = PurePosixPath(path_text)
        if relative.is_absolute() or ".." in relative.parts:
            raise ValueError(f"Unsafe physical path: {path_text}")
        directory = relative.parent
        if directory in copied:
            continue
        copied.add(directory)
        origin = baseline / Path(*directory.parts)
        if not origin.is_dir():
            raise ValueError(f"Missing resource directory: {origin}")
        for file in origin.rglob("*"):
            if not file.is_file():
                continue
            sub = file.relative_to(baseline)
            new_name = rename(file.name) if file.suffix.lower() == ".dds" else file.name
            if selected_id and file.name.lower() == "animations.asset":
                new_name = f"animations_{prefix}.asset"
            target = out / sub.parent / new_name
            target.parent.mkdir(parents=True, exist_ok=True)
            if file.suffix.lower() == ".asset":
                content = rename(file.read_text(encoding="utf-8-sig"))
                if selected_id and file.name.lower() == "animations.asset":
                    animations = named_blocks(content, "animation")
                    content = "\n\n".join(block for name, block in animations.items()
                                           if name in required_animations) + "\n"
                target.write_text(content, encoding="utf-8", newline="\n")
            else:
                shutil.copy2(file, target)
    (out / "mapping").mkdir(exist_ok=True)
    with (out / "mapping/routes.csv").open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(("country", "source_id", "target_id", "source_stem", "target_stem", "role", "archetype"))
        for row in active:
            writer.writerow((tag, row["source_id"], row["target_id"], row["source_stem"], row["target_stem"], row["role"], row["archetype"]))
    write("mapping/external_meshes.txt", "\n".join(external_meshes) + "\n")
    write("README.md", f"# {country['mod_name']}\n\n由统一编译表生成，{len(active)} 条已启用模型。源包：{country['source_package']}。\n" +
          ("定位覆盖测试包，名称包含定位测试括号；请勿与正式包同时启用。\n" if role_probe else "请单独启用并开新战役验证。\n"))
    verify_package(out, active, roles, prefix, namespace, physical_paths)
    return out


def verify_package(out: Path, active: list[dict[str, str]], roles: dict[str, dict[str, str]],
                   prefix: str, namespace: str, physical_paths: list[str]) -> None:
    equipment = (out / f"common/units/equipment/zz_{prefix}.txt").read_text(encoding="utf-8-sig")
    events = (out / f"events/{prefix}_variants.txt").read_text(encoding="utf-8-sig")
    asset = (out / f"gfx/entities/zz_{prefix}.asset").read_text(encoding="utf-8-sig")
    gfx = (out / f"gfx/entities/zz_{prefix}.gfx").read_text(encoding="utf-8-sig")
    expected = {row["target_stem"] + "_equipment" for row in active}
    actual = set(equipment_blocks(equipment))
    if actual != expected:
        raise ValueError(f"Equipment set mismatch: {sorted(expected - actual)[:3]}")
    for row in active:
        key = row["target_stem"] + "_equipment"
        block = equipment_blocks(equipment)[key]
        number = row["target_id"][1:]
        if not re.search(r"\bvisual_level\s*=\s*" + re.escape(number) + r"\b", block):
            raise ValueError(f"Visual level mismatch: {key}")
        if events.count("type = " + key + " ") != 2:
            raise ValueError(f"Variant event missing or duplicate: {key}")
        alias = re.sub(r"<[^>]+>", number, roles[row["role"]]["visual_alias_pattern"])
        if asset.count('name = "' + alias + '"') != 1:
            raise ValueError(f"Numeric alias missing or duplicate: {alias}")
        if row["target_stem"] + "_entity" not in asset:
            raise ValueError(f"Semantic entity missing: {row['target_stem']}")
    for path_text in physical_paths:
        if not (out / Path(*PurePosixPath(path_text).parts)).is_file():
            raise ValueError(f"Physical mesh missing: {path_text}")
    for block in named_blocks(gfx, "pdxmesh").values():
        match = re.search(r'\bfile\s*=\s*"([^"]+\.mesh)"', block)
        if not match:
            raise ValueError("pdxmesh without physical mesh")
        directory = (out / Path(*PurePosixPath(match.group(1)).parts)).parent
        for texture in re.findall(r'texture_(?:diffuse|normal|specular)\s*=\s*"([^"]+)"', block):
            if not (directory / texture).is_file():
                raise ValueError(f"Texture missing: {directory / texture}")
    animations = "\n".join(p.read_text(encoding="utf-8-sig") for p in (out / "gfx/models/units").rglob("*.asset"))
    animation_names = set(re.findall(r'\bname\s*=\s*"([^"]+)"', animations))
    for name in re.findall(r'\banimation\s*=\s*\{[^}]*\btype\s*=\s*"(GEO_[^"]+)"', gfx):
        if name not in animation_names:
            raise ValueError(f"Animation missing: {name}")
    language_keys = []
    for lang in ("english", "simp_chinese"):
        path = out / f"localisation/replace/{prefix}_l_{lang}.yml"
        if not path.read_bytes().startswith(b"\xef\xbb\xbf"):
            raise ValueError(f"Localisation BOM missing: {path}")
        content = path.read_text(encoding="utf-8-sig")
        keys = re.findall(r"(?m)^\s*([^\s:]+):0", content)
        if len(keys) != len(set(keys)):
            raise ValueError(f"Duplicate localisation key in {path}")
        language_keys.append(set(keys))
    if language_keys[0] != language_keys[1]:
        raise ValueError("English and Chinese keys differ")
    if namespace + ".1" not in events or namespace + ".2" not in events:
        raise ValueError("Startup or foreign event missing")


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def rebuild_country_declarations(target: Path, tag: str, index: dict, prefix: str | None = None) -> None:
    """Emit each shared Entity/pdxmesh exactly once from model fragments."""
    fragment_dir = target / "mapping/geo_model_fragments" / tag
    shared = index.setdefault("shared_declarations", {})
    previous = shared.get(tag, {})
    prefix = prefix or next((record["prefix"] for record in index.get("countries", {}).values()
                             if record.get("country") == tag), previous.get("prefix", "geo_" + tag.lower()))
    old_prefix = previous.get("prefix", "geo_" + tag.lower())
    for extension, keyword in (("asset", "entity"), ("gfx", "pdxmesh")):
        destination = target / f"gfx/entities/zz_{prefix}_shared.{extension}"
        old_path = target / f"gfx/entities/zz_{old_prefix}_shared.{extension}"
        if old_path.is_file() and previous.get(extension) != sha256(old_path):
            raise ValueError(f"Shared declaration was edited: {old_path}")
        blocks = {}
        for source in sorted(fragment_dir.glob("*." + extension)):
            content = source.read_text(encoding="utf-8-sig")
            for name, block in named_blocks(content, keyword).items():
                normalized = block.strip()
                if name in blocks and blocks[name] != normalized:
                    raise ValueError(f"Conflicting shared {keyword}: {name}")
                blocks[name] = normalized
        if blocks:
            destination.parent.mkdir(parents=True, exist_ok=True)
            content = "\n\n".join(blocks.values()) + "\n"
            if extension == "gfx":
                content = "objectTypes = {\n" + content + "}\n"
            destination.write_text(content, encoding="utf-8", newline="\n")
            shared.setdefault(tag, {})[extension] = sha256(destination)
            shared[tag]["prefix"] = prefix
            if old_path != destination:
                old_path.unlink(missing_ok=True)
        else:
            old_path.unlink(missing_ok=True)
            shared.pop(tag, None)


def ensure_shared_mod(target: Path, country: dict[str, str]) -> None:
    """Initialize a shared mod root; an existing mod keeps its own descriptor."""
    if target.exists():
        if not (target / "descriptor.mod").is_file():
            raise ValueError(f"Target is not a mod root (descriptor.mod missing): {target}")
        return
    target.mkdir(parents=True)
    (target / "descriptor.mod").write_text(
        f'version="{country["version"]}"\nname="GEO 5.0 - Combined Countries"\n'
        f'tags={{ "Graphics" "Military" }}\nsupported_version="{country["supported_version"]}"\n', encoding="utf-8")
    launcher = "GEO5_MAIN.mod"
    (target / "install.cmd").write_text(f'''@echo off
setlocal EnableExtensions
for %%I in ("%~dp0.") do set "MOD_DIR=%%~fI"
for /f "usebackq delims=" %%I in (`powershell -NoProfile -Command "[Environment]::GetFolderPath('MyDocuments')"`) do set "DOCS=%%I"
if not defined DOCS (echo Could not locate Documents.& exit /b 1)
set "REGISTER_DIR=%DOCS%\\Paradox Interactive\\Hearts of Iron IV\\mod"
set "TARGET=%REGISTER_DIR%\\{launcher}"
if exist "%TARGET%" (
  findstr /c:"GEO 5.0 - Combined Countries" "%TARGET%" >nul
  if errorlevel 1 (echo Refusing to replace a different launcher entry.& exit /b 1)
)
if not exist "%REGISTER_DIR%" mkdir "%REGISTER_DIR%"
>"%TARGET%" (
  echo version="{country['version']}"
  echo name="GEO 5.0 - Combined Countries"
  echo tags={{ "Graphics" "Military" }}
  echo supported_version="{country['supported_version']}"
  echo path="%MOD_DIR:\\=/%"
)
if errorlevel 1 (echo Install failed.& exit /b 1)
echo Installed: "%TARGET%"
exit /b 0
''', encoding="ascii", newline="\r\n")
    (target / "uninstall.cmd").write_text(f'''@echo off
setlocal EnableExtensions
for /f "usebackq delims=" %%I in (`powershell -NoProfile -Command "[Environment]::GetFolderPath('MyDocuments')"`) do set "DOCS=%%I"
if not defined DOCS (echo Could not locate Documents.& exit /b 1)
set "TARGET=%DOCS%\\Paradox Interactive\\Hearts of Iron IV\\mod\\{launcher}"
if not exist "%TARGET%" exit /b 0
findstr /c:"GEO 5.0 - Combined Countries" "%TARGET%" >nul
if errorlevel 1 (echo Refusing to remove a different launcher entry.& exit /b 1)
del "%TARGET%"
exit /b %errorlevel%
''', encoding="ascii", newline="\r\n")


def import_country(package: Path, target: Path, country: dict[str, str],
                   model_ids: list[str], selected_id: str | None = None) -> dict[str, int]:
    """Merge one verified package into a shared mod, tracking file ownership."""
    target = target.resolve()
    if target == package.resolve() or target.is_relative_to(package.resolve()):
        raise ValueError("Target mod cannot be inside the generated package")
    excluded = {"descriptor.mod", "install.cmd", "uninstall.cmd", "README.md"}
    incoming = {}
    for file in package.rglob("*"):
        if not file.is_file():
            continue
        relative = file.relative_to(package)
        if relative.parts[0] == "mapping" or file.name in excluded:
            continue
        name = relative.as_posix()
        if relative.parts[:2] == ("gfx", "entities") and file.suffix in {".asset", ".gfx"}:
            if not selected_id:
                raise ValueError("Shared import requires individual model packages")
            name = f"mapping/geo_model_fragments/{country['country']}/{selected_id}.{file.suffix[1:]}"
        incoming[name] = file
    incoming_hashes = {name: sha256(file) for name, file in incoming.items()}
    index_path = target / IMPORT_INDEX
    if target.exists() and not (target / "descriptor.mod").is_file():
        raise ValueError(f"Target is not a mod root: {target}")
    index = json.loads(index_path.read_text(encoding="utf-8")) if index_path.is_file() else {"countries": {}}
    owners = index.get("countries", {})
    unit_key = country["country"] + (":" + selected_id if selected_id else ":*")
    for other_key, record in owners.items():
        if other_key != unit_key and record.get("country") == country["country"] and set(record.get("models", [])) & set(model_ids):
            raise ValueError(f"Models already imported by {other_key}; remove or update that import unit first")
    old = owners.get(unit_key, {}).get("files", {})
    for name, digest in incoming_hashes.items():
        other_hashes = {record.get("files", {})[name] for tag, record in owners.items()
                        if tag != unit_key and name in record.get("files", {})}
        if other_hashes and other_hashes != {digest}:
            raise ValueError(f"Another country owns a different version of: {name}")
        destination = target / Path(name)
        if destination.is_file():
            current = sha256(destination)
            if name in old:
                if current != old[name]:
                    raise ValueError(f"Previously imported file was edited: {name}")
            elif current != digest:
                raise ValueError(f"Target file collision: {name}")
    obsolete = set(old) - set(incoming)
    for name in obsolete:
        destination = target / Path(name)
        if destination.is_file() and sha256(destination) != old[name]:
            raise ValueError(f"Obsolete imported file was edited: {name}")
    ensure_shared_mod(target, country)
    copied = 0
    for name, origin in incoming.items():
        destination = target / Path(name)
        destination.parent.mkdir(parents=True, exist_ok=True)
        if not destination.is_file() or sha256(destination) != incoming_hashes[name]:
            shutil.copy2(origin, destination)
            copied += 1
        if sha256(destination) != incoming_hashes[name]:
            raise ValueError(f"Imported file failed checksum verification: {name}")
    for name in obsolete:
        if not any(name in record.get("files", {}) for tag, record in owners.items() if tag != unit_key):
            (target / Path(name)).unlink(missing_ok=True)
    owners[unit_key] = {"country": country["country"], "models": model_ids,
                        "prefix": country["output_prefix"], "files": incoming_hashes}
    rebuild_country_declarations(target, country["country"], index, country["output_prefix"])
    index_path.parent.mkdir(parents=True, exist_ok=True)
    staging = index_path.with_suffix(".json.tmp")
    staging.write_text(json.dumps(index, ensure_ascii=False, indent=2), encoding="utf-8")
    staging.replace(index_path)
    return {"files": copied, "removed_old_files": len(obsolete)}


def remove_import(target: Path, unit_key: str) -> int:
    """Remove only files still matching this import unit's recorded checksums."""
    index_path = target / IMPORT_INDEX
    if not index_path.is_file():
        return 0
    index = json.loads(index_path.read_text(encoding="utf-8"))
    owners = index.get("countries", {})
    record = owners.get(unit_key)
    if record is None:
        return 0
    files = record.get("files", {})
    for name, digest in files.items():
        path = target / Path(name)
        if path.is_file() and sha256(path) != digest:
            raise ValueError(f"Cannot remove edited imported file: {name}")
    removed = 0
    for name in files:
        if not any(name in other.get("files", {}) for key, other in owners.items() if key != unit_key):
            path = target / Path(name)
            if path.is_file():
                path.unlink()
                removed += 1
    del owners[unit_key]
    rebuild_country_declarations(target, record["country"], index)
    staging = index_path.with_suffix(".json.tmp")
    staging.write_text(json.dumps(index, ensure_ascii=False, indent=2), encoding="utf-8")
    staging.replace(index_path)
    return removed


def main() -> int:
    parser = argparse.ArgumentParser(description="Build GEO country packages from the normalized workbook")
    parser.add_argument("action", choices=("validate", "build", "import", "sync", "probe"))
    parser.add_argument("--country", required=True, help="Source country tag or ALL")
    parser.add_argument("--model", help="Optional single enabled target_id within --country")
    parser.add_argument("--workbook", type=Path, default=DEFAULT_BOOK)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--target-mod", type=Path, default=DEFAULT_SHARED_MOD,
                        help="Shared mod root for the import action (default: GEO5.0/GEO5_MAIN)")
    args = parser.parse_args()
    if args.model and args.country.upper() == "ALL":
        parser.error("--model requires one country, not ALL")
    if args.model:
        args.model = args.model.upper()
    tables = workbook_rows(args.workbook)
    for sheet in ("Countries", "Models", "Roles"):
        if sheet not in tables:
            raise SystemExit(f"Missing sheet: {sheet}")
    if args.action == "probe" and "RoleTests" not in tables:
        raise SystemExit("Missing sheet: RoleTests")
    countries = {row["country"]: row for row in tables["Countries"]}
    roles = {row["role"]: row for row in tables["Roles"]}
    selected = list(countries) if args.country.upper() == "ALL" else [args.country.upper()]
    result = []
    failed = False
    for tag in selected:
        if tag not in countries:
            print(f"{tag}: unknown country")
            failed = True
            continue
        selected_models = [row for row in tables["Models"] if row["country"] == tag
                           and row["enabled"].lower() == "yes"
                           and (args.model is None or row["target_id"] == args.model)]
        probe_ids = set()
        if args.action == "probe":
            if args.model:
                parser.error("probe uses RoleTests selections, not --model")
            probe_rows = [row for row in tables["RoleTests"] if row["country"] == tag and row["enabled"].lower() == "yes"]
            probe_ids = {row["target_id"] for row in probe_rows}
            for row in probe_rows:
                if not any(model["target_id"] == row["target_id"] and model["role"] == row["role"]
                           for model in selected_models):
                    print(f"{tag}: RoleTests selection is not an enabled model with matching role: {row['target_id']}")
                    return 1
            if len(probe_ids) != len(probe_rows) or len({row["role"] for row in probe_rows}) != len(probe_rows):
                print(f"{tag}: duplicate model or role in RoleTests")
                return 1
            selected_models = [row for row in selected_models if row["target_id"] in probe_ids]
        problems = check_manifest(countries[tag], tables["Models"], roles) if selected_models else []
        invalid_enabled = [row["target_id"] for row in tables["Models"] if row["country"] == tag
                           and row["enabled"].lower() not in {"yes", "no"}]
        if invalid_enabled and not selected_models:
            problems.append(f"invalid enabled value: {invalid_enabled[:3]}")
        if not selected_models and args.action != "sync":
            problems.append(f"no enabled model for selection: {args.model or tag}")
        if problems:
            result.append({"country": tag, "status": "blocked", "issues": problems[:10]})
            failed = True
            continue
        if args.action == "validate":
            result.append({"country": tag, "status": "ready", "enabled": len(selected_models), "model": args.model})
        elif args.action in {"build", "probe"}:
            try:
                path = compile_country(countries[tag], tables["Models"], roles, args.output,
                                       args.model, probe_ids if args.action == "probe" else None,
                                       args.action == "probe")
                result.append({"country": tag, "status": "built", "models": len(selected_models), "path": str(path)})
            except Exception as exc:
                result.append({"country": tag, "status": "failed", "issues": [str(exc)]})
                failed = True
        else:
            try:
                imported = 0
                files = 0
                removed = 0
                with tempfile.TemporaryDirectory(prefix="geo_import_") as temporary:
                    packages = [(row["target_id"], compile_country(countries[tag], tables["Models"],
                                 roles, Path(temporary), row["target_id"])) for row in selected_models]
                    for ident, package in packages:
                        counts = import_country(package, args.target_mod, countries[tag], [ident], ident)
                        imported += 1
                        files += counts["files"]
                        removed += counts["removed_old_files"]
                if args.action == "sync":
                    index_path = args.target_mod / IMPORT_INDEX
                    if index_path.is_file():
                        index = json.loads(index_path.read_text(encoding="utf-8"))
                        keep = {tag + ":" + row["target_id"] for row in selected_models}
                        obsolete_units = [key for key, record in index.get("countries", {}).items()
                                          if record.get("country") == tag and key not in keep
                                          and (args.model is None or key == tag + ":" + args.model)]
                        for key in obsolete_units:
                            removed += remove_import(args.target_mod, key)
                result.append({"country": tag, "model": args.model, "status": "synchronized" if args.action == "sync" else "imported",
                               "target_mod": str(args.target_mod.resolve()), "models": imported,
                               "files_copied": files, "files_removed": removed})
            except Exception as exc:
                result.append({"country": tag, "status": "failed", "issues": [str(exc)]})
                failed = True
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
