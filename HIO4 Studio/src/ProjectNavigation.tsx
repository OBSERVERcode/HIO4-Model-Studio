import {t} from './i18n';
import CodeName from './CodeName';
import {useDisclosure} from './DisclosureSettings';
import {CountryLanguageContext} from './CountryLanguage';
import {hostMarks} from './hostCatalog';
import {modelPositionResolver,viewRows,type ModelView} from './modelPosition';
import PositionNavigation from './PositionNavigation';
import { countryInfo,countryLabel,countryShortName } from './countries';
import { useState,useContext } from 'react';
import { Button } from '@fluentui/react-components';
import { Box24Regular, FolderOpen24Regular, FolderArrowUp24Regular, Link24Regular, Play24Regular, Settings24Regular, ChevronDown16Regular, ChevronRight16Regular } from '@fluentui/react-icons';
import type { State } from './api';
import { majorsFor } from './catalog';
export default function ProjectNavigation({modelView,flags,open,page,onPage,state,country,branch,onFilter,contextFilter,onContextFilter}: {
 modelView:ModelView; flags?:Record<string,string>;contextFilter:string;onContextFilter:(value:string)=>void;open:boolean;onToggle:()=>void;page:string;onPage:(page:any)=>void;state?:State;country:string;branch:string;onFilter:(country:string,branch:string)=>void;
}) {
 const {language}=useContext(CountryLanguageContext);
 const disclosure=useDisclosure();
 const closed={has:(key:string)=>!disclosure.isOpen(key)};
 const toggle=disclosure.toggle;
 const view=page==='models'?modelView:'reality';
 const marks=state?hostMarks(state,view==='game'):undefined;
 const position=state?modelPositionResolver(state,view):undefined;
 const familyIndex=new Map(state?.families.map(f=>[f.family_uid,f]));
 const modelFamily=(m:any)=>familyIndex.get(m.family_uid)||m.pending_family;
 const review=state?.project.registration_review==='UTT 1.1' && page==='models';
 const countryTag=(m:any)=>state?.countries.find(c=>c.country_uid===modelFamily(m)?.country_uid)?.source_tag||'GEN';
 const indexed=new Map<string,State['models']>();
 for(const m of state?.models||[]){if(m.deleted)continue;const tag=countryTag(m);if(!indexed.has(tag))indexed.set(tag,[]);indexed.get(tag)!.push(m);}
 const countryModels=(tag:string)=>indexed.get(tag)||[];
 const countries=state?.countries.filter(c=>countryModels(c.source_tag).length||state.families.some(f=>!f.deleted&&f.country_uid===c.country_uid)).sort((a,b)=>
   Number(b.source_tag==='GEN')-Number(a.source_tag==='GEN') || a.source_tag.localeCompare(b.source_tag)
 )||[];
 return <aside className={`project-nav ${open?'expanded':'collapsed'}`}>
  <div className="nav-rail">{([['models',Box24Regular,t("模型管理")],['preparation',Box24Regular,t("预备导入")],['assets',FolderArrowUp24Regular,t("模型与图标提取")],['library',Link24Regular,t("装备定位")],['ordering',FolderOpen24Regular,t("宏观管理")],['build',Play24Regular,t("构建与发布")]] as const).map(([key,Icon,label])=><Button key={key} appearance={page===key||(key==='library'&&page==='reality')?'primary':'subtle'} icon={<Icon/>} aria-label={label} title={label} onClick={()=>onPage(key)}/>)}<Button className="rail-settings" appearance={page==='settings'?'primary':'subtle'} icon={<Settings24Regular/>} aria-label={t("设置")} title={t("设置")} onClick={()=>onPage('settings')}/></div>
  {page!=='models'&&page!=='preparation'&&<div className="nav-tree" inert={!open}><strong>{{assets:t("模型与图标提取"),preparation:t("预备导入"),library:t("装备定位"),reality:t("装备定位"),ordering:t("宏观管理"),build:t("构建与发布"),settings:t("设置")}[page]}</strong>{page==='library'||page==='reality'?<>{(['library','reality'] as const).map(view=><div key={view}><button className={`nav-section-choice ${page===view?'tree-selected':''}`} onClick={()=>onPage(view)}>{view==='library'?t("游戏定位与链路"):t("现实定位")}</button>{page===view&&state&&<PositionNavigation state={state} mode={view==='reality'?'reality':'game'} value={contextFilter} onChange={onContextFilter}/>}</div>)}</>:page==='ordering'?<><button className={contextFilter!=='countries'?'tree-selected':''} onClick={()=>onContextFilter('classes')}>{t("军种分类")}</button><button className={contextFilter==='countries'?'tree-selected':''} onClick={()=>onContextFilter('countries')}>{t("国家管理")}</button></>:<p>{page==='assets'?t("提取模型和设计器图标及其依赖。"):page==='preparation'?t("扫描模型、整理依赖，确认后合并到主项目。"):page==='build'?t("暂存生成、差异检查、发布与回退。"):t("外观、项目路径与游戏目录。")}</p>}</div>}
  {(page==='models'||page==='preparation')&&<div className="nav-tree" inert={!open}><strong>{page==='preparation'?t("预备导入"):t("模型管理")}</strong><button className={country==='all'&&branch==='all'?'tree-selected':''} onClick={()=>{onPage(page);onFilter('all','all');}}><span className="country-context"><img className="country-flag" src={countryInfo('all').image} alt={t("地球")}/><CodeName code="ALL" name={t("全部国家与装备类别")}/></span></button>{review&&<button className={branch==='X'&&country==='all'?'tree-selected':''} onClick={()=>{onPage(page);onFilter('all','X');}}><CodeName code="X" name={t("未分类")}/><small className="nav-count">{state?.models.filter(m=>!m.deleted&&!m.route_uid&&!m.reality_role&&!state?.families.find(f=>f.family_uid===m.family_uid)?.reality_role).length}</small></button>}{countries.map(c=><div key={c.country_uid}>
   <button className={`country-block ${country===c.source_tag?'tree-selected':''}`} aria-expanded={!closed.has(c.source_tag)} onClick={()=>{toggle(c.source_tag);onPage(page);onFilter(c.source_tag,'all');}}>{closed.has(c.source_tag)?<ChevronRight16Regular/>:<ChevronDown16Regular/>}<span><img className="country-flag" src={countryInfo(c.game_tag||c.source_tag,state?.project).image} alt=""/> <CodeName code={c.game_tag||c.source_tag} name={countryShortName(c.game_tag||c.source_tag,state?.project,language)}/></span><small className="nav-count">{countryModels(c.source_tag).length}</small></button>
   {!closed.has(c.source_tag)&&<button className={`branch-block ${country===c.source_tag&&branch==='X'?'tree-selected':''}`} onClick={()=>onFilter(c.source_tag,'X')}><CodeName code="X" name={review?t('未分类'):t("未匹配定位")}/><small className="nav-count">{countryModels(c.source_tag).filter(m=>!m.route_uid&&!m.reality_role&&!state?.families.find(f=>f.family_uid===m.family_uid)?.reality_role).length}</small></button>}
   {!closed.has(c.source_tag)&&Object.entries(majorsFor(state?.project)).filter(([key])=>!review||key!=='X').map(([key,label])=>{const count=countryModels(c.source_tag).filter(m=>viewRows(m,view).some(row=>position?.(modelFamily(m),row).major_class===key)).length;return <button key={key} className={`branch-block ${country===c.source_tag&&branch===key?'tree-selected':''}`} onClick={()=>{onPage(page);onFilter(c.source_tag,key);}}><CodeName level="I" code={key} badge={marks?.get(key)} name={label}/><small className="nav-count">{count}</small></button>;})}
  </div>)}</div>}
 </aside>;
}
