# UTTNH 3.0 · E 具名导入标准

4.3.25 起，UTT 项目的科技具名导出采用本规范。适用于补丁生成，其他宿主保留自身适配器。源码入口为 HIO4 Studio/kernel/ 下的 hio4_bridge.py → hio4_builder.py → hio4_utt_routes.py。构建先做资源去重、编号、宿主映射与启用状态校验，再执行 export_utt。管理器中的来源实体与游戏中的新别名分别保存。

## 4.4 年代默认与跨年共享

沿用 E Bind All - Year Defaults 的生产逻辑。部分派生型通过高段绑定年代默认，在同一科技下另加低段共享辅助项。代码中的 shared_picker 指这条共享记录。海军仍使用池。当前项目生成 1,059 条登记，其中 331 条附带共享项。代价是在某些派生装备的本年列表中可能出现重复外观。图标仍按原生产键及具名图标链路生成。

## 从来源到解锁

1. 用国家、装备定位和实际科技表选取具体装备。hio4_tier_plan.py 优先尊重手动选择，其次是同族基础型的 UTT 原登记。无有效登记时按服役年选择宿主支持的科技档位。同年多个入口有歧义时要求确认。仅按文件夹或数字后缀推算会选错科技。
2. 主模型保留宿主装备族和具体生产底盘。hio4_defaults.py 从 90000 高段分配，按底盘序号、共享 sprite 和占用情况避让。每国同一母型和精灵只允许一个首选。具体装备 visual_level 与国家精灵别名中的数字一致。这个设置不改变营需求，也不能保证不同年代的候选完全隔离。
3. 同年代的附加外观从宿主定义复制辅助装备，保留原族，写入 is_buildable = no 和独立派生名。低段从科技年份末两位乘 100 开始，同族优先偏移 1–9，其他优先 10、20 等，再用剩余空位。冲突时避让。复制发生在构建时，宿主更新后应重新生成。
4. 原科技通过 on_research_complete → hidden_effect → 国家条件 → set_technology 解锁隐藏科技。common/technologies/zz_hm_visual_unlocks.txt 中的 enable_equipments 开放辅助装备。主底盘由原科技解锁。无需创建额外可生产的变体。已完成研究的存档可能不会重跑触发器。
5. 屏蔽受管的旧 UTT 登记。新实体在 zzzz_hm_named.asset 中 clone 最终资源，避免已屏蔽的中间别名断链。模型的 E 候选用 visual_level。历史观测的加分受研究和排列影响，内核不按固定分数保证排序。

## 美国 1960 年回归基准

| 字段 | 预期 |
|---|---|
| 来源 | gfx/entities/tank/zz_uttnh_named_modern_models.asset 中的 USA_modern_armor_403_entity |
| 最终资源 | USA_M60_entity |
| 科技 | main_battle_tank_chassis_3 |
| 底盘 | modern_tank_chassis_3，族 modern_tank_chassis |
| 高段 | 90003，对应 USA_modern_armor_90003_entity |
| 生产及候选 | GFX_USA_modern_tank_chassis_3_medium → gfx/interface/technologies/USA/LAND/m3.dds |
| 本地化 | USA_modern_tank_chassis_3 与 USA_uttnh_named_modern_3 及其 _short 共用型号名 |

402 和 403 在原 UTT 指向相同资源。当前目录保留 1955 档的 M48A1 与 1960 档的 M60，并将 403 登记为 1960 来源。避免再把最终实体单独导入一次。

## 设计器、生产图和本地化

- 主装备使用国家具体装备的 _medium 生产图，明确指定优先于自动选择。派生关系唯一时同步派生图。科技树贴图另有科技键。
- 辅助图标在 interface/hm_technology_gallery.gfx 按 GFX_国家_解锁装备_medium 注册。科技开放装备后，由游戏收集图标。中文和英文写入 localisation 下各语言的 replace 文件。模型名、国家装备名和短名使用同一格式，默认 [year] {name}，重名外观加序号。其他读取同一键的界面也会变化。
- 旧隔离方案只给具体编号底盘注册显式 icons 池。例如 _7 与 _9 分开注册，即使 icons_weight 都为 1，两个底盘的列表仍会不同。静态按年累加不能回填早期底盘。graphic_db 中的 has_tech 曾出现 Invalid Scope None。
- 当前导出移除受管国家及 default 中对应族和全部数字档位的显式图标池，包括原版、已安装 DLC 和 UTT 文件。混合池保留模型。共享默认池的改变也可能影响未单独配置的国家。现代坦克实测可跨年代具名显示，界面数字曾按升序排列。数字公式、首次高亮和国家后缀由游戏处理，不写死权重。

## 非 E 入口及验收

当前目录中的两条 F-117 保留原始 stealth_bomber_airframe 记录，实际按 medium_plane_airframe 编入科技链。近距支援机可复用到同国同科技的海军轰炸机定位，陆基和舰载分开，已有相同实体不重复添加。

通用舰船由 GEN 部署开关控制。航母、战列舰及八个护航舰模型分别进入 default 下的船体族池。护航舰保留科技来源信息，输出到 ship_hull_light 共享池。原版装甲支援车定位缺少 UTT 数字档时使用国家 armored_support_vehicle_1 模型池。两种直接池均不承诺 E 式逐模型具名。

在管理器中选择 UTTNH 3.0 和补丁模式，暂存生成。检查 mapping/model_import.json 的 m、grant、te、level、nk 和 gallery_gfx，核对 mapping/chassis_icons.json 的生产图。此目录快照有 963 条模型、870 条图标记录，展开跨定位后有 1059 条 E 登记，其中 961 条有候选图标。另有 11 个直接池模型。数字随项目变化。

游戏中先加载 UTT 再加载补丁。用新局依次研究 1955、1960 及后续科技，核对 1955 与 1960 生产图、旧底盘新增候选、辅助装备未独立生产。再检查轻坦和飞机，分别切换简中和英文。更换 DLC 或修改宿主后重新构建。

## 同一家族跨档默认与名称

每个家族只设一个基础型。成员默认继承基础型科技，在「科技年份」单独指定后可跨档。美国 M109 的基础型对应 1965 年 _4，第二个同名成员独立指定 1970 年 _5。两者各自勾选对应底盘默认，分别为 90004 和 90005。同一国家、同一母型及同一 sprite 的同档默认仍须唯一。若要恢复自动继承，先取消成员的默认标记以免冲突。

中文名称按「型号 名称 改型」排列。可确认的英文型号前移，改型后缀接在基础名末尾，例如 MIM-72 荆棘林、M1A2 埃勃拉姆斯 SEP3 TUSK。没有确定型号时保持原顺序。同名且不带后缀的 M109 使用独立名称，年份由科技档位提供。
