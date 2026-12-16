# HIO4-Model Studio 4.4.0

[Download 4.4 for Windows x64](https://github.com/OBSERVERcode/HIO4-Model-Studio/releases/tag/v4.4.0) · [简体中文](README.zh-CN.md)

**English is the default.** Choose **Settings → Interface language → 简体中文** to switch without changing saved names or the localization files generated for the game.

## From a catalog entry to a game model

[Model routes, named icons and test localization keys](docs/routes.md) · [中文链路说明](docs/routes.zh-CN.md)

Studio opens the editable UTT project with 963 model records and 870 icon records. The project is catalog data. It requires a local UTT installation for previews. Future Studio releases will ship the software and catalog only. The optional patch below remains available with 4.4.0.

### 1. Find a model and trace its source

The Equipment Roles page shows level I, the equipment category. The library expands II (equipment group) → III (role) → IV (series) → V (family). Individual appearances sit below V. The selected US M109 shows its 3D preview, equipment icon and 1965 assignment. The source tree on the right traces the equipment, entity, mesh and original DDS. Click a file name to copy its path.

![US M109, equipment icon, series and family with source references](docs/images/source-tree.png)

### 2. Check the planned patch

For the same entry, blue indicates a host reference, green an addition and orange an override. Follow the year default to the visual level, generated alias, clone source and production sprite. The plan reflects the saved project. Check final line numbers after staging.

![Proposed M109 technology, model and icon bindings](docs/images/planned.png)

### 3. Inspect the host and export reports

![Game roles under UTTNH 3.0 with level I in the sidebar](docs/images/roles.png)

![Build and Publish with separate classification and route exports](docs/images/publish.png)

## UTT patch 1.2.5

The separate **UTT-Named-Models-1.2.5.zip** is for players. Studio is optional. Extract the folder and the adjacent .mod file together into your Documents/Paradox Interactive/Hearts of Iron IV/mod directory. Enable [Ultimate Tech Tree: New Horizons 3.0](https://steamcommunity.com/sharedfiles/filedetails/?id=3413890094) first and load the patch after it. Use a new game. Disable older versions of the same patch.

The patch targets HOI4 1.20.x. It includes generated script overrides, localization and a cover. Previews and in-game assets depend on local installations. Rebuild after a host update. The 188 gameplay files match the tested E Bind All – Year Defaults baseline. Some derived roles can show a second appearance for their own year. This build retains shared access across years and the default for the current year.

## HIO4-Model Studio

[Catalog rules and AI review](Catalog-rules.en.md)

[UTT E technical specification (Chinese)](UTT-E.md)



A Windows model manager for Hearts of Iron IV mods. Browse by country, year and equipment role, trace technology, equipment, model and icon links, export Excel reports and stage a local mod build.

## Open the catalog

1. Download **HIO4-Model-Studio-4.4.0-win-x64.zip** from Releases. GitHub’s **Code → Download ZIP** contains the source tree for developers.
2. Extract the entire archive into a writable folder and double-click `Start.cmd`. Electron and Python are bundled.
3. On first launch the app creates **UTT · Model Catalog**. Browsing, searching and exporting work offline without the game. The interface language can be switched independently of saved Chinese and English names.

The snapshot includes 963 model records and 870 icon links. One source asset can serve several countries, equipment entries or technologies. The patch uses 1,059 named land and air registrations. The modern carrier and battleship each have one GEN record for a shared default pool. Eight shared escort entries use the UTT destroyer role, with two entries in 1970, three in 1980 and three in 1990. Rows 599–606 of the credits list Shared naval without entity keys, so the catalog retains the original UTT names. Some labels and roles were inferred from the original registrations.

## Select a mod

Open **Model Library → Select Mod** and choose UTTNH 3.0. Select **Find UTT automatically** or browse to `steamapps/workshop/content/394360/3413890094`. Select the game folder containing `hoi4.exe` if necessary, then save. For this catalog, keep UTT as the host. Switching between the base game and UTTNH 3.0 selects different equipment and technology mappings. Each target remembers its paths, masks and import settings. Several UTT years can map to one base-game chassis, causing conflicting defaults. Missing UTT files disable the model and icon previews for this catalog.

The game role view includes a UTT snapshot with 54 land and air roles, 382 technology links and three naval pools. Expand a year to inspect the technology, equipment, base and sprite. The builder reads the installed UTT files again. The default name format is `[1990] Model` with no author prefix. The author remains part of the internal ID. The preview only shows errors next to the author. Hover for the full message.

To build the included patch from a clean copy of the bundled project, run `python tools/export_utt.py ./out` in the repository root with the game and UTT installed. The command uses Studio’s build and publish actions. To include your edits, use Build & Publish in Studio. Keep the output path short.

Shared entries (GEN) appear directly below Unclassified. The 3D camera targets the center of the bounding box and frames the model from the front with its nose pointing down and right. Initial distance adapts to the geometry and viewport. Drag to orbit and scroll to zoom.

## Use local assets

3D previews and UTT patch builds require local copies of the game and [Ultimate Tech Tree: New Horizons 3.0](https://steamcommunity.com/sharedfiles/filedetails/?id=3413890094). Studio looks for Steam and UTT in Steam libraries. For a different location, open PowerShell in the extracted folder and adapt these paths.

```powershell
$env:HIO4_GAME_ROOT = 'E:\SteamLibrary\steamapps\common\Hearts of Iron IV'
$env:HIO4_UTT_ROOT = 'E:\SteamLibrary\steamapps\workshop\content\394360\3413890094'
.\Start.cmd
```

Game, DLC and UTT meshes, textures and icon images are excluded. The viewer shows static models with collision boxes hidden by default. AI services are optional. Review the provider and data sent before configuring your own key.

## Export Excel reports

Open **Build & Publish → Classification and route reports**. The app displays the output path. By default, files go into `exports` beside the active project database. Repeated exports replace files of the same name.

| File | Contents | Import |
| --- | --- | --- |
| `hio4-classification.xlsx` | One row per record with ID, country, names, year, categories, roles, author and status | No |
| `hio4-routes.xlsx` | Separate model and icon sheets with recipient and route details. Recorded fields describe the original registration alongside current catalog choices | No |
| `hio4-project.xlsx` | Editable maintenance workbook with UUIDs, paths, links and numbering registry. Preview differences before applying changes | Yes |

Use the first two for sharing. Review local paths before distributing a maintenance workbook. Close Studio and back up `HIO4 Studio/data` before upgrading. Extract upgrades separately and restore your data folder before first launch to continue your work. The sample never replaces an existing project.

## Build and publish


- The named UTT patch defaults to the English cover. Choose the Chinese version, a local PNG or JPEG, or no cover. Studio copies the image and sets picture in descriptor.mod.
- PTZ89 and ZTZ 88A belong to PRC only. Ship names come from the game. The shared naval entries use default_pool in the route report. Load UTTNH 3.0 before your patch.

## Run from source

Recommended environment is Windows x64, Node.js 24 and Python 3.12. Keep the directory layout intact. The kernel uses templates and compiler modules under `deps`. Installing dependencies requires network access.

```powershell
cd 'HIO4 Studio'
npm ci
npm run build
$env:HIO4_PYTHON = (Get-Command python.exe).Source
npm run desktop
```

From the repository root, run `python -B tests/test_offline.py` to verify sample loading, bilingual reports and maintenance workbook round trips. Run `python tools/package_windows.py --help` for packaging. Supply a clean, self-contained Python 3.12 x64 runtime with its standard library and DLLs. Keep personal data, credentials and game assets out of version control.

This is an unofficial tool. The original game and mod assets belong to their respective owners. Credits go to Paradox, the UTTNH team and the original contributors. The catalog references UTTNH Wargame Asset Credits. See the bundled runtime licenses and `THIRD-PARTY-NOTICES.txt` for third-party notices.

## Catalog roles and host selection

Switch hosts on either equipment page. [The default mapping table](Host-mappings.md) covers 240 catalog roles. 17 use different targets and 223 share the same target. A blue dot follows a host-specific role and its ancestors, even during searches. Extra tiers in a shared role alone do not add a dot.

Batch extraction keeps the original game position as evidence. Unique reverse matches are suggested locally. Select among ambiguous candidates during preparation. Optional AI review sends a typed game label and candidate labels to your configured provider only on request. It does not search for model identities or apply changes automatically. Edit, save or restore one-to-many mappings on the catalog page. Overrides are project- and host-specific. For UTT registrations, only the primary target inherits preferred-default status. Available technologies, adapters and resources are still required for generation.

The sample now routes the M577G command vehicle entry to armored support vehicles. The original record is preserved. The sample enables it through a national pool.

## Roles and technology years

Switch between catalog roles and game roles in the model manager. Seventeen PRC registrations with the same entity and appearance now share one entry and retain four UTT targets, their earliest project years and the source records. Su-27SK is a member of the SU27 fighter family. The catalog uses project labels and years, some inferred from game registrations.

Open a verified game role to see its read-only three-level classification and host definitions. Expand a technology to inspect its equipment, base, parent, visual level and files. The vanilla snapshot includes 204 dated tiers and 45 special-project associations. Undated unlocks show the special project or a notice. Developers can refresh the snapshot using `python tools/vanilla_tiers.py GAME_ROOT` with a local installation.

In the model editor, choose an exact technology per host and role or revert to automatic selection. Manual choices reserve their tiers first. Within each recipient and role, automatic selection starts at the latest tier on or before the service year. If that tier has another entry and the next tier is empty, the closest model with a service year strictly between the two may move up once. Model ID breaks ties. For example, 1985 and 1989 can map to 1985 and 1990, while 1989 alone stays in 1985. Review unresolved ties and service dates before the first tier. Selection leaves the service year unchanged.

## Chassis defaults and production icons

Choose a tier and mark the default in the model editor. Save, then expand the technology under game roles to inspect the assigned visual level, the host value and national defaults. The parent appears only inside a tier. Each tier initially shows fields through visual_level. Expand Default models and icons for national entries and source files, or Source files when there are no defaults. In the UTT named import, the chassis and its default share a high level. Extra models use lower levels. Countries share the chassis level and have their own sprite aliases. Clear an existing default for the same recipient and target before replacing it.

The US 1980 and 1990 UTT tiers use 90007 and 90009. A linked default icon follows the chosen equipment through GFX_USA_modern_tank_chassis_7_medium or GFX_USA_modern_tank_chassis_9_medium. An explicit production override takes priority. If no image is available, the host binding remains. Technology graphics use separate keys such as GFX_USA_main_battle_tank_chassis_9_medium. Designer icons_weight controls candidate preference independently of production. Initial selection in the designer still needs in-game confirmation. Inspect mapping/model_import.json and mapping/chassis_icons.json after building.

### Level IV model series and family technology

Level IV groups families within a role, for example F-16A and F-16C under F-16. Each family selects the host technology and the exact equipment key. Manual choices win. UTT entries keep their original tier even when the service year is edited. Additional models use the latest supported year at or before service entry. Appearances inherit their base model's tier unless explicitly overridden. Reused appearances retain the earliest registration per country and role. Catalog years may come from the game.

### Visual identity and labels
IV shows the series and V the family name. Saving source or binding changes, merging prepared imports and staging a build compare SHA-256 hashes of resolved meshes and effective textures after clone and material overrides. Within a country, recipient and route set, enabled and earlier registrations take precedence. Different skins and cross-country bindings remain distinct. Missing files and custom overrides skip automatic merging. Staging only changes the output. Unverified labels use the source name.

Settings → In-game names accepts a template such as [year] {name}. Fields are author, country, year and name. Square brackets remain visible. Braces insert plain values. The name is appended when omitted. Select English, Chinese or game language.

### Original icon lookup
Connect UTT and use Settings → UTT icon matching. The scan follows technology unlocks, country-specific numbered equipment, production and technology sprites, designer pools and model aliases. Existing bindings are preserved. Tier art requires matching visual identity and may be shared by multiple skins. A unique named sprite can also be reused for the same entity and technology. The package stores references only.

A gray dot marks missing active icon bindings, including inside collapsed groups. The two shared modern capital ship entries reference base game hull sprites without bundling the textures.

On Build & Publish, select Patch or Standalone before staging. This saves the project setting. Patches retain host dependencies. Standalone merges local host files in standard mod directories, preserving relative paths. Review the staged mode and dependencies before publishing.

## US modern tank icons in UTT

In the December 16 test, replacing the original country and shared icon pools and registering each texture only on its numbered chassis isolated the US icons by year. The 1980 and 1990 entries both had icons_weight = 1 on separate chassis. The scope came from the registration key.

## 4.4.0 Research-based named icons

The UTT E exporter uses the production sprite and unambiguous variant sprite for the main equipment. Auxiliary equipment receives GFX_TAG_equipment_medium in interface/hm_technology_gallery.gfx. The national equipment key and its _short form reuse the localized model name, year and appearance number. Other views reading these keys can change too. Generic labels and country suffixes remain game-controlled. Technology art stays separate.

The modern tank test showed named entries in ascending numeric order and new icons on older chassis after research. The game builds the list. The numeric formula and initial selection are unconfirmed. Static yearly lists missed later unlocks and has_tech in graphic_db produced Invalid Scope None errors.

The exporter clears explicit icon pools across managed families and all numbered tiers, including older light tanks, in stock, installed DLC and UTT files. This includes national and default scopes. Changes to shared defaults can affect other nations. Mixed pools retain their models. Direct naval pools remain separate. Rebuild after host or DLC changes and load after UTT.

UTT levels 402 and 403 both reference USA_M60_entity. This catalog keeps M48A1 in 1955 and restores M60 with USA/LAND/m3.dds in 1960.

CAS appearances also register on the matching naval bomber role at export, keeping carrier and land frames separate and skipping existing entries.


## Publishing to the same folder

Staging leaves the live folder untouched. Publishing over a managed version asks for confirmation. Cancel keeps the stage. Confirm saves the current folder as .previous and timestamps older backups. Unmanaged files, edited files and unrelated projects remain protected.

## Workshop media and translations

Choose one shared cover, drop PNG or JPEG files and use + or drag to reorder. Staging preserves original images in workshop/images. Upload them from the Workshop page. Select a language and type or import UTF-8 BBCode to include it. Blank titles use the heading or launcher name. Staging writes workshop/titles, workshop/descriptions and a combined document.

To update an existing item, sign in to Steam, configure the game path, save your item ID and confirm the language list. Desktop text sync supports the recognized HOI4 Windows Steamworks 1.46 DLL only. Each enabled language requires a description. Text is submitted as written. Completed updates are not reverted on partial failure. Excluding a draft does not delete existing translations. Files, images and visibility remain unchanged. See [Steamworks](https://partner.steamgames.com/doc/api/ISteamUGC#SetItemUpdateLanguage).

Workshop descriptions use Steam BBCode. UTF-8 .bbcode, .txt and .md files are submitted as written. Open the editor for a live preview, apply your edits and save publishing settings. Remote media and embeds are placeholders.

Select an output parent to publish into a “Mod name vVersion” subfolder. Existing projects keep their previous target until reconfigured. The UTT named patch preserves clone overrides and checks staged entity and mesh definitions against the preview graph. See mapping/visual_check.json. This does not simulate rendering, saves or other mods.

## UTT Workshop screenshots

<a href="HIO4%20Studio/samples/workshop/001-1990-M1A2.jpg"><img width="320" alt="1990-M1A2" src="HIO4%20Studio/samples/workshop/001-1990-M1A2.jpg"></a>
<a href="HIO4%20Studio/samples/workshop/002-1980-M1.jpg"><img width="320" alt="1980-M1" src="HIO4%20Studio/samples/workshop/002-1980-M1.jpg"></a>
<a href="HIO4%20Studio/samples/workshop/003-1990-M109A6.jpg"><img width="320" alt="1990-M109A6" src="HIO4%20Studio/samples/workshop/003-1990-M109A6.jpg"></a>
<a href="HIO4%20Studio/samples/workshop/004-1990-F16C.jpg"><img width="320" alt="1990-F16C" src="HIO4%20Studio/samples/workshop/004-1990-F16C.jpg"></a>
<a href="HIO4%20Studio/samples/workshop/005-1980-F16.jpg"><img width="320" alt="1980-F16" src="HIO4%20Studio/samples/workshop/005-1980-F16.jpg"></a>
