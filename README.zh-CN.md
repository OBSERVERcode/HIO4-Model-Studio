# HIO4-Model Studio 4.4.0

[下载 Windows x64 版](https://github.com/OBSERVERcode/HIO4-Model-Studio/releases/tag/v4.4.0) · [English](README.md)

首次启动默认英文。进入 **Settings → Interface language → 简体中文** 即可切换，选择会保存在本机，不会改写项目的双语名称和游戏本地化。

## 从模型分类查到游戏里的绑定

[模型导入、图标具名和 test 本地化对照](docs/routes.zh-CN.md) · [English guide](docs/routes.md)

软件打开后载入可编辑的 UTT 项目，包含 963 条模型记录和 870 条图标记录。预览需要本机安装 UTT。今后发布只包含软件和项目。本次 4.4.0 已发布的独立补丁附件继续保留。

### 1. 选中带图标的模型，核对来源

I 级装备大类见下方装备定位页左栏。模型库从 II 级装备组展开到 III 级具体定位、IV 级系列和 V 级家族，家族下面是具体外观。示例选中美国 M109，上方显示 3D 预览、装备图标和 1965 年绑定。右侧来源树可追溯装备定义、实体、网格和原始 DDS，点击文件名可复制路径。

![美国 M109 的图标、系列、家族和来源树](docs/images/source-tree.png)

### 2. 检查同一条目的导入计划

蓝色表示引用，绿色表示新增，橙色表示覆盖。从年代默认项向下查看视觉等级、生成的别名、clone 来源和生产图标。计划按已保存项目计算，最终行号以暂存输出为准。

![右侧计划树展示科技、模型与图标绑定](docs/images/planned.png)

### 3. 核对宿主并导出报表

![装备定位页左侧的 I 级分类与 UTTNH 3.0 宿主选项](docs/images/roles.png)

![构建与发布页的分类表和链路表导出入口](docs/images/publish.png)

## UTT 补丁 1.2.5

只玩游戏可单独下载 **UTT-Named-Models-1.2.5.zip**。把压缩包里的文件夹和同名 .mod 文件一起解压到文档目录下的 Paradox Interactive/Hearts of Iron IV/mod。先启用 [Ultimate Tech Tree: New Horizons 3.0](https://steamcommunity.com/sharedfiles/filedetails/?id=3413890094)，再加载本补丁，关闭同类旧版补丁并开新局。

适配 HOI4 1.20.x。补丁包含生成的覆盖脚本、本地化与封面，模型和图标由本机游戏与宿主提供。宿主更新后建议重新构建。188 个游戏文件与实测的 E Bind All – Year Defaults 基准版一致。为保留跨年代共享与当年默认，部分派生装备在对应年份可能出现重复外观。

## HIO4-Model Studio

[全目录整理规则与 AI 辅助边界](Catalog-rules.md)

[UTT 具名导入技术规范](UTT-E.md)



用于《钢铁雄心 IV》Mod 的 Windows 模型管理器。可以按国家、年代和装备定位浏览模型，检查科技、装备、模型与图标的关联，导出 Excel 报表，或将改动构建到本地 Mod 目录。

## 第一次打开

1. 在 Releases 获取 **HIO4-Model-Studio-4.4.0-win-x64.zip**。普通的 GitHub **Code → Download ZIP** 提供开发源码。
2. 将整个压缩包解压到可写的本地目录，双击 `启动软件.cmd` 或 `Start.cmd`。包内已有 Electron 和 Python。
3. 首次启动会自动建立 **UTT · Model Catalog** 项目。无需安装游戏即可查看分类、搜索并导出报表。切换界面语言后，项目内已填写的中英文名称仍会保留。

目录包含 963 条模型记录和 870 条图标关联。相同资源在不同国家、装备或科技下可多次登记，行数不能当作独立文件数。1,059 条陆空登记用于具名导入。现代航母和现代战列舰分别在 GEN 下登记一次，写入 default 通用池，另外 8 个 Escort 模型按 UTT 的 destroyer 位置编入通用轻型船体池，1970、1980、1990 各有 2、3、3 项。Wargame 署名表第 599–606 行列出 Shared naval，未给出实体键，故保留 UTT 原名。分类及译名为整理快照，部分依据原始导入位置推断。

## 选择 Mod

在 **模型管理 → 选择 Mod** 里选择 UTTNH 3.0。点击 **自动查找 UTT**，或手动选择 `steamapps/workshop/content/394360/3413890094`。如需指定游戏目录，选择含 `hoi4.exe` 的文件夹，然后保存。此补丁项目请保留 UTT 作为宿主。可在原版和 UTTNH 3.0 之间切换，软件分别保存宿主路径、屏蔽和导入选项，切换时会更换对应的定位与科技链路。原版可能将多个年代合并到同一底盘，导致多个默认模型冲突。没有本地 UTT 时，此项目不显示模型和图标。

**装备定位 → 游戏定位与链路** 内置 54 个陆空定位、382 条科技关联和三个海军通用池。展开年份可查看具体装备、母型和科技。生成时会重新读取本机的 UTT 文件。局内名称默认为 `[1990] 型号名称`，作者仍保留在资料和内部编号中。预览区仅在发生错误时于作者右侧提示，悬停可查看全文。

如需从内置项目复现本次补丁，在安装了游戏和 UTT 的电脑上，于源码根目录运行 `python tools/export_utt.py ./out`。该命令使用软件的构建和发布功能。要包含自己修改后的分类，请使用软件的「构建与发布」，输出目录建议选较短路径。

模型管理侧栏将「通用」固定在「未分类」下方。3D 预览默认朝右下方，镜头对准三维包围盒中心，并根据模型轮廓和视口比例调整初始距离。拖动可旋转，滚轮可缩放。

## 查看本机资源

3D 预览和构建 UTT 补丁需要本机游戏及 [Ultimate Tech Tree: New Horizons 3.0](https://steamcommunity.com/sharedfiles/filedetails/?id=3413890094)。程序会寻找 Steam 游戏目录及各 Steam 库中的 UTT。若它们位于不同位置，请在解压目录中打开 PowerShell，替换以下路径后运行。

```powershell
$env:HIO4_GAME_ROOT = 'E:\SteamLibrary\steamapps\common\Hearts of Iron IV'
$env:HIO4_UTT_ROOT = 'E:\SteamLibrary\steamapps\workshop\content\394360\3413890094'
.\Start.cmd
```

目录不含游戏、DLC 或 UTT 的模型、贴图和图标原件。预览器默认隐藏碰撞盒，展示静态模型。选填的 AI 服务不参与离线浏览。只有在了解提供商和发送内容后再配置自己的密钥。

## 导出 Excel

打开 **构建与发布 → 分类与链路报表**，选择所需的报表。窗口会显示实际输出位置，默认在当前项目数据库旁的 `exports` 目录。重新导出会更新同名文件。

| 文件 | 用途 | 回导 |
| --- | --- | --- |
| `hio4-classification.xlsx` | 每条模型一行，含编号、国家、中英文名、年代、分类、定位、作者和状态 | 否 |
| `hio4-routes.xlsx` | 模型链路和图标链路各占一张工作表，按接收国与关联展开。登记列记录原始导入值，编辑后的当前分类单独列出 | 否 |
| `hio4-project.xlsx` | 完整维护表，保留 UUID、路径、关系和编号注册信息。修改后先预览差异 | 是 |

前两份适合分享。完整维护表可能包含本机路径，公开前请检查。退出程序后备份 `HIO4 Studio/data`。升级时先解压到新目录，若要继续旧项目，在首次打开前将备份复制到相同位置。已有项目不会自动被示例替换。

## 构建与发布


- UTT 具名补丁默认使用英文封面。也可选中文版、自选 PNG 或 JPEG、无封面。程序复制所选图片并在 descriptor.mod 中写入 picture。
- PTZ89 与 ZTZ 88A 仅归属 PRC。现代航母和现代战列舰的游戏名称由游戏决定，链路表使用 default_pool。手动发布后，加载顺序为 UTTNH 3.0 在前，补丁在后。

## 从源码运行

推荐 Windows x64、Node.js 24、Python 3.12。保留仓库目录结构，`deps` 含内核引用的模板和编译器。首次安装依赖需要网络。

```powershell
cd 'HIO4 Studio'
npm ci
npm run build
$env:HIO4_PYTHON = (Get-Command python.exe).Source
npm run desktop
```

在仓库根目录运行 `python -B tests/test_offline.py` 可检查样例载入、双语导出及完整维护表回导。打包时使用 `python tools/package_windows.py --help` 查看参数。需提供干净、可独立运行且含标准库和 DLL 的 Python 3.12 x64 目录。不要将自己的数据目录、密钥或第三方游戏资源提交到仓库。

项目为非官方工具。游戏与 Mod 资源归各自权利人所有。感谢 Paradox、UTTNH 团队与原资源贡献者，分类参考 UTTNH Wargame Asset Credits。随附运行库的许可见运行库目录及 `THIRD-PARTY-NOTICES.txt`。

## 装备定位和宿主切换

可在「装备定位」的两个页面切换原版和 UTTNH 3.0。[240 个现实定位的默认映射](Host-mappings.md)中有 17 项随宿主改变，223 项沿用同一游戏定位。游戏定位名称后的蓝色圆点表示宿主新增定位。下级有新增时，上级也显示圆点，搜索不会改变判断。仅科技年份不同的共用定位不加圆点。

批量提取先记录来源中的游戏定位，再反查现实定位。只有唯一匹配时才自动填入，多个候选在预备导入中确认。可选的 AI 复核使用已配置的接口，仅在点击请求后发送填写的游戏分类标签及候选分类，不搜索型号，不自动替换。选定现实定位后，软件按当前宿主生成一个或多个游戏目标。打开「现实定位」，点击一项可增减目标、保存或恢复内置映射。自定义映射按项目和宿主分别保存，不会更改原游戏定义。UTT 登记导入只在主目标使用首选默认，其余目标作为可选项。目标仍须有可用科技、适配器和资源才能生成。

旧示例中的 M577G 现按「指挥车」对应「装甲支援车」。保留原始登记，当前项目通过国家直接池启用。

## 定位与科技年份

在模型管理中切换「现实定位 / 游戏定位」可按目录条目或按游戏目标查看同一数据。PRC 中 17 条同实体、同外观登记合并为一个模型，保留四个 UTT 目标及原始登记，沿用各目标最早的项目年份。Su-27SK 与 SU27 战斗机归入同一家族。目录使用项目已有标签和年份，部分年份来自游戏登记。

在装备定位中打开已核实的游戏定位。I、II、III 级定位和宿主定义只读。展开各科技可查看装备键、母型、父级、视觉等级及文件来源。原版目录包含 204 个有年份的档位和 45 条特殊项目关联。没有普通科技年份时，显示特殊项目或缺少年份的提示。开发者可用 `python tools/vanilla_tiers.py GAME_ROOT` 从本地游戏目录更新原版快照。

在「编辑单位 → 科技年份」逐条选择自动匹配或具体科技。手动选择按模型、宿主和游戏定位分别保存，优先占用所选档位，切回自动即可取消。自动匹配按接收国家和游戏定位分组，先取不晚于服役起始年的最近档位。如果该档还有其他模型且紧邻的下一档为空，软件将档位之间服役、最接近下一档的一个自动模型移入空档。同年按模型 ID 排序，不连跳。1985 和 1989 两个模型可分别落在 1985 和 1990，只有 1989 时保留在 1985。早于首档或同年有多个无法区分的目标时需要核对。选档不会更改服役年。

## 底盘默认模型和生产图标

在「编辑单位」选好科技年份并勾选默认模型。保存后，在「装备定位」展开对应科技档查看自动分配的 visual_level、原始值、各国默认模型和生产图标。父级只在具体档位显示。档位默认显示到 visual_level，点「默认模型与图标」可展开各国条目和来源文件。没有默认模型时，点「来源文件」查看文件名。UTT 具名导入的默认模型与具体底盘共用高段等级，附加模型沿用低段。多个国家共用同一底盘等级，按国家和 sprite 绑定各自的模型。修改默认项前需取消同国家、同目标上已有的默认项。

UTT 美国 1980 和 1990 的具体底盘分别使用 90007 和 90009。默认模型有可用关联图标时，生产图跟随所选档位写入 GFX_USA_modern_tank_chassis_7_medium 或 GFX_USA_modern_tank_chassis_9_medium。显式指定的生产图优先，无关联图则沿用宿主。科技树使用单独的 GFX_USA_main_battle_tank_chassis_9_medium 等键，保持原图。设计器候选池的 icons_weight 不决定生产图标。候选首位是否在首次打开时选中仍待游戏内确认。可在构建结果的 mapping/model_import.json 和 mapping/chassis_icons.json 核对输出。

### IV 级型号系列与家族科技

IV 级是 III 级定位下的型号系列，例如 F-16 系列包含 F-16A 和 F-16C 两个家族。各家族按宿主科技键和具体装备键共同定位。手动选择优先。UTT 已登记的型号沿用原科技，修改服役年不会挪动原档。额外型号取不晚于服役年的最近科技。外观默认跟随基本款，可手动指定。跨年份重复外观按国家和定位保留最早登记。目录年份可能来自游戏，未经逐项史实核实。

### 外观合并与名称
IV 显示系列，V 显示家族名称。保存来源或绑定变动、合并预备区和暂存生成时，内核沿实体、克隆、网格和材质覆盖解析实际贴图，比较 SHA-256。国家、接收方和定位集合相同的重复记录优先保留启用且登记较早的项。不同涂装和跨国家绑定保留。缺少文件或使用自定义覆盖时跳过自动合并。生成时的检查仅作用于本次输出。目录名称依据可在登记记录中查阅，待核实项沿用源名称。

在「设置 → 局内名称」输入模板。默认 [year] {name}，示例 [1970] A-7 Corsair II。字段有 author、country、year、name。方括号保留，花括号只填入内容，省略型号时自动追加。可选英文、中文或跟随游戏语言。

### 原始图标追溯
在「设置 → UTT 图标匹配」连接本机 UTT 后，点击「补齐缺失图标」。扫描原始科技解锁、国家和带编号的装备、生产与科技 GFX、原设计器图标池和模型别名。按模型保留已有绑定。档位图仅在原视觉实体一致时采用，专名图可由原同实体同科技的唯一对应补充。通用科技图表示该档位，不能保证与具体涂装相同。来源见「UTT 登记与来源」。离线包仅含引用，不含 UTT 的 DDS 或模型文件。

灰点表示模型缺少已启用的图标绑定，或分类包含此类模型。通用现代航母和战列舰引用游戏原版现代舰体图标，不打包游戏文件。

在「构建与发布 → 生成 Mod」选择补丁版或独立版。切换会保存项目设置。补丁版保留宿主依赖，独立版按标准 Mod 目录合并本地宿主，保留引用路径。暂存后检查方式及依赖，再决定是否发布。

## UTT 美国现代坦克图标的隔离与共享

2026-12-16 游戏实测，旧版按年份隔离。生成器用同路径文件移除 UTT 的目标国家和 default 对应池内的原图标，再写入 gfx/interface/equipmentdesigner/graphic_db/hm_majors_icons_and_ships.txt。美国图标只挂到带数字的具体底盘，不挂父族，也不复制到其他年份。以下为复现隔离的最小结构。

~~~text
USA = {
    modern_tank_chassis_7 = {
        pool = { weight = 10000 icons_weight = 1 icons = { gfx/interface/equipmentdesigner/american/usa_m1_abrams_icon.dds } }
    }
    modern_tank_chassis_9 = {
        pool = { weight = 10000 icons_weight = 1 icons = { gfx/interface/equipmentdesigner/american/usa_m1a2_abrams_icon.dds } }
    }
}
~~~

两个默认项在不同底盘各为 1，隔离来自各自登记位置。生产菜单用 GFX_USA_modern_tank_chassis_7_medium 等独立键。科技树使用 GFX_USA_main_battle_tank_chassis_7_medium 等科技键。模型视觉等级不控制图标。

## 4.4.0 研究解锁的具名图标

UTT 的 E 链路按国家和装备族统一处理。科技解锁主装备与辅助装备，主装备沿用生产图和唯一对应的派生图，辅助装备在 interface/hm_technology_gallery.gfx 注册 GFX_国家_解锁装备_medium。两者都沿用模型的本地化格式、年份和外观序号，国家装备键及其 _short 与模型键同名。其他读取同一国家装备键的界面也会受影响。通用键不写入某一国的型号，游戏仍可能附加国名或显示通用回退。科技树贴图单独处理。

现代坦克实测中，研究后旧底盘可见新图标，候选具名，数字由小到大排列。程序把候选列表交给游戏生成。visual_level 用于 E 模型，图标数字的公式和首次选中逻辑尚未证实。静态按年份累加无法回填旧底盘，在 graphic_db 里写 limit / has_tech 曾触发 Invalid Scope None，均已停用。

轻坦等装备在早期编号或 DLC 仍可能有独立池。导出时检查原版、已安装 DLC 和 UTT 同路径文件，在受管国家及共享 default 中移除受管族及全部数字档位的显式图标池。混合池保留模型，其他国家仍可能受共享池调整影响。没有图源时不补造图片。直接登记的通用舰船池保持独立。更换 DLC 组合或更新宿主后请重新生成，并在 UTT 之后加载补丁。

美国 1960 对应 modern_tank_chassis_3。UTT 的 USA_modern_armor_402_entity 与 USA_modern_armor_403_entity 均 clone USA_M60_entity，后者定义在 gfx/entities/tank/UTNH_units_tanks.asset，网格为 geo_m60_mesh。本项目保留 1955 的 M48A1，1960 使用 M60、90003 和 gfx/interface/technologies/USA/LAND/m3.dds。

近距支援机按同一国家、机身和科技共享给对应海军轰炸机。陆基与舰载分开，已有相同实体不重复登记。共享只在导出时展开，分类目录不重复建模。型号名称默认跟随游戏语言，E 链路使用本地化键。


## 同目录发布

暂存生成保留当前 Mod。点击发布此版本时，已有同项目版本会弹出确认框。取消保留暂存内容，选择备份并覆盖将当前目录保存为同级 .previous。更早的备份加时间戳保留。手动修改、额外文件或其他项目仍受保护。

## 创意工坊多语言与预览图

在构建与发布页面先选择共享封面，点击 + 或从资源管理器拖入 PNG / JPEG，拖动或用左右箭头调整介绍图顺序。预览使用方形封面框，不裁改源文件。暂存按顺序写入 workshop/images。通过工坊页面上传这些图片。

在发布设置中选择语言。填写标题、介绍或导入该语言的 UTF-8 Markdown 会自动加入语言列表。首次导入可提取一级标题，空标题优先使用介绍里的一级标题或工坊 h1、h2 标题，再回退到启动器名称。编辑文件内容会转为项目内文本，原文件保持不变。取消勾选仅排除本次语言，保留草稿。保存后，暂存生成输出 workshop/titles、workshop/descriptions 和合并说明。原图片和仍引用的 Markdown 请保留在稳定路径。

要更新已有条目，先登录 Steam，在本机配置游戏目录，填写自己的工坊条目 ID，保存，再核对并提交。桌面版通过本机已验证的 HOI4 Steam API 逐语言更新标题和介绍，仅支持已识别的 Windows Steamworks 1.46 文件。请为每种启用语言准备正文。部分失败时已完成的语言不会撤回。取消语言不会删除 Steam 上的旧翻译。工坊文本直接按原文提交，不转换 Markdown。同步不上传图片、模组或改变可见性。详情见 [Steamworks](https://partner.steamgames.com/doc/api/ISteamUGC#SetItemUpdateLanguage)。

创意工坊介绍默认使用 BBCode。可导入 UTF-8 的 .bbcode、.txt 或 .md 文件，按原文提交。打开编辑器可实时预览，点击应用后还需保存发布设置。外部图片与嵌入内容仅作占位。

选择 Mod 输出父目录后，发布到“Mod 名称 v版本号”子目录。无效文件名字符换成短横线。既有项目未重新选路径时沿用原目标。UTT 具名补丁会保留带网格等覆盖项的 clone，使用预览解析器校验暂存包的实体和网格声明，在 mapping/visual_check.json 中列出核对结果。此检查不模拟游戏渲染、存档或其他 Mod 的覆盖。

## UTT 创意工坊实机截图

<a href="HIO4%20Studio/samples/workshop/001-1990-M1A2.jpg"><img width="320" alt="1990-M1A2" src="HIO4%20Studio/samples/workshop/001-1990-M1A2.jpg"></a>
<a href="HIO4%20Studio/samples/workshop/002-1980-M1.jpg"><img width="320" alt="1980-M1" src="HIO4%20Studio/samples/workshop/002-1980-M1.jpg"></a>
<a href="HIO4%20Studio/samples/workshop/003-1990-M109A6.jpg"><img width="320" alt="1990-M109A6" src="HIO4%20Studio/samples/workshop/003-1990-M109A6.jpg"></a>
<a href="HIO4%20Studio/samples/workshop/004-1990-F16C.jpg"><img width="320" alt="1990-F16C" src="HIO4%20Studio/samples/workshop/004-1990-F16C.jpg"></a>
<a href="HIO4%20Studio/samples/workshop/005-1980-F16.jpg"><img width="320" alt="1980-F16" src="HIO4%20Studio/samples/workshop/005-1980-F16.jpg"></a>
