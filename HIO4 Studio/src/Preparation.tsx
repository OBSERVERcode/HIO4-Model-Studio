import GameLibrary from './GameLibrary';
import {localizeMessage, t,uiName,uiLanguage} from './i18n';
import {variantNames} from './variantNames';
import {createPortal} from 'react-dom';
import CodeName from './CodeName';
import {countryInfo} from './countries';
import {useEffect,useMemo,useState,useRef} from 'react';
import {Badge,Button,Checkbox,Field,Input,Text,Spinner,Switch,Textarea} from '@fluentui/react-components';
import {Dismiss24Regular,Search24Regular,Save24Regular,Delete24Regular} from '@fluentui/react-icons';
import {bridge,clone,type Row,type Snapshot,type State} from './api';
import AssetPreview from './AssetPreview';
import ListPanel from './ListPanel';
import PathField from './PathField';
import Select from './SearchSelect';
import ModelHierarchy from './ModelHierarchy';
import {preparationView,preparationFamilies} from './preparationView';
import FamilyRoutes from './FamilyRoutes';

type Draft={state:State;revision:number;catalog:Row|null;recheck_summary?:{resolved:number;total:number}};
const labels:Record<string,string>={independent_entry:'默认独立型号',attachment_choice:'attach 装配待选择'};
export default function Preparation({main,onMerged,onState,countryFilter,majorFilter}:{main:Snapshot;onMerged:()=>Promise<void>;onState:(state:State)=>void;countryFilter:string;majorFilter:string}){
 const[draft,setDraft]=useState<Draft|null>(null),[selected,setSelected]=useState<string|null>(null);
 const savedDraft=useRef<Draft|null>(null),editStart=useRef<Draft|null>(null);
 const[deleteTarget,setDeleteTarget]=useState<{family?:string;model?:string;name:string}|null>(null);
 function acceptDraft(value:Draft){if(value.state.project.game_root)setGame(value.state.project.game_root);setDraft(value);savedDraft.current=value;editStart.current=value;}
 const[joinFamily,setJoinFamily]=useState<string|null>(null),[joinModel,setJoinModel]=useState('');
 const[confirmClear,setConfirmClear]=useState(false);
 const[fileMode,setFileMode]=useState(false),[fileText,setFileText]=useState('');
 const[path,setPath]=useState(''),[game,setGame]=useState(main.state.project.game_root||'');
 const[kind,setKind]=useState('all'),[search,setSearch]=useState('');
 const[busy,setBusy]=useState(''),[error,setError]=useState(''),[notice,setNotice]=useState('');
 async function run(label:string,task:()=>Promise<void>){setBusy(label);setError('');setNotice('');try{await task();}catch(e){setError(String(e instanceof Error?e.message:e));}finally{setBusy('');}}
 useEffect(()=>{void run('读取预备区',async()=>acceptDraft(await bridge<Draft>('preparation_load')));},[main.state.project.project_uid]);
 const view=useMemo(()=>draft?preparationView(draft.state,main.state):null,[draft?.state,main.state]);
 useEffect(()=>{if(view)onState(view);},[view,onState]);
 if(!draft||!view)return <div>{error||t("正在读取预备导入…")}</div>;
 const editorHost=document.getElementById('preparation-editor-host');
 const state=draft.state,families=preparationFamilies(state,main.state),model=state.models.find(m=>m.model_uid===selected),family=families.find(f=>f.family_uid===(model?.target_family_uid||model?.pending_family?.family_uid))||model?.pending_family;
 const discoveredPositions:Row[]=draft.catalog?.named_position_candidates||[];
 const dependencyIssues:Row[]=draft.catalog?.dependency_issues||[];
 const familyIndex=new Map(families.map(f=>[f.family_uid,f]));
 const countryIndex=new Map(state.countries.map(c=>[c.country_uid,c]));
 const rows=view.models.filter(m=>{const f=familyIndex.get(m.family_uid)||m.pending_family,c=countryIndex.get(f?.country_uid);return !m.deleted&&(countryFilter==='all'||c?.source_tag===countryFilter)&&(majorFilter==='all'||(majorFilter==='X'?!m.route_uid:f?.major_class===majorFilter))&&(kind==='all'||m.source_inventory.category===kind)&&`${m.name_en} ${m.name_zh} ${m.source_entity}`.toLowerCase().includes(search.toLowerCase());});
 const visibleIds=new Set(rows.map(m=>m.model_uid));
 function joinTarget(id:string,uid=selected){const next=clone(draft!);const m=next.state.models.find(m=>m.model_uid===uid)!;const f=families.find(f=>f.family_uid===id);if(f)Object.assign(m,variantNames(m,f));m.target_family_uid=id;m.family_mode='existing';m.is_base=false;setDraft(next);}
 const hasFamilyMembers=state.models.some(m=>!m.deleted&&m.target_family_uid===model?.pending_family?.family_uid);
 const joinChoices=families.filter(f=>f._base_uid!==selected&&!hasFamilyMembers);


 function patchModel(patch:Row){const next=clone(draft!);Object.assign(next.state.models.find(m=>m.model_uid===selected)!,patch);setDraft(next);}
 function patchFamily(patch:Row){const next=clone(draft!);Object.assign(next.state.models.find(m=>m.model_uid===selected)!.pending_family,patch);setDraft(next);}
 async function persist(){
  const state=draft!.state;
  // The kernel restores scan evidence from the saved catalogue.
  const editable={...state,models:state.models.map(m=>({...m,source_inventory:undefined}))};
  const result=await bridge<Draft>('preparation_save',{state:editable,preparation_revision:draft!.revision});
  acceptDraft(result);return result;
 }
 function openEditor(id:string){if(id!==selected)editStart.current=draft;setDeleteTarget(null);setSelected(id);}
 function cancelEdit(){if(editStart.current)setDraft(clone(editStart.current));setSelected(null);setDeleteTarget(null);setError('');setNotice('已取消本次编辑，未修改源文件');}
 function cancelAll(){if(savedDraft.current)setDraft(clone(savedDraft.current));setSelected(null);setDeleteTarget(null);setConfirmClear(false);setError('');setNotice('已恢复到上次保存的预备区');}
 function removePending(){
  if(!deleteTarget)return;
  const next=clone(draft!),ids=new Set(next.state.models.filter(m=>!m.deleted&&(deleteTarget.family?(m.target_family_uid||m.pending_family?.family_uid)===deleteTarget.family:m.model_uid===deleteTarget.model)).map(m=>m.model_uid));
  const user=next.state.models.find(m=>!m.deleted&&!ids.has(m.model_uid)&&ids.has(m.reuse_model_uid));
  if(user){setError(`无法删除：${uiName(user)} 正在完整复用此型号，请先修改复用关系`);setDeleteTarget(null);return;}
  if(deleteTarget.family)next.state.project.preparation_hidden_families=[...(next.state.project.preparation_hidden_families||[]),deleteTarget.family];
  next.state.models.filter(m=>ids.has(m.model_uid)).forEach(m=>{m.deleted=true;m.import_selected=false;m.enabled=false;});
  
  setDraft(next);setSelected(null);setDeleteTarget(null);setNotice(`已移除 ${ids.size} 个预备型号，点击“保存预备区”保留，或“取消修改”恢复。源文件及宿主的源依赖不受影响。`);
 }
 return <>
   <div className="pagehead"><div><div className="management-heading"><Text size={700} weight="semibold">{t("预备导入")}</Text><span className="country-context">{countryFilter!=='unmatched'&&<img className="country-flag" src={countryInfo(countryFilter,state.project).image} alt=""/>}<CodeName code={countryFilter==='all'?'ALL':countryFilter==='unmatched'?'—':countryFilter} name={countryFilter==='unmatched'?t("未匹配定位"):countryInfo(countryFilter,state.project).zh}/></span></div><p>{t("先核对外观和依赖，编辑名称与分类，确认后合并到主项目。")}</p></div><div className="actions"><Button disabled={!!busy||!state.models.length} onClick={()=>setConfirmClear(true)}>{t("取消导入")}</Button></div></div>
   {busy&&<Spinner label={localizeMessage(busy)}/>} {error&&<div role="alert" className="validation">{localizeMessage(error)}</div>}{notice&&<Text>{localizeMessage(notice)}</Text>}
   {!!dependencyIssues.length&&<details className="card"><summary>{t("来源依赖待核对")}</summary>
     <ul>{dependencyIssues.map(item=><li key={item.name}>{item.name} · {item.status}</li>)}</ul>
   </details>}
   {state.models.length>0&&discoveredPositions.length>0&&<details className="card"><summary>{t("发现")}{" "}{discoveredPositions.length}{" "}{t("个来源装备定位")}</summary><Text>{t("在游戏定位中新增具体定位，再通过新增链路登记下列装备族。")}</Text><ul>{discoveredPositions.map(item=><li key={item.archetype}><code>{item.archetype}</code> · {item.issue||t("具名生成字段齐备")}</li>)}</ul></details>}
   {!state.models.length?<div className="card asset-fields"><GameLibrary root={game} disabled={!!busy} onPick={item=>void run('扫描模型与依赖',async()=>{
      acceptDraft(await bridge<Draft>('preparation_scan',{preparation_revision:draft.revision,source_path:item.source,game_entity:item.entity,dependency_roots:game?[game]:[]}));
    })}/><Switch label={t("逐项选择必要文件")} checked={fileMode} onChange={(_,d)=>setFileMode(d.checked)}/>{fileMode?<Field label={t("必要文件路径（每行一个）")}><Textarea rows={6} value={fileText} onChange={(_,d)=>setFileText(d.value)}/><Button disabled={!window.physicalFiles} onClick={async()=>{const files=await window.physicalFiles!.choose("resources",fileText.split("\n").at(-1));if(files.length)setFileText([fileText,...files].filter(Boolean).join("\n"));}}>{t("选择多个文件")}</Button></Field>:<PathField label={t("来源 Mod 或 gfx 目录")} directory required value={path} onChange={setPath}/>}<PathField label={t("游戏本体依赖目录")} directory value={game} onChange={setGame}/><Button appearance="primary" disabled={!!busy} onClick={()=>void run('扫描模型与依赖',async()=>{if(fileMode?!fileText.trim():!path.trim())throw Error('请选择必要文件或来源目录');acceptDraft(await bridge<Draft>('preparation_scan',{preparation_revision:draft.revision,source_path:fileMode?'':path,source_files:fileMode?fileText.split(/\r?\n/).map(s=>s.trim()).filter(Boolean):undefined,country:"ALL",dependency_roots:game?[game]:[]}));})}>{t("识别并加入预备导入")}</Button></div>:<>
   {confirmClear&&<><Text>{t("取消本批导入并清理未被主项目引用的导入副本，返回初始页面。原始资源和已合并内容保留。")}</Text><Button onClick={()=>void run("清空预备区",async()=>{acceptDraft(await bridge<Draft>("preparation_clear",{preparation_revision:draft.revision}));setSelected(null);setConfirmClear(false);setSearch("");setPath("");setFileText("");setKind("all");setDeleteTarget(null);})}>{t("确认取消导入")}</Button><Button onClick={()=>setConfirmClear(false)}>{t("继续编辑")}</Button></>}
   {joinFamily&&<div className="card asset-fields"><Field label={t("选择要加入该家族的预备型号")}><Select value={joinModel} onChange={e=>setJoinModel(e.target.value)}><option value="">{t("选择本批型号")}</option>{state.models.filter(m=>!m.deleted&&m.pending_family?.family_uid!==joinFamily&&!state.models.some(x=>!x.deleted&&x.target_family_uid===m.pending_family?.family_uid)).map(m=><option key={m.model_uid} value={m.model_uid}>{uiName(m)}</option>)}</Select></Field><div className="actions"><Button disabled={!joinModel} onClick={()=>{joinTarget(joinFamily,joinModel);openEditor(joinModel);setJoinFamily(null);}}>{t("加入家族")}</Button><Button onClick={()=>setJoinFamily(null)}>{t("取消")}</Button></div></div>}
   {deleteTarget&&<div role="alert" className="card"><Text>{t("从预备区移除")}{deleteTarget.family?t("家族及其全部型号"):t("型号")}：{deleteTarget.name}{t("？仅移除预备条目，不删除源文件；这里只移除本批预备型号，主项目型号不受影响。保存前可取消修改恢复。")}</Text><Button disabled={!!busy} onClick={removePending}>{t("确认删除")}</Button><Button disabled={!!busy} onClick={()=>setDeleteTarget(null)}>{t("取消删除")}</Button></div>}
   <AssetPreview state={view} model={view.models.find(m=>m.model_uid===selected)} label={model?{display:`[${model.author||t("待填写作者")}] [${state.countries.find(c=>c.country_uid===family?.country_uid)?.source_tag||''}] ${uiName(view.models.find(m=>m.model_uid===selected))}`,standard:t("合并时自动生成"),pool_name:false}:undefined}/>
   <ListPanel header={<div className="toolbar-row"><Input className="search" contentBefore={<Search24Regular/>} placeholder={t("搜索名称或源 Entity")} value={search} onChange={(_,d)=>setSearch(d.value)}/><Select aria-label={t("导入内容筛选")} value={kind} onChange={e=>setKind(e.target.value)}><option value="all">{t("全部内容")}</option>{Object.entries(labels).map(([k,label])=><option key={k} value={k}>{t(label)}</option>)}</Select><Text size={200}>{rows.length}{" "}{t("个单位")}</Text></div>}>
    <div className="hierarchy preparation-list-scroll">{(rows.some(m=>!!m.route_uid)||view.families.length>0)&&<ModelHierarchy snap={{...main,state:view,numbers:{}}} models={view.models.filter(m=>visibleIds.has(m.model_uid)&&!!m.route_uid&&!!m.family_uid)} selected={selected} onSelect={openEditor} onEdit={m=>openEditor(m.model_uid)} onAdd={f=>{setJoinFamily(f.family_uid);setJoinModel('');}} onFamilyEdit={f=>{const m=rows.find(m=>(m.target_family_uid||m.pending_family?.family_uid)===f.family_uid);if(m)openEditor(m.model_uid);}} onFamilyDelete={f=>setDeleteTarget({family:f.family_uid,name:uiName(f)})} country={countryFilter} major={majorFilter} search={search}/>}
    {rows.some(m=>!m.route_uid||!m.family_uid)&&<div className="hierarchy"><div className="category-heading">{t("待设置 · 暂不建立家族")}</div><div className="unit-grid unit-header"><span>{t("编号")}</span><span>{t("单位名称")}</span><span>{t("作者")}</span><span>{t("状态")}</span></div>{rows.filter(m=>!m.route_uid||!m.family_uid).map(m=><div key={m.model_uid} className={`unit-grid unit-row ${selected===m.model_uid?'unit-selected':''}`} tabIndex={0} onClick={()=>openEditor(m.model_uid)} onKeyDown={e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();openEditor(m.model_uid);}}}><strong>{t("草稿")}</strong><span><strong>{uiName(m)}</strong>{uiLanguage()==='zh'&&m.name_zh&&<small>{m.name_en}</small>}</span><span>{m.author||'—'}</span><Badge appearance="tint">{m.route_uid?t("待选家族"):t("待定位")}</Badge></div>)}</div>}
    {!rows.length&&<div className="empty">{t("没有符合条件的单位。")}</div>}
    </div>
   </ListPanel><div className="selection preparation-actions"><span>{t("待合并")}{" "}{state.models.filter(m=>!m.deleted&&m.import_selected).length}{" "}{t("个型号")}{!state.models.some(m=>!m.deleted&&m.import_selected)&&<small style={{display:'block'}}>{t("请打开型号，勾选“选入待合并列表”；资源阻断时请先重新检查依赖。")}</small>}</span><div className="actions"><Button disabled={!!busy} onClick={()=>{const next=clone(draft);next.state.models.filter(m=>!m.deleted&&m.source_inventory.status==='resolved'&&!m.source_inventory.requires_attach_choice&&m.attach_import_mode!=='dependency').forEach(m=>m.import_selected=true);setDraft(next);}}>{t("选择完整型号")}</Button><Button disabled={!!busy} onClick={()=>{const next=clone(draft);next.state.models.forEach(m=>m.import_selected=false);setDraft(next);}}>{t("取消全部选择")}</Button><Button disabled={!!busy} onClick={cancelAll}>{t("取消修改")}</Button><Button disabled={!!busy} onClick={()=>void run('保存预备区',async()=>{await persist();setNotice('预备区已保存，主项目未修改');})}>{t("保存预备区")}</Button><Button appearance="primary" disabled={!!busy||!state.models.some(m=>!m.deleted&&m.import_selected)} onClick={()=>void run('合并到主项目',async()=>{const saved=await persist();const result=await bridge<{merged:number;duplicates:number;preparation:Draft}>('preparation_merge',{preparation_revision:saved.revision,revision:main.state.project.revision});acceptDraft(result.preparation);setSelected(null);await onMerged();setNotice(`净新增 ${result.merged} 个型号，合并重复项 ${result.duplicates} 个`);})}>{t("合并所选到主项目")}</Button></div></div></>}
  {model&&family&&editorHost&&createPortal(<div className="editor-shell is-open"><aside className="editor preparation-editor"><div className="editor-head"><div><strong>{t("编辑单位")}</strong><small>{t(labels[model.source_inventory.category])} · {model.source_inventory.status==='resolved'?t("资源完整"):t("资源阻断")}</small></div><Button appearance="subtle" icon={<Dismiss24Regular/>} aria-label={t("关闭预备编辑")} disabled={!!busy} onClick={cancelEdit}/></div><div className="editor-scroll">
   <Checkbox label={model.source_inventory.requires_attach_choice?t("将当前节点作为独立型号合并（保留自身依赖）"):t("选入待合并列表")} checked={!!model.import_selected} disabled={model.source_inventory.status!=='resolved'} onChange={(_,d)=>patchModel({import_selected:!!d.checked,attach_import_mode:d.checked?'whole':'dependency'})}/>
   <Text size={200}>{t("未勾选的挂件仍会作为所选宿主的依赖提取，不会丢失。")}</Text>
   {model.source_inventory.issues.map((s:string,i:number)=><Text key={i} className="validation">{localizeMessage(s)}</Text>)}
   <details open={model.source_inventory.status!=='resolved'}><summary>{t("资源依赖检查")}</summary><div className="asset-fields"><PathField label={t("游戏本体依赖目录")} directory value={game} onChange={setGame}/><Button disabled={!!busy} onClick={()=>void run('重新检查资源依赖',async()=>{const saved=await persist();const result=await bridge<Draft>('preparation_recheck',{preparation_revision:saved.revision,dependency_roots:game?[game]:[]});acceptDraft(result);setNotice(`资源检查完成：${result.recheck_summary?.resolved} / ${result.recheck_summary?.total} 个型号完整`);})}>{t("重新检查依赖")}</Button></div></details>
   {!model.target_family_uid&&<FamilyRoutes key={model.model_uid} defaultGame={!model.reality_role&&!model.reality_candidates?.length} state={state} row={{...family,...model}} onChange={patch=>{if(model.target_family_uid)return;const next=clone(draft);const m=next.state.models.find(m=>m.model_uid===selected)!;const f=m.pending_family;Object.assign(m,patch);Object.assign(f,{major_class:patch.major_class||f.major_class,subrange:patch.subrange||f.subrange});setDraft(next);}}/>}
   {(model.family_mode==='existing'||model.target_family_uid)?<>
   <Field label={<span>{t("英文改型后缀")}{" "}<span className="field-required">{t("必填")}</span></span>}><Input contentBefore={<span className="variant-base-prefix">{model.target_family_uid?family.name_en:t("先选择家族")}</span>} value={model.variant_suffix??variantNames(model,family).variant_suffix} onChange={(_,d)=>patchModel({variant_suffix:d.value})}/></Field>
   <Field label={t("中文改型后缀")}><Input contentBefore={<span className="variant-base-prefix">{model.target_family_uid?family.name_zh||family.name_en:t("先选择家族")}</span>} value={model.variant_suffix_zh??''} onChange={(_,d)=>patchModel({variant_suffix_zh:d.value})}/></Field>
   <Text size={200}>{t("完整名称：")}{uiName(view.models.find(m=>m.model_uid===model.model_uid))}{t("。中文后缀留空时使用英文后缀。")}</Text>
   </>:<><Field label={<span>{t("英文名称")}{" "}<span className="field-required">{t("必填")}</span></span>}><Input value={model.name_en} onChange={(_,d)=>patchModel({name_en:d.value})}/></Field>
   <Field label={t("中文名称")}><Input value={model.name_zh} onChange={(_,d)=>patchModel({name_zh:d.value})}/></Field></>}
   <Field label={t("接收国家")}><Select value={model.recipient_tag||''} onChange={e=>{patchModel({recipient_tag:e.target.value});const next=clone(draft);const m=next.state.models.find(m=>m.model_uid===selected)!;m.recipient_tag=e.target.value;m.pending_family.country_uid=state.countries.find(c=>(c.game_tag||c.source_tag)===e.target.value)?.country_uid||'';setDraft(next);}}><option value="">{t("请选择国家（来源未唯一指定）")}</option>{main.state.countries.map(c=><option key={c.country_uid} value={c.game_tag||c.source_tag}>{c.source_tag==='GEN'?t("GEN 通用（所有国家）"):c.game_tag||c.source_tag}</option>)}</Select></Field>
   <Field label={<span>{t("作者")}{" "}<span className="field-required">{t("必填")}</span></span>}><Input value={model.author} onChange={(_,d)=>patchModel({author:d.value})}/></Field>
   <div className="position-display-toggles"><Text>{t("基础型号")}</Text><Switch aria-label={t("基础型号或选择已有家族")} disabled={state.models.some(m=>!m.deleted&&m.target_family_uid===model.pending_family?.family_uid)} checked={model.family_mode==='existing'||!!model.target_family_uid} onChange={(_,d)=>patchModel({family_mode:d.checked?'existing':'base',target_family_uid:'',is_base:!d.checked})}/><Text>{t("选择已有家族")}</Text></div>
   {(model.family_mode==='existing'||model.target_family_uid)?<><Field label={t("已有家族")}><Select value={model.target_family_uid||''} onChange={e=>joinTarget(e.target.value)}><option value="">{t("选择模型管理或本批家族")}</option>{joinChoices.map(f=><option key={f.family_uid} value={f.family_uid}>{f._origin==='main'?t("模型管理"):t("本批导入")} · {uiName(f)}</option>)}</Select></Field><Text size={200}>{t("继承基础型号的定位和年份。主项目型号不会显示在预备列表中。")}{model.target_family_uid&&<>{" "}{t("当前家族：")}{family.name_zh||family.name_en}{t("；服役年份：")}{family.first_service_year||t("未填写")}{t("；游戏定位：")}{state.routes.find(r=>r.route_uid===view.models.find(m=>m.model_uid===model.model_uid)?.route_uid)?.name||t("未匹配")}。</>}</Text></>:<>
   <Text size={200}>{t("以当前型号名称创建家族，家族名称与定位随基础型号更新。")}</Text>
   <Field label={<span>{t("基础型号服役起始年份")}{" "}<code>first_service_year</code> <span className="field-required">{t("生成必填")}</span></span>}><Input type="number" value={family.first_service_year??''} onChange={(_,d)=>patchFamily({first_service_year:d.value?Number(d.value):null})}/><Text size={200}>{t("家族内装备 year 和图标 weight 统一继承此年份。")}</Text></Field>
   </>}

   <details><summary>{t("导入选项与资源依赖")}</summary><div className="asset-fields">   {!!model.source_inventory.attachments?.length&&<Field label={t("attach 导入方式")}><Select value={model.attach_import_mode||'pending'} onChange={e=>{const mode=e.target.value;patchModel({attach_import_mode:mode,import_selected:mode==='whole'&&model.source_inventory.status==='resolved'});}}><option value="pending">{t("请选择处理方式")}</option><option value="whole">{t("导入整个组合（保留全部依赖）")}</option><option value="children">{t("单独导入子模型（在下方选择）")}</option><option value="dependency">{t("仅作依赖（不建立型号）")}</option></Select></Field>}
   {model.attach_import_mode==='children'&&<div className="asset-fields">{[...new Set<string>((model.source_inventory.attachments||[]).map((a:Row)=>a.target))].map(entity=>{const child=state.models.find(m=>!m.deleted&&m.source_entity===entity);return <div key={entity}><Checkbox label={entity} checked={!!child?.import_selected} disabled={!child||child.source_inventory.status!=='resolved'} onChange={(_,d)=>{const next=clone(draft);const target=next.state.models.find(m=>m.source_entity===entity)!;target.import_selected=!!d.checked;target.attach_import_mode=d.checked?'whole':'dependency';setDraft(next);}}/>{child&&<Button appearance="subtle" onClick={()=>openEditor(child.model_uid)}>{t("编辑此子模型")}</Button>}</div>;})}</div>}
   <Field label={t("替换网格声明 pdxmesh")}><Input value={model.source_mesh_override||''} onChange={(_,d)=>patchModel({source_mesh_override:d.value.trim()})} placeholder={t("留空沿用来源；换贴图可选用已有材质声明名")}/></Field>
   <Field label={t("完整复用已有型号外观")}><Select value={model.reuse_model_uid||''} onChange={e=>patchModel({reuse_model_uid:e.target.value})}><option value="">{t("沿用来源资源")}</option>{[...main.state.models,...state.models].filter(m=>m.model_uid!==model.model_uid&&!m.deleted&&m.source_recipe).map(m=><option key={m.model_uid} value={m.model_uid}>{m.name_en}</option>)}</Select></Field>
</div></details>
   {model.source_inventory.entry_confirmation&&<Text size={200}>{model.source_inventory.entry_confirmation.evidence}</Text>}
   <details><summary>{t("原始入口与依赖用途")}</summary><code>{model.source_entity}</code>{model.source_inventory.memberships.map((m:Row,i:number)=><p key={i}>{m.country} / <code>{m.equipment}</code> · {m.file}:{m.line}</p>)}{model.source_inventory.used_by.map((u:Row,i:number)=><p key={i}><code>{u.source}</code><br/>{u.kind==='clone'?t("继承父级"):t("挂件")}：{u.slot||'—'}{" "}{t("· 挂点")}{" "}<code>{u.node||'—'}</code></p>)}</details>
   <details><summary>{t("提取文件（")}{model.source_inventory.physical_files.length}）</summary>{model.source_inventory.physical_files.map((f:Row)=><p key={f.path}><code>{f.relative}</code></p>)}</details>
   <Text size={200}>UUID · {model.model_uid}</Text>
  </div><div className="editor-foot"><Button icon={<Delete24Regular/>} disabled={!!busy} onClick={()=>setDeleteTarget({model:model.model_uid,name:model.name_zh||model.name_en})}>{t("删除型号")}</Button><Button disabled={!!busy} onClick={cancelEdit}>{t("取消")}</Button><Button icon={<Save24Regular/>} disabled={!!busy} appearance="primary" onClick={()=>void run('保存预备区',async()=>{await persist();setNotice('预备区已保存');})}>{t("保存")}</Button></div></aside></div>,editorHost)}
 </>;
}
