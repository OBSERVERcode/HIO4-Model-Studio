# 钢铁雄心 IV 的模型、图标与命名链路

[English](routes.md) · [返回中文首页](../README.zh-CN.md)

以 UTT 1980 年为例，先查科技的 enable_equipments，得到 modern_tank_chassis_7。数字 7 是这个宿主的档位。更换宿主时需要重新查表。

```text
common/technologies → 解锁具体装备 modern_tank_chassis_7
  common/units/equipment
    archetype → modern_tank_chassis → 装备族与营需求
    parent → 前序装备
    sprite + visual_level → USA_modern_armor_<等级>_entity
      gfx/entities → clone → pdxmesh → 网格、贴图
    GFX_USA_modern_tank_chassis_7_medium → interface/*.gfx → DDS
    USA_modern_tank_chassis_7 与 _short → localisation → 显示名称
```

## 三种模型导入方式

E、A、B 是软件沿用的实验编号。游戏实际读取的是生成的装备、科技、实体和图形池。

| 方式 | 工作原理 | 适用范围 |
| --- | --- | --- |
| E 具名 | 同族辅助装备、视觉等级、国家本地化键 | 陆空按研究开放，可跨年使用 |
| A 混合 | 首选走具名，附加模型进具体底盘池 | 可限制额外模型出现的位置，附加卡可能共用名称 |
| B 隔离 | 国家或默认作用域 → 装备键 → pool → models | 编号底盘限定范围，父族扩大范围，同名可能出现罗马数字 |

舰船沿用模型池，特殊项目按宿主定义处理。另开装备族虽然可以隔离候选，但可能改变营的装备判定或新增独立需求。

## E 链路与科技年份

1. 手动指定的档位优先，其次读取 UTT 原登记。无登记时用服役年份匹配可用科技。
2. 主模型从 90000 高段分配，具体装备 visual_level 和国家精灵实体别名的数字一致。附加模型用低段同族辅助装备，设置 is_buildable = no。
3. 原科技继续解锁生产底盘。on_research_complete → hidden_effect → 国家条件 → set_technology 开放隐藏科技，再由 enable_equipments 解锁辅助装备。4.4 为部分派生默认项额外生成 331 条共享项，兼顾年代默认和跨年可见，代价是本年底盘可能出现重复外观。
4. 事件调用 create_equipment_variant 会基于已有装备类型创建设计，可能增加生产条目。科技和事件都可以作为触发入口，解锁装备类型与创建设计是两个动作。

UTT 对照实验中，基础分符合 10 × visual_level + 79。490 级得到 4979，曾观察到解锁顺序相关的 200 分和匹配相关的 300 分，两项叠加为 5479。这是特定测试结果，不能据此保证所有装备的排序。模型池权重和图标数字另行处理。

## 图标如何具名

- 科技树使用科技图形键。生产页优先使用国家、具体装备与 _medium 组成的键。已保存设计还可能直接读取其 icon。
- 设计器可使用显式 graphic_db 图标池，或由游戏从已解锁装备收集候选。旧实验分别在 _7 和 _9 放置图标，权重相同仍会隔离。静态逐年累加无法在研究后回填早年底盘。
- 当前导出清理受管族及各编号档位的显式图标池，包括国家与默认作用域，保留混合池中的模型项。共享默认池的改动也可能影响其他国家。
- interface/hm_technology_gallery.gfx 将 GFX_国家_解锁装备_medium 指向 DDS。在各语言 replace 目录中，国家装备键、短名与模型卡键写入同一个格式化名称。这样图标和模型都能显示年份及型号。读取同一键的其他界面也会受影响。
- 右上角数值不能单独预测高亮图标。复核时分开查看科技图、生产图、设计器候选和已保存设计。

## test 系列本地化诊断

通用生成器在启用诊断后将标记写入候选键。观察哪个界面出现哪个标记，就能反查该界面实际读取的键。以第 7 档为例，test207 对应具体底盘，test307 对应派生命名。

| 标记 | 对应键 |
| --- | --- |
| test1、test4 | 族名、tank_designer_ 加族名 |
| test2、test3、test5 | main_battle_tank_chassis、modern_armor、modern_tank_equipment |
| test100 + 档位 | 科技键 |
| test200 + 档位 | 具体底盘键 |
| test300 + 档位 | derived_variant_name 或生成的默认命名键 |
| test401、402 | modern_tank_equipment_1 及其短名 |
| test411、412 | 上一行的 USA 国家版本 |
| test500 + 档位 | 适用时的国家主模型命名键 |

正式项目默认关闭诊断。复制的装备数值来自构建时的宿主文件，更新宿主后应重新生成。

[诊断代码](../HIO4%20Studio/kernel/hio4_model_import.py) · [UTT 导出](../HIO4%20Studio/kernel/hio4_utt_routes.py) · [来源与计划树](../HIO4%20Studio/kernel/hio4_registration_tree.py)
