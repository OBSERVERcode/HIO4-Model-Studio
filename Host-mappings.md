# 原版与 UTTNH 3.0 定位对照 / Host mapping reference

这里列出软件的默认游戏分类。近似映射可按项目调整。表中「共同」表示两边使用同一个游戏定位，各自使用宿主的科技表。

These are editable software defaults. Shared targets can use different technology tiers depending on the host.

已核实的游戏链路在详情中只读。每个模型可单独指定科技年份。蓝色圆点标记新增定位及其上级。

Verified game definitions are read-only. Models can override their technology tier per host. A blue dot marks new roles and their ancestors.

## 宿主不同 / Host-specific (17)

| 现实定位 / Catalog role | 原版 / Vanilla | UTTNH 3.0 |
|---|---|---|
| 空降坦克 / Airborne tank | 轻型坦克 · `light_tank_chassis` | 空降坦克底盘 · `para_tank_chassis` |
| 步兵战车 / Infantry fighting vehicle | 机械化装备 · `mechanized_equipment` | 重型机械化步兵战车 · `heavy_mechanized_equipment` |
| 攻击直升机 / Attack helicopter | 直升机 · `helicopter_equipment` | 近距支援直升机 · `helicopter_cas_airframe` |
| 通用直升机 / Utility helicopter | 直升机 · `helicopter_equipment` | 直升机机身 · `helicopter_airframe` |
| 运输直升机 / Transport helicopter | 直升机 · `helicopter_equipment` | 运输直升机 · `transport_helicopter_equipment` |
| 侦察直升机 / Reconnaissance helicopter | 直升机 · `helicopter_equipment` | 直升机机身 · `helicopter_airframe` |
| 反潜直升机 / Anti-submarine helicopter | 直升机 · `helicopter_equipment` | 舰载海军直升机 · `helicopter_naval_airframe` |
| 搜救直升机 / Search and rescue helicopter | 直升机 · `helicopter_equipment` | 直升机机身 · `helicopter_airframe` |
| 空中突击直升机 / Air assault helicopter | 直升机 · `helicopter_equipment` | 运输直升机 · `transport_helicopter_equipment` |
| 扫雷直升机 / Mine countermeasures helicopter | 直升机 · `helicopter_equipment` | 舰载海军直升机 · `helicopter_naval_airframe` |
| 倾转旋翼机 / Tiltrotor | 直升机 · `helicopter_equipment` | 直升机机身 · `helicopter_airframe` |
| 无人直升机 / Unmanned helicopter | 直升机 · `helicopter_equipment` | 直升机机身 · `helicopter_airframe` |
| 舰载通用直升机 / NH | 直升机 · `helicopter_equipment` | 舰载海军直升机 · `helicopter_naval_airframe` |
| 空降装甲运兵车 / Airborne IFV | 机械化装备 · `mechanized_equipment` | 空降装甲运兵车 · `amechanized_equipment` |
| 轮式坦克 / Light tank | 轻型坦克 · `light_tank_chassis` | 轮式坦克底盘 · `wheeled_tank_chassis` |
| 舰载直升机 / NH | 直升机 · `helicopter_equipment` | 舰载海军直升机 · `helicopter_naval_airframe` |
| 陆基海军直升机 / Anti-submarine helicopter | 直升机 · `helicopter_equipment` | 陆基海军直升机 · `helicopter_land_naval_airframe` |

## 共同 / Shared (223)

| 现实定位 / Catalog role | 原版 / Vanilla | UTTNH 3.0 |
|---|---|---|
| 轻型坦克 / Light tank | 轻型坦克 · `light_tank_chassis` | 同左 / Same |
| 轻型自行火炮 / LSPG | 轻型自行火炮 · `light_tank_artillery_chassis` | 同左 / Same |
| 轻型坦克歼击车 / LTD | 轻型自行反坦克炮 · `light_tank_destroyer_chassis` | 同左 / Same |
| 轻型自行防空炮 / LSPAA | 轻型自行防空炮 · `light_tank_aa_chassis` | 同左 / Same |
| 轻型浮渡坦克 / LAMP | 轻型两栖坦克 · `light_tank_amphibious_chassis` | 同左 / Same |
| 轻型喷火坦克 / LFL | 轻型喷火坦克 · `light_tank_flame_chassis` | 同左 / Same |
| 中型坦克 / Medium tank | 中型坦克 · `medium_tank_chassis` | 同左 / Same |
| 中型自行火炮 / MSPG | 中型自行火炮 · `medium_tank_artillery_chassis` | 同左 / Same |
| 中型坦克歼击车 / MTD | 中型自行反坦克炮 · `medium_tank_destroyer_chassis` | 同左 / Same |
| 中型自行防空炮 / MSPAA | 中型自行防空炮 · `medium_tank_aa_chassis` | 同左 / Same |
| 中型浮渡坦克 / MAMP | 中型两栖坦克 · `medium_tank_amphibious_chassis` | 同左 / Same |
| 中型喷火坦克 / MFL | 中型喷火坦克 · `medium_tank_flame_chassis` | 同左 / Same |
| 重型坦克 / Heavy tank | 重型坦克 · `heavy_tank_chassis` | 同左 / Same |
| 重型自行火炮 / HSPG | 重型自行火炮 · `heavy_tank_artillery_chassis` | 同左 / Same |
| 重型坦克歼击车 / HTD | 重型自行反坦克炮 · `heavy_tank_destroyer_chassis` | 同左 / Same |
| 重型自行防空炮 / HSPAA | 重型自行防空炮 · `heavy_tank_aa_chassis` | 同左 / Same |
| 重型浮渡坦克 / HAMP | 重型两栖坦克 · `heavy_tank_amphibious_chassis` | 同左 / Same |
| 重型喷火坦克 / HFL | 重型喷火坦克 · `heavy_tank_flame_chassis` | 同左 / Same |
| 超重型坦克 / Super-heavy tank | 超重型坦克 · `super_heavy_tank_chassis` | 同左 / Same |
| 超重型自行火炮 / SHSPG | 超重型自行火炮 · `super_heavy_tank_artillery_chassis` | 同左 / Same |
| 超重型坦克歼击车 / SHTD | 超重型自行反坦克炮 · `super_heavy_tank_destroyer_chassis` | 同左 / Same |
| 超重型自行防空炮 / SHSPAA | 超重型自行防空炮 · `super_heavy_tank_aa_chassis` | 同左 / Same |
| 超重型两栖坦克 / SHAMP | 超重型坦克 · `super_heavy_tank_chassis` | 同左 / Same |
| 现代坦克 / Main battle tank | 现代坦克 · `modern_tank_chassis` | 同左 / Same |
| 现代自行火炮 / MBSPG | 现代自行火炮 · `modern_tank_artillery_chassis` | 同左 / Same |
| 现代坦克歼击车 / MBTD | 现代自行反坦克炮 · `modern_tank_destroyer_chassis` | 同左 / Same |
| 现代自行防空炮 / MBSPAA | 现代自行防空炮 · `modern_tank_aa_chassis` | 同左 / Same |
| 步兵坦克 / Infantry tank | 中型坦克 · `medium_tank_chassis` | 同左 / Same |
| 巡航坦克 / Cruiser tank | 中型坦克 · `medium_tank_chassis` | 同左 / Same |
| 两栖坦克 / Amphibious tank | 两栖坦克 · `amphibious_tank_chassis` | 同左 / Same |
| 潜渡坦克 / SUBT | 两栖坦克 · `amphibious_tank_chassis` | 同左 / Same |
| 坦克歼击车 / Tank destroyer | 现代自行反坦克炮 · `modern_tank_destroyer_chassis` | 同左 / Same |
| 突击炮 / Assault gun | 现代自行反坦克炮 · `modern_tank_destroyer_chassis` | 同左 / Same |
| 自行榴弹炮 / Self-propelled howitzer | 现代自行火炮 · `modern_tank_artillery_chassis` | 同左 / Same |
| 自行加农炮 / Self-propelled gun | 现代自行火炮 · `modern_tank_artillery_chassis` | 同左 / Same |
| 自行迫击炮 / Mortar carrier | 现代自行火炮 · `modern_tank_artillery_chassis` | 同左 / Same |
| 自行高射炮 / Self-propelled anti-aircraft gun | 现代自行防空炮 · `modern_tank_aa_chassis` | 同左 / Same |
| 弹炮合一防空车 / Gun-missile air defence vehicle | 现代自行防空炮 · `modern_tank_aa_chassis` | 同左 / Same |
| 喷火坦克 / Flamethrower tank | 现代坦克 · `modern_tank_chassis` | 同左 / Same |
| 扫雷坦克 / Mine-clearing tank | 装甲支援车 · `armored_support_vehicle` | 同左 / Same |
| 陆地巡洋舰 / LANDCRU | 陆地巡洋舰底盘 · `land_cruiser_chassis` | 同左 / Same |
| 装甲运兵车 / Armored personnel carrier | 机械化装备 · `mechanized_equipment` | 同左 / Same |
| 半履带装甲车 / Half-track | 机械化装备 · `mechanized_equipment` | 同左 / Same |
| 轮式装甲运兵车 / Wheeled APC | 机械化装备 · `mechanized_equipment` | 同左 / Same |
| 轮式步兵战车 / Wheeled IFV | 机械化装备 · `mechanized_equipment` | 同左 / Same |
| 空降步兵战车 / Airborne IFV | 机械化装备 · `mechanized_equipment` | 同左 / Same |
| 两栖装甲运兵车 / Amphibious APC | 两栖登陆载具 · `amphibious_mechanized_equipment` | 同左 / Same |
| 两栖运输车 / Amphibious truck | 两栖登陆载具 · `amphibious_mechanized_equipment` | 同左 / Same |
| 装甲侦察车 / Armored reconnaissance vehicle | 装甲车 · `armored_car_equipment` | 同左 / Same |
| 装甲汽车 / Armored car | 装甲车 · `armored_car_equipment` | 同左 / Same |
| 防雷反伏击车 / Mine-resistant ambush protected vehicle | 装甲支援车 · `armored_support_vehicle` | 同左 / Same |
| 轻型战术车辆 / Light tactical vehicle | 装甲支援车 · `armored_support_vehicle` | 同左 / Same |
| 运输卡车 / Transport truck | 装甲支援车 · `armored_support_vehicle` | 同左 / Same |
| 火炮牵引车 / Artillery tractor | 装甲支援车 · `armored_support_vehicle` | 同左 / Same |
| 雷达车 / Radar vehicle | 装甲支援车 · `armored_support_vehicle` | 同左 / Same |
| 指挥车 / Command vehicle | 装甲支援车 · `armored_support_vehicle` | 同左 / Same |
| 装甲救护车 / Armored ambulance | 装甲支援车 · `armored_support_vehicle` | 同左 / Same |
| 后勤补给车 / Logistics vehicle | 装甲支援车 · `armored_support_vehicle` | 同左 / Same |
| 油料补给车 / Fuel tanker | 装甲支援车 · `armored_support_vehicle` | 同左 / Same |
| 弹药输送车 / Ammunition carrier | 装甲支援车 · `armored_support_vehicle` | 同左 / Same |
| 电子战车 / Electronic warfare vehicle | 装甲支援车 · `armored_support_vehicle` | 同左 / Same |
| 无人地面车辆 / Unmanned ground vehicle | 装甲支援车 · `armored_support_vehicle` | 同左 / Same |
| 军用摩托车 / Military motorcycle | 军用摩托车 · `motorbike_equipment` | 同左 / Same |
| 多管火箭炮车 / Multiple launch rocket system | 自行火箭炮 · `motorized_rocket_equipment` | 同左 / Same |
| 自行火箭炮 / Rocket artillery | 自行火箭炮 · `motorized_rocket_equipment` | 同左 / Same |
| 反坦克导弹车 / ATGM carrier | 牵引式反坦克炮 · `anti_tank_equipment` | 同左 / Same |
| 地空导弹发射车 / SAM launcher | 地对空导弹 · `sam_missile_equipment` | 同左 / Same |
| 装甲工程车 / Armored engineer vehicle | 装甲支援车 · `armored_support_vehicle` | 同左 / Same |
| 装甲抢修车 / Armored recovery vehicle | 装甲支援车 · `armored_support_vehicle` | 同左 / Same |
| 架桥车 / Armored bridge layer | 装甲支援车 · `armored_support_vehicle` | 同左 / Same |
| 通用车辆底盘 / FRAME | 卡车 · `motorized_equipment` | 同左 / Same |
| 战术导弹发射车 / Transporter erector launcher | 自行火箭炮 · `motorized_rocket_equipment` | 同左 / Same |
| 岸防导弹车 / Coastal missile launcher | 自行火箭炮 · `motorized_rocket_equipment` | 同左 / Same |
| 普通步兵 / Infantry | 步兵装备 · `infantry_equipment` | 同左 / Same |
| 摩托化步兵 / Motorized infantry | 步兵装备 · `infantry_equipment` | 同左 / Same |
| 空降兵 / Paratrooper | 步兵装备 · `infantry_equipment` | 同左 / Same |
| 海军陆战队 / Marine | 步兵装备 · `infantry_equipment` | 同左 / Same |
| 山地步兵 / Mountain infantry | 步兵装备 · `infantry_equipment` | 同左 / Same |
| 突击队 / Commando | 步兵装备 · `infantry_equipment` | 同左 / Same |
| 骑兵 / Cavalry | 步兵装备 · `infantry_equipment` | 同左 / Same |
| 狙击手 / Sniper | 步兵装备 · `infantry_equipment` | 同左 / Same |
| 机枪组 / Machine gun team | 步兵装备 · `infantry_equipment` | 同左 / Same |
| 岸防炮 / Coastal artillery | 步兵装备 · `infantry_equipment` | 同左 / Same |
| 机械化步兵 / Mechanized infantry | 机械化装备 · `mechanized_equipment` | 同左 / Same |
| 工兵 / Combat engineer | 支援装备 · `support_equipment` | 同左 / Same |
| 支援人员 / Support personnel | 支援装备 · `support_equipment` | 同左 / Same |
| 反坦克武器组 / Anti-tank team | 牵引式反坦克炮 · `anti_tank_equipment` | 同左 / Same |
| 牵引式反坦克炮 / Towed anti-tank gun | 牵引式反坦克炮 · `anti_tank_equipment` | 同左 / Same |
| 便携防空导弹组 / MANPADS team | 牵引式防空炮 · `anti_air_equipment` | 同左 / Same |
| 牵引高射炮 / Towed anti-aircraft gun | 牵引式防空炮 · `anti_air_equipment` | 同左 / Same |
| 迫击炮组 / Mortar team | 牵引式火炮 · `artillery_equipment` | 同左 / Same |
| 野战炮 / Field gun | 牵引式火炮 · `artillery_equipment` | 同左 / Same |
| 牵引榴弹炮 / Towed howitzer | 牵引式火炮 · `artillery_equipment` | 同左 / Same |
| 牵引火箭炮 / Towed rocket launcher | 牵引式火箭炮 · `rocket_artillery_equipment` | 同左 / Same |
| 列车炮 / Railway gun | 列车炮 · `railway_gun_equipment` | 同左 / Same |
| 装甲列车 / ATR | 火车 · `train_equipment` | 同左 / Same |
| 铁路机动导弹发射车 / RTEL | 弹道导弹 · `ballistic_missile_equipment` | 同左 / Same |
| 步枪 / RFL | 步兵装备 · `infantry_equipment` | 同左 / Same |
| 单兵火箭发射器 / RKT | 步兵装备 · `infantry_equipment` | 同左 / Same |
| 战斗机 / Fighter | 战斗机 · `small_plane_airframe` | 同左 / Same |
| 截击机 / Interceptor | 战斗机 · `small_plane_airframe` | 同左 / Same |
| 多用途战斗机 / Multirole fighter | 战斗机 · `small_plane_airframe` | 同左 / Same |
| 战斗轰炸机 / Fighter-bomber | 战斗机 · `small_plane_airframe` | 同左 / Same |
| 近距支援机 / Close air support aircraft | 近距支援机 · `small_plane_cas_airframe` | 同左 / Same |
| 攻击机 / Attack aircraft | 近距支援机 · `small_plane_cas_airframe` | 同左 / Same |
| 俯冲轰炸机 / Dive bomber | 近距支援机 · `small_plane_cas_airframe` | 同左 / Same |
| 鱼雷轰炸机 / Torpedo bomber | 海军轰炸机 · `small_plane_naval_bomber_airframe` | 同左 / Same |
| 海军轰炸机 / Naval bomber | 海军轰炸机 · `small_plane_naval_bomber_airframe` | 同左 / Same |
| 教练机 / Trainer | 战斗机 · `small_plane_airframe` | 同左 / Same |
| 轻型轰炸机 / Light bomber | 战术轰炸机 · `medium_plane_airframe` | 同左 / Same |
| 中型轰炸机 / Medium bomber | 战术轰炸机 · `medium_plane_airframe` | 同左 / Same |
| 侦察机 / Reconnaissance aircraft | 侦察机 · `medium_plane_scout_plane_airframe` | 同左 / Same |
| 电子战飞机 / Electronic warfare aircraft | 战术轰炸机 · `medium_plane_airframe` | 同左 / Same |
| 重型轰炸机 / Heavy bomber | 战略轰炸机 · `large_plane_airframe` | 同左 / Same |
| 战略轰炸机 / Strategic bomber | 战略轰炸机 · `large_plane_airframe` | 同左 / Same |
| 预警机 / Airborne early warning | 战略轰炸机 · `large_plane_airframe` | 同左 / Same |
| 空中加油机 / Aerial tanker | 战略轰炸机 · `large_plane_airframe` | 同左 / Same |
| 空中指挥控制机 / ABNCP | 战略轰炸机 · `large_plane_airframe` | 同左 / Same |
| 核动力轰炸机 / NB | 洲际战略轰炸机 · `strat_bomber_intercontinental_equipment` | 同左 / Same |
| 核动力巡航飞机 / NP | 海军巡逻轰炸机 · `large_plane_maritime_patrol_plane_airframe` | 同左 / Same |
| 海上巡逻机 / Maritime patrol aircraft | 海军巡逻轰炸机 · `large_plane_maritime_patrol_plane_airframe` | 同左 / Same |
| 反潜巡逻机 / Anti-submarine aircraft | 海军巡逻轰炸机 · `large_plane_maritime_patrol_plane_airframe` | 同左 / Same |
| 飞行艇 / Flying boat | 海军巡逻轰炸机 · `large_plane_maritime_patrol_plane_airframe` | 同左 / Same |
| 水上飞机 / Floatplane | 海军巡逻轰炸机 · `large_plane_maritime_patrol_plane_airframe` | 同左 / Same |
| 地效飞行战舰 / WIG | 海军巡逻轰炸机 · `large_plane_maritime_patrol_plane_airframe` | 同左 / Same |
| 运输机 / Transport aircraft | 运输机 · `transport_plane_equipment` | 同左 / Same |
| 运输滑翔机 / Transport glider | 运输机 · `transport_plane_equipment` | 同左 / Same |
| 舰载战斗机 / Carrier fighter | 舰载战斗机 · `cv_small_plane_airframe` | 同左 / Same |
| 舰载攻击机 / Carrier attack aircraft | 舰载近距支援机 · `cv_small_plane_cas_airframe` | 同左 / Same |
| 舰载海军轰炸机 / CVNAV | 舰载海军轰炸机 · `cv_small_plane_naval_bomber_airframe` | 同左 / Same |
| 舰载近距支援机 / CVCAS | 舰载近距支援机 · `cv_small_plane_cas_airframe` | 同左 / Same |
| 舰载反潜机 / CVASW | 舰载海军轰炸机 · `cv_small_plane_naval_bomber_airframe` | 同左 / Same |
| 舰载预警机 / CVAEW | 舰载战斗机 · `cv_small_plane_airframe` | 同左 / Same |
| 侦察无人机 / Reconnaissance UAV | 侦察机 · `medium_plane_scout_plane_airframe` | 同左 / Same |
| 察打一体无人机 / Unmanned combat aerial vehicle | 近距支援机 · `small_plane_cas_airframe` | 同左 / Same |
| 巡飞弹 / Loitering munition | 制导导弹 · `guided_missile_equipment` | 同左 / Same |
| 无人作战飞机 / UCAV | 近距支援机 · `small_plane_cas_airframe` | 同左 / Same |
| 飞行航母 / FLYCV | 空天母舰 · `mothership_equipment` | 同左 / Same |
| 空天母舰 / AEROCV | 空天母舰 · `mothership_equipment` | 同左 / Same |
| 轨道武器平台 / ORBW | 核弹道导弹 · `nuclear_missile_equipment` | 同左 / Same |
| 常规动力潜艇 / Conventional submarine | 潜艇 · `ship_hull_submarine` | 同左 / Same |
| 核动力攻击潜艇 / Nuclear attack submarine | 潜艇 · `ship_hull_submarine` | 同左 / Same |
| 常规动力导弹潜艇 / Missile submarine | 潜艇 · `ship_hull_submarine` | 同左 / Same |
| 袖珍潜艇 / Midget submarine | 潜艇 · `ship_hull_submarine` | 同左 / Same |
| 柴电攻击潜艇 / SSK | 潜艇 · `ship_hull_submarine` | 同左 / Same |
| 弹道导弹核潜艇 / SSBN | 潜艇 · `ship_hull_submarine` | 同左 / Same |
| 巡航导弹核潜艇 / SSGN | 潜艇 · `ship_hull_submarine` | 同左 / Same |
| 潜艇航母 / SSCV | 潜艇 · `ship_hull_submarine` | 同左 / Same |
| 巡洋潜艇 / SSC | 潜艇 · `ship_hull_submarine` | 同左 / Same |
| 舰队潜艇 / SSF | 潜艇 · `ship_hull_submarine` | 同左 / Same |
| 特种任务潜艇 / AGSS | 潜艇 · `ship_hull_submarine` | 同左 / Same |
| 驱逐舰 / Destroyer | 轻型船体 · `ship_hull_light` | 同左 / Same |
| 导弹驱逐舰 / Guided missile destroyer | 轻型船体 · `ship_hull_light` | 同左 / Same |
| 护航驱逐舰 / Destroyer escort | 轻型船体 · `ship_hull_light` | 同左 / Same |
| 护卫舰 / Frigate | 轻型船体 · `ship_hull_light` | 同左 / Same |
| 轻型护卫舰 / Corvette | 轻型船体 · `ship_hull_light` | 同左 / Same |
| 导弹护卫舰 / FFG | 轻型船体 · `ship_hull_light` | 同左 / Same |
| 濒海战斗舰 / LCS | 轻型船体 · `ship_hull_light` | 同左 / Same |
| 轻巡洋舰 / Light cruiser | 巡洋舰 · `ship_hull_cruiser` | 同左 / Same |
| 重巡洋舰 / Heavy cruiser | 巡洋舰 · `ship_hull_cruiser` | 同左 / Same |
| 导弹巡洋舰 / Guided missile cruiser | 巡洋舰 · `ship_hull_cruiser` | 同左 / Same |
| 战列巡洋舰 / Battlecruiser | 重型战舰 · `ship_hull_heavy` | 同左 / Same |
| 战列舰 / Battleship | 重型战舰 · `ship_hull_heavy` | 同左 / Same |
| 航空母舰 / Fleet aircraft carrier | 航空母舰 · `ship_hull_carrier` | 同左 / Same |
| 轻型航空母舰 / Light aircraft carrier | 航空母舰 · `ship_hull_carrier` | 同左 / Same |
| 护航航空母舰 / Escort carrier | 航空母舰 · `ship_hull_carrier` | 同左 / Same |
| 直升机母舰 / Helicopter carrier | 航空母舰 · `ship_hull_carrier` | 同左 / Same |
| 核动力航空母舰 / CVN | 航空母舰 · `ship_hull_carrier` | 同左 / Same |
| 超级航空母舰 / CVA | 航空母舰 · `ship_hull_carrier` | 同左 / Same |
| 两栖攻击舰 / Amphibious assault ship | 航空母舰 · `ship_hull_carrier` | 同左 / Same |
| 坦克登陆舰 / Landing ship | 运输船 · `convoy` | 同左 / Same |
| 两栖船坞攻击舰 / LHD | 航空母舰 · `ship_hull_carrier` | 同左 / Same |
| 船坞登陆舰 / LPD | 运输船 · `convoy` | 同左 / Same |
| 登陆艇 / Landing craft | 运输船 · `convoy` | 同左 / Same |
| 运输舰 / Transport ship | 运输船 · `convoy` | 同左 / Same |
| 鱼雷艇 / Torpedo boat | 轻型船体 · `ship_hull_light` | 同左 / Same |
| 导弹艇 / Missile boat | 轻型船体 · `ship_hull_light` | 同左 / Same |
| 巡逻艇 / Patrol boat | 轻型船体 · `ship_hull_light` | 同左 / Same |
| 炮舰 / Gunboat | 轻型船体 · `ship_hull_light` | 同左 / Same |
| 快速攻击艇 / FAC | 轻型船体 · `ship_hull_light` | 同左 / Same |
| 布雷舰 / Minelayer | 轻型船体 · `ship_hull_light` | 同左 / Same |
| 扫雷舰 / Minesweeper | 轻型船体 · `ship_hull_light` | 同左 / Same |
| 猎雷舰 / MHC | 轻型船体 · `ship_hull_light` | 同左 / Same |
| 舰队补给舰 / Replenishment ship | 支援船 · `support_ship_hull` | 同左 / Same |
| 修理舰 / Repair ship | 维修船 · `repair_ship_hull` | 同左 / Same |
| 医疗船 / Hospital ship | 支援船 · `support_ship_hull` | 同左 / Same |
| 水上飞机母舰 / Seaplane tender | 支援船 · `support_ship_hull` | 同左 / Same |
| 潜艇支援舰 / Submarine tender | 支援船 · `support_ship_hull` | 同左 / Same |
| 无人水面艇 / Unmanned surface vehicle | 支援船 · `support_ship_hull` | 同左 / Same |
| 舰队油船 / AO | 支援船 · `support_ship_hull` | 同左 / Same |
| 快速战斗支援舰 / AOE | 支援船 · `support_ship_hull` | 同左 / Same |
| 海洋调查船 / AGOR | 支援船 · `support_ship_hull` | 同左 / Same |
| 水文测量船 / AGS | 支援船 · `support_ship_hull` | 同左 / Same |
| 派克瑞特航母 / ICECV | 航空母舰 · `ship_hull_carrier` | 同左 / Same |
| 超重型榴弹炮 / super heavy artillery equipment | 超重型榴弹炮 · `super_heavy_artillery_equipment` | 同左 / Same |
| 自行超重型榴弹炮 / self propelled super heavy artillery equipment | 自行超重型榴弹炮 · `self_propelled_super_heavy_artillery_equipment` | 同左 / Same |
| 弹道导弹 / ballistic missile equipment | 弹道导弹 · `ballistic_missile_equipment` | 同左 / Same |
| 运输船 / convoy | 运输船 · `convoy` | 同左 / Same |
| 多级加速大口径火炮 / explosive ammo equipment | 多级加速大口径火炮 · `explosive_ammo_equipment` | 同左 / Same |
| 浮动港口 / floating harbor equipment | 浮动港口 · `floating_harbor_equipment` | 同左 / Same |
| 制导导弹 / guided missile equipment | 制导导弹 · `guided_missile_equipment` | 同左 / Same |
| 直升机 / helicopter equipment | 直升机 · `helicopter_equipment` | 同左 / Same |
| 步兵装备 / infantry equipment | 步兵装备 · `infantry_equipment` | 同左 / Same |
| 洲际战略轰炸机 / strat bomber intercontinental equipment | 洲际战略轰炸机 · `strat_bomber_intercontinental_equipment` | 同左 / Same |
| 机械化装备 / mechanized equipment | 机械化装备 · `mechanized_equipment` | 同左 / Same |
| 卡车 / motorized equipment | 卡车 · `motorized_equipment` | 同左 / Same |
| 核弹道导弹 / nuclear missile equipment | 核弹道导弹 · `nuclear_missile_equipment` | 同左 / Same |
| 地对空导弹 / sam missile equipment | 地对空导弹 · `sam_missile_equipment` | 同左 / Same |
| 巡洋舰 / ship hull cruiser | 巡洋舰 · `ship_hull_cruiser` | 同左 / Same |
| 重型战舰 / ship hull heavy | 重型战舰 · `ship_hull_heavy` | 同左 / Same |
| 装甲支援车 / armored support vehicle | 装甲支援车 · `armored_support_vehicle` | 同左 / Same |
| 超重型列车炮 / super heavy railway gun equipment | 超重型列车炮 · `super_heavy_railway_gun_equipment` | 同左 / Same |
| 支援装备 / support equipment | 支援装备 · `support_equipment` | 同左 / Same |
| 火车 / train equipment | 火车 · `train_equipment` | 同左 / Same |
| 自杀式飞行器 / small plane suicide airframe | 自杀式飞行器 · `small_plane_suicide_airframe` | 同左 / Same |
| 舰载自杀攻击机 / cv small plane suicide airframe | 舰载自杀攻击机 · `cv_small_plane_suicide_airframe` | 同左 / Same |
| 重型战斗机 / medium plane fighter airframe | 重型战斗机 · `medium_plane_fighter_airframe` | 同左 / Same |
| 喷气式战斗机 / jet fighter equipment | 喷气式战斗机 · `jet_fighter_equipment` | 同左 / Same |
| 火箭动力截击机 / rocket interceptor equipment | 火箭动力截击机 · `rocket_interceptor_equipment` | 同左 / Same |
| 喷气式战术轰炸机 / jet tac bomber equipment | 喷气式战术轰炸机 · `jet_tac_bomber_equipment` | 同左 / Same |
| 喷气式战略轰炸机 / jet strat bomber equipment | 喷气式战略轰炸机 · `jet_strat_bomber_equipment` | 同左 / Same |
| 自行反坦克车 / MBTD | 现代自行反坦克炮 · `modern_tank_destroyer_chassis` | 同左 / Same |
| 隐形轰炸机 / Medium bomber | 战术轰炸机 · `medium_plane_airframe` | 同左 / Same |
