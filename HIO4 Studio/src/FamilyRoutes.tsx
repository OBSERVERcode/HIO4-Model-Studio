import {t} from './i18n';
import RoleReview from './RoleReview';
import LevelLabel from './LevelLabel';
import {displayCode} from './displayCodes';
import CodeName from './CodeName';
import {modelPositionResolver} from './modelPosition';
import {catalogue} from './catalog';
import {gamePositions,gamePositionName} from './gamePositions';
import {useState} from 'react';
import {Button,Field,Text,Combobox,Option,Switch} from '@fluentui/react-components';
import Select,{selectPositioning} from './SearchSelect';
import {positionCatalogue} from './positionCatalog';
import {realityRoleLabel, realityRolesFor} from './realityRoles';
import type {State,Row} from './api';

export default function FamilyRoutes({row,state,onChange,defaultGame=false}:{defaultGame?:boolean;row:Row;state:State;onChange:(patch:Row)=>void}){
 const[query,setQuery]=useState<string|null>(null),[open,setOpen]=useState(false);
 const[showGame,setShowGame]=useState(defaultGame);
 const roles:Row[]=realityRolesFor(state),routes=gamePositions(state);
 const candidates=roles.filter(r=>row.reality_candidates?.includes(r.id));
 const registered=(id:string)=>routes.some(r=>(r.reality_roles||[r.reality_role]).includes(id));
 const eligible=roles.filter(r=>registered(r.id));
 const active=roles.find(r=>r.id===row.reality_role);
 const major=active?.major||row.reality_major||'',group=active?.group||row.reality_group||'';
 const categories=positionCatalogue(state,'reality').filter(c=>eligible.some(r=>(r.major||'CUSTOM')===c.code));
 const parent=categories.find(c=>c.code===major),groups=(parent?.children||[]).filter((m:Row)=>eligible.some(r=>r.major===major&&(r.group||'自定义')===m.key));
 const options=eligible.filter(r=>query!==null&&query.trim()?`${displayCode(r.code||r.id.toUpperCase())} ${r.code} ${r.name} ${r.en} ${r.group}`.toLowerCase().includes(query.toLowerCase()):(!major||r.major===major)&&(!group||r.group===group));
 const currentPosition=modelPositionResolver(state)(row,row),classifications=catalogue(state.project);
 const gamePath=(r:Row)=>{const c=classifications.find(c=>c.code===r.major_class),m=c?.children.find((m:Row)=>m.key===r.subrange);return [c?`${c.code} ${t(c.name)}`:r.major_class,m?`${m.code} ${t(m.name)}`:r.subrange,`${r.code||r.archetype||''} ${gamePositionName(r)}`].filter(Boolean).join(' / ');};
 const label=(r:Row)=>`${displayCode(r.code||r.id.toUpperCase())} ${realityRoleLabel(r)}`;
 const selected:string[]=active?routes.filter(r=>[active.id,...(row.additional_roles||[])].some(id=>r.reality_roles.includes(id))).map(r=>r.route_uid):(row.route_uids||(row.route_uid?[row.route_uid]:[]));
 const activeIds=active?[active.id,...(row.additional_roles||[])]:[];
 const mappedRoutes=routes.filter(r=>activeIds.some(id=>r.reality_roles.includes(id)));
 function match(id:string,origin='manual'){const role=roles.find(r=>r.id===id)!;const matches=routes.filter(r=>(r.reality_roles||[r.reality_role]).includes(id));const mapped=matches.find(r=>r.route_uid===row.route_uid)||matches[0];onChange({role_origin:origin,additional_roles:(row.additional_roles||[]).filter((other:string)=>other!==id),reality_role:id,reality_major:role.major,reality_group:role.group,route_uids:matches.map(r=>r.route_uid),route_uid:mapped?.route_uid||'',routes_unlocked:false,...(mapped?.major_class&&mapped?.subrange?{major_class:mapped.major_class,subrange:mapped.subrange}:{})});setQuery(null);}
 return <div className="asset-fields">
  <div className="position-display-toggles"><Text weight={!showGame?'semibold':'regular'}>{t("现实定位")}</Text><Switch aria-label={t("切换现实定位和游戏定位")} checked={showGame} onChange={(_,d)=>setShowGame(d.checked)}/><Text weight={showGame?'semibold':'regular'}>{t("游戏定位")}</Text></div>
  {row.reference_game_positions?.length>0&&<Text size={200}>{t('原始游戏定位')} · {row.reference_game_positions.join(' / ')}</Text>}
  {row.role_origin==='local'&&<Text size={200}>{t('本地映射建议，可修改')}</Text>}
  {row.source_inventory&&<RoleReview key={row.model_uid} roles={eligible} onSelect={id=>match(id,'ai_review')}/>}
  {!active&&candidates.length>0&&<div className="mapped-position-list"><strong>{t('来自原登记的候选，请确认现实定位')}</strong>
    {candidates.map(r=><Button key={r.id} size="small" onClick={()=>match(r.id)}>{realityRoleLabel(r)}</Button>)}</div>}
  {!showGame&&<div className="asset-fields"><Text weight="semibold">{t("现实定位")}</Text><Field label={<LevelLabel name={t("现实装备类别")} level="I"/>}><Select value={major} onChange={e=>onChange({reality_major:e.target.value,reality_group:'',reality_role:'',route_uids:[],route_uid:''})}><option value="">{t("选择现实装备类别")}</option>{categories.map(c=><option key={c.code} value={c.code}>{c.code} {t(c.name)}</option>)}</Select></Field><Field label={<LevelLabel name={t("现实装备系列")} level="II"/>}><Select value={group} onChange={e=>onChange({reality_group:e.target.value,reality_role:'',route_uids:[],route_uid:''})}><option value="">{t("选择现实装备系列")}</option>{groups.map((g:Row)=><option key={g.key} value={g.key}>{g.code} {t(g.name)}</option>)}</Select></Field><Field label={<LevelLabel name={t("具体定位")} level="III"/>}><Combobox open={open} positioning={selectPositioning} listbox={{style:{maxHeight:320,overflowY:'auto'}}} placeholder={t("输入缩写或全名，可搜索全部分类")} value={query??(active?label(active):'')} selectedOptions={active?[active.id]:[]} onChange={e=>{setQuery(e.target.value);setOpen(true);}} onOpenChange={(_,d)=>{setOpen(d.open);if(!d.open)setQuery(null);}} onOptionSelect={(_,d)=>{if(d.optionValue){match(d.optionValue);setOpen(false);}}}>{options.map(r=><Option key={r.id} value={r.id} text={label(r)}><CodeName text={label(r)}/></Option>)}</Combobox></Field></div>}
  {!showGame&&active&&row.additional_roles?.length>0&&<div className="mapped-position-list">
   <Text weight="semibold">{t('保留的其他定位')}</Text>
   {roles.filter(r=>row.additional_roles.includes(r.id)).map(r=><div key={r.id}>{realityRoleLabel(r)} <Button size="small" appearance="subtle"
     onClick={()=>onChange({additional_roles:row.additional_roles.filter((id:string)=>id!==r.id)})}>{t('移除')}</Button></div>)}
  </div>}
  {!showGame&&active&&<div className="mapped-position-list"><Text weight="semibold">{t("对应游戏定位")}</Text>{mappedRoutes.length?mappedRoutes.map(r=><Text key={r.route_uid} size={200}>{gamePath(r)}{r.route_uid===row.route_uid?t(" · 当前使用"):''}</Text>):<Text size={200}>{t("此现实定位尚未建立游戏链路。")}</Text>}</div>}
  {showGame&&<div className="asset-fields"><Text weight="semibold">{t("游戏定位")}</Text><Field label={<LevelLabel name={t("具体游戏定位")} level="III"/>}><Select value={row.route_uid||''} onChange={e=>{const route=routes.find(r=>r.route_uid===e.target.value);onChange({routes_unlocked:true,route_uid:e.target.value,route_uids:route?[route.route_uid]:[],...(route?.major_class&&route?.subrange?{major_class:route.major_class,subrange:route.subrange}:{})});}}><option value="">{t("选择游戏定位")}</option>{(active?mappedRoutes:routes).map(r=><option key={r.route_uid} value={r.route_uid}>{gamePath(r)}</option>)}</Select></Field><Text size={200}>{selected.length?t("已关联：{0}", routes.filter(r=>selected.includes(r.route_uid)).map(gamePath).join('、')):t("尚未关联游戏定位。")}</Text><Text size={200}>{t("列表分类：")}{currentPosition.major_class} / {currentPosition.middleLabel}</Text></div>}
 </div>;
}
