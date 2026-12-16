import ModelTechnology from './TechnologyLinks';
import {WorkshopMedia,WorkshopSettings,workshopValue} from './WorkshopSettings';
import {hostRoutes} from './hostCatalog';
import {ModPicker} from './ModPicker';
import {localizeMessage, t, uiLanguage} from './i18n';
import {variantNames} from './variantNames';
import Preparation from './Preparation';
import FieldHelp from './FieldHelp';
import PathField from './PathField';
import DeleteScope from './DeleteScope';
import ListPanel from './ListPanel';
import {useNoticeState} from './Notices';
import CountryManager from './CountryManager';
import CodeName from './CodeName';
import {DisclosureSettings} from './DisclosureSettings';
import {CountryLanguageContext,CountryLanguageSettings} from './CountryLanguage';
import InterfaceLanguageSettings from './InterfaceLanguageSettings';
import AssetWorkspace from './AssetWorkspace';
import {useContext} from 'react';
import {ColorSettings} from './theme';
import ClassificationOrder from './OrderSettings';
import {modelPositionResolver,viewRows,type ModelView} from './modelPosition';
import PositionLinkPanel from './PositionLinkPanel';
import RealitySettings from './RealitySettings';
import PositionCreatePanel from './PositionCreatePanel';
import {majorsFor,middleFor} from './catalog';
import { countryInfo,countryLabel } from './countries';
import RouteLibrary from './RouteLibrary';
import ModelImportDialog from './ModelImportDialog';
import {GameNameSettings,ModelImportSettings} from './ModelImportSettings';
import HostAdaptation from './HostAdaptation';
import IconImportDialog from './IconImportDialog';
import AssetPreview from './AssetPreview';
import { authorFamily, slug } from './authoring';
import FamilyRoutes from './FamilyRoutes';
import { middle, smallTypes } from './classification';
import ModelHierarchy, { branchOf } from './ModelHierarchy';
import ProjectNavigation from './ProjectNavigation';
import { useEffect, useMemo, useRef, useState } from 'react';
import Select from './SearchSelect';
import {
  Badge, Button, Checkbox, Field, Input, Spinner, Text, Textarea,
  Dialog, DialogSurface, DialogBody, DialogTitle, DialogContent, DialogActions,
  Toolbar, ToolbarButton, Tooltip,
} from '@fluentui/react-components';
import {
  Add24Regular, ArrowDownload24Regular, ArrowUpload24Regular, ArrowUndo24Regular,
  Box24Regular, ChevronLeft24Regular, ChevronRight24Regular, Delete24Regular,
  Dismiss24Regular, Edit24Regular, Filter24Regular, FolderOpen24Regular,
  Navigation24Regular, Play24Regular, Save24Regular, Search24Regular,
  Settings24Regular, ShieldCheckmark24Regular,
} from '@fluentui/react-icons';
import { bridge, clone, openProject, type Row, type Snapshot, type State, uid, upload } from './api';

type Page = 'models' | 'preparation' | 'library' | 'ordering' | 'reality' | 'build' | 'settings' | 'assets';
type Editor = { kind: 'model' | 'family' | 'source' | 'route' | 'appearance' | 'settings'; row: Row; fresh?: boolean };
const classes: Record<string, string> = { T: '坦克', A: '固定翼', S: '海军', V: '车辆', I: '步兵', H: '直升机' };
const subranges: Record<string, string[]> = {
  T: ['light', 'medium', 'heavy', 'modern', 'amphibious'], A: ['carrier', 'light', 'medium', 'heavy', 'transport'],
  S: ['submarine', 'destroyer', 'cruiser', 'battleship', 'carrier'], V: ['apc', 'ifv', 'motorized', 'recon'],
  I: ['infantry', 'special', 'marine'], H: ['attack', 'transport', 'recon'],
};

function short(value: string) { return value?.slice(0, 8) || '—'; }
function fileName(path: string) { return path?.split(/[\\/]/).pop() || ''; }

import {RegistrationTree} from './RegistrationTree';
function RegistrationRecord({row}:{row:Row}){
 const fields=['国家','科技年','类别','定位','现实定位','定位依据','名称依据','资产组','署名表行','署名表原名','关联方式','原编号','原文差异','具体装备','母型','视觉等级','weight','科技','隐藏科技','实际解锁项','sprite','最终源','模型实体','新别名','模型源文件','中文卡名','本地化键','设计器图标','图标依据','原图标键','原图标出处','原底盘图标来源','weight图标池','icons_weight','原生产专属图标','原科技图标候选','原登记或文件及行号','UTT原登记位置','原登记数','范围','原装备','示例'];
 return <details>
 <summary>{t('历史登记字段')} · {t(row.类别)}</summary>
 <div style={{marginTop:8,fontSize:12,lineHeight:1.55,overflowWrap:'anywhere',userSelect:'text',maxHeight:210,overflowY:'auto'}}>
 {fields.filter(key=>row[key]?.length||typeof row[key]==='number').map(key=><div key={key} style={{paddingBottom:4}}><strong>{t(key)}　</strong>{Array.isArray(row[key])?row[key].join(' / '):String(row[key]).split(' · ').map(part=>localizeMessage(part)).join(' · ')}</div>)}
 </div></details>
}
export default function App({ mode, onMode }: { mode: string; onMode: (value: string) => void }) {
  const {language}=useContext(CountryLanguageContext);
  const [snap, setSnap] = useState<Snapshot | null>(null);
  const middle=middleFor(snap?.state.project),classes=majorsFor(snap?.state.project);
  const [page, setPage] = useState<Page>('models');
  const [preparedState,setPreparedState]=useState<State|null>(null);
  const [creatingPosition,setCreatingPosition]=useState(false);
  const [creatingLink,setCreatingLink]=useState(false);
  const [navFilter,setNavFilter]=useState('all');
  const [physicalOpen,setPhysicalOpen]=useState(false);
  const [iconOpen,setIconOpen]=useState(false);
  const [previewResource,setPreviewResource]=useState<string>();
  const [leftOpen, setLeftOpen] = useState(true);
  const [editor, setEditor] = useState<Editor | null>(null);
  const [busy, setBusy] = useState('');
  const [error,setError]=useNoticeState('error');
  const [notice,setNotice]=useNoticeState('success');
  const [search, setSearch] = useState('');
  const [country, setCountry] = useState('all');
  const [major, setMajor] = useState('all');
  const [branch, setBranch] = useState('all');
  const [selected, setSelected] = useState<string | null>(null);
  const [overwriteStage,setOverwriteStage]=useState<Row|null>(null);
  const [stage, setStage] = useState<Row | null>(null);
  const [importPreview, setImportPreview] = useState<Row | null>(null);
  const [pendingSave, setPendingSave] = useState<{ state: State; changes: Row[] } | null>(null);
  const [beforeFamily, setBeforeFamily] = useState('');
  const fileRef = useRef<HTMLInputElement>(null);
  const projectRef = useRef<HTMLInputElement>(null);
  useEffect(() => { setPendingSave(null); }, [editor?.row]);

  async function run<T>(label: string, task: () => Promise<T>): Promise<T | undefined> {
    setBusy(label); setError(''); setNotice('');
    try { return await task(); }
    catch (e) { setError(e instanceof Error ? e.message : String(e)); }
    finally { setBusy(''); }
  }
  function exportReport(kind:'classification'|'routes'){
    return run(t('正在导出 XLSX'),async()=>{
      const result=await bridge<{path:string}>('export',{kind,language:uiLanguage()});
      setNotice(t('报表已导出到 {0}',result.path));
    });
  }
  async function refresh() {
    try { setSnap(await bridge<Snapshot>('load')); }
    catch (error) {
      if (error instanceof Error && error.message.includes('项目不存在')) { setSnap(null); return; }
      throw error;
    }
  }
  useEffect(() => { void run('读取项目', refresh); }, []);

  const state = snap?.state;
  const [publishName,setPublishName]=useState('');
  const [publishPath,setPublishPath]=useState('');
  const [publishVersion,setPublishVersion]=useState('1.0.1');
  const [useParent,setUseParent]=useState(false);
  const targetFolder=(title:string,version:string)=>title.trim().replace(/[<>:"/\\|?*\x00-\x1f]/g,'-').replace(/[. ]+$/,'')+' v'+version.trim();
  const versionFor=(project?:Row)=>project?.publish_version||(project?.utt_assignment_version===2?'1.2.2':'1.0.1');
  const selectParent=(value:string)=>{setUseParent(true);setPublishPath(value)};
  const [workshop,setWorkshop]=useState(()=>workshopValue(state?.project));
  useEffect(()=>{setWorkshop(workshopValue(state?.project));setPublishName(state?.project.mod_name||state?.project.name||'');setPublishPath(state?.project.output_parent||state?.project.output_dir||'');setUseParent(!!state?.project.output_parent);setPublishVersion(versionFor(state?.project));},[state?.project.project_uid,state?.project.revision]);
  const publishDirty=!!state&&(JSON.stringify(workshop)!==JSON.stringify(workshopValue(state.project))||publishName!==(state.project.mod_name||state.project.name||'')||useParent!==!!state.project.output_parent||publishVersion!==versionFor(state.project)||publishPath!==(state.project.output_parent||state.project.output_dir||''));
  const [launcherStatus,setLauncherStatus]=useState<Row|null>(null);
  useEffect(()=>{
    if(page!=='build'||!state)return;
    let active=true;setLauncherStatus(null);
    bridge<Row>('launcher_status',{revision:state.project.revision}).then(r=>{if(active)setLauncherStatus(r);}).catch(e=>{if(active)setLauncherStatus({published:false,installed:false,reason:String(e)});});
    return()=>{active=false;};
  },[page,state?.project.project_uid,state?.project.revision,stage,busy]);
  async function manageLauncher(action:'launcher_install'|'launcher_uninstall'){
    if(!state)return;
    await run(action==='launcher_install'?'安装到启动器':'从启动器卸载',async()=>{
      const result=await bridge<Row>(action,{revision:state.project.revision});
      setNotice(result.message);
      setLauncherStatus(await bridge<Row>('launcher_status',{revision:state.project.revision}));
    });
  }

  const [modelView,setModelView]=useState<ModelView>(()=>localStorage.getItem('catalog-view')==='game'?'game':'reality');
  function changeView(next:ModelView){
    if(next===modelView)return;
    localStorage.setItem('catalog-view',next);
    setModelView(next);setMajor('all');setBranch('all');
  }
  const resolvePosition=useMemo(()=>state?modelPositionResolver(state,modelView):undefined,[state,modelView]);
  const familyMap = useMemo(() => new Map((state?.families || []).map(r => [r.family_uid, r])), [state]);
  const countryMap = useMemo(() => new Map((state?.countries || []).map(r => [r.country_uid, r])), [state]);
  const routeMap = useMemo(() => new Map((state?.routes || []).map(r => [r.route_uid, r])), [state]);
  const models = useMemo(() => (state?.models || []).flatMap(m=>viewRows(m,modelView)).filter(model => {
    const family = familyMap.get(model.family_uid);
    const position=resolvePosition?.(family,model);
    const tag = countryMap.get(family?.country_uid)?.source_tag || 'GEN';
    const record=model.registration_record;
    const series=family?.series_name||'';
    const hay = [series,series.replace(/[ -]/g,''),family?.series_family_label,family?.series_family_label?.replace(/[ -]/g,''),position?.label,position?.middleLabel,family?.name_zh,family?.name_en,model.technical_stem,record?.原编号,record?.现实定位,record?.署名表原名,record?.资产组,record?.关联方式,record?.名称依据,record?.科技年,record?.定位,record?.具体装备,record?.母型,record?.科技,record?.新别名,record?.类别,record?.视觉等级,record?.sprite,record?.原装备,record?.模型实体,record?.模型源文件,record?.设计器图标,record?.范围,model.name_zh, model.name_en, snap?.numbers[model.model_uid], search.trim().length>=8?model.model_uid:undefined, tag, model.source_entity].join(' ').toLowerCase();
    return !model.deleted && !family?.deleted && (country === 'all' || tag === country) && (major === 'all' || position?.major_class === major) && (branch === 'all' || (branch==='X'?!model.route_uid&&!model.reality_role&&!familyMap.get(model.family_uid)?.reality_role:position?.major_class === branch)) && (hay.includes(search.toLowerCase()) || (!!search.trim() && hay.replace(/[‐‑‒–—−-]/g,'').includes(search.toLowerCase().replace(/[‐‑‒–—−-]/g,''))));
  }).sort((a, b) => (snap?.numbers[a.model_uid] || '').localeCompare(snap?.numbers[b.model_uid] || '')), [state, snap, familyMap, countryMap, country, major, branch, search, modelView,resolvePosition]);
  const selectedModel = state?.models.find(m => m.model_uid === selected);
  const importModel = page==='models'&&editor?.kind==='model'&&state?.models.some(m=>m.model_uid===editor.row.model_uid)?{...editor.row,game_tag:editor.row._game_tag||countryMap.get(familyMap.get(editor.row.family_uid)?.country_uid)?.game_tag||countryMap.get(familyMap.get(editor.row.family_uid)?.country_uid)?.source_tag,archetype:state.routes.find(r=>r.route_uid===editor.row.route_uid)?.archetype,first_service_year:familyMap.get(editor.row.family_uid)?.first_service_year}:undefined;

  async function createProject() {
    await run('新建项目', async () => {
      const result = await bridge<Snapshot>('init', { name: '新项目' });
      setSnap(result); setNotice('项目已创建');
    });
  }
  async function openFile(file: File) {
    await run('打开项目副本', async () => {
      const result = await openProject(file);
      setSnap(result); setPage('models'); setEditor(null); setStage(null);
      setNotice('已打开独立项目副本，原文件未修改');
    });
  }
  async function save(next: State, label: string) {
    const result = await bridge<Snapshot>('save', { state: next, revision: state!.project.revision, label });
    setSnap(result); setEditor(null); setSelected(null); setStage(null); setNotice('已保存');
    return result;
  }
  async function saveEditor() {
    if (!state || !editor) return;
    await run('保存修改', async () => {
      const finish=async(payload:State)=>{const result=await save(payload,`web_${editor.kind}`);if(editor.kind==='family'&&editor.fresh){const base=result.state.models.find(m=>m.family_uid===editor.row.family_uid&&m.is_base&&!m.deleted);if(base){setSelected(base.model_uid);setEditor({kind:'model',row:clone(base)});setNotice('基础型号与家族已建立，可继续编辑单位和导入模型');}}};
      const next = clone(state);
      if(editor.kind==='model'||editor.kind==='family'){
        const realityRole=editor.row.reality_role||(editor.kind==='model'?next.families.find(f=>f.family_uid===editor.row.family_uid)?.reality_role:'');
        if(realityRole){
          const matches=hostRoutes(next).filter(r=>(r.reality_roles||[r.reality_role]).includes(realityRole));
          if(!matches.length)throw new Error('现实定位必须先关联游戏定位');
          if(editor.row.route_uid&&!matches.some(r=>r.route_uid===editor.row.route_uid))throw new Error('所选游戏定位与现实定位未建立链路');
        }
      }
      if (editor.kind === 'settings') {if('output_parent' in editor.row&&!editor.row.output_parent.trim())throw new Error('请选择 Mod 输出目录');Object.assign(next.project, editor.row);if(next.project.output_parent)next.project.publish_version=versionFor(next.project);}
      if (editor.kind === 'model') {
        const model = { ...editor.row };
        if(!model.is_base){
          const family=next.families.find(f=>f.family_uid===model.family_uid)!;
          const base=next.models.find(m=>m.family_uid===model.family_uid&&m.is_base&&!m.deleted)||family;
          if(!model.independent_variant_name&&!model.variant_suffix?.trim())throw new Error('请输入改型后缀');
          Object.assign(model,variantNames(model,base));
        }
        if(!model.symbol_slug)model.symbol_slug=slug(model.name_en);

        const gameTag = String(model._game_tag || '').trim().toUpperCase();
        delete model._game_tag;
        const index = next.models.findIndex(r => r.model_uid === model.model_uid);
        if (index >= 0) next.models[index] = model;
        else next.models.push(model);
        if (gameTag) {
          const binding = next.deployments.find(r => r.model_uid === model.model_uid);
          if (binding) binding.game_tag = gameTag;
          else next.deployments.push({ binding_uid: uid(), model_uid: model.model_uid, game_tag: gameTag, enabled: true });
        }
      }
      if(editor.kind==='family')authorFamily(next,editor.row,!!editor.fresh);
      for (const kind of ['source', 'route', 'appearance'] as const) {
        if (editor.kind !== kind) continue;
        const collection = `${kind}s` as 'families' | 'sources' | 'routes' | 'appearances';
        const key = `${kind}_uid`;
        const index = next[collection].findIndex(r => r[key] === editor.row[key]);
        if (index >= 0) next[collection][index] = editor.row;
        else next[collection].push(editor.row);
      }
      if (pendingSave) { await finish(pendingSave.state); setPendingSave(null); return; }
      const preview = await bridge<Row>('preview', { state: next, revision: state.project.revision });
      const promotingBase=editor.kind==='model'&&editor.row.is_base&&!state.models.find(m=>m.model_uid===editor.row.model_uid)?.is_base;
      if (preview.changes?.length&&!promotingBase) { setPendingSave({ state: next, changes: preview.changes }); return; }
      await finish(next);
    });
  }
  async function action(name: string, args: Row = {}) {
    if (!state) return;
    await run(name, async () => {
      const result = await bridge<Snapshot>(name, { revision: state.project.revision, ...args });
      if (name !== 'discard_stage') setSnap(result);
      setStage(null); setEditor(null); setNotice(name === 'rollback' ? '已回退上一版' : '操作已完成');
    });
  }
  function publishStage(confirmed: boolean) {
    if (!stage || busy || publishDirty) return;
    if (stage.overwrite_hash && !confirmed) { setOverwriteStage(stage); return; }
    setOverwriteStage(null);
    void action('publish', { stage:stage.stage, manifest_hash:stage.manifest_hash,
      overwrite_hash:confirmed ? stage.overwrite_hash : null });
  }
  const packageMode=state?.project.model_import?.package_mode||'patch';
  async function selectPackageMode(mode:'patch'|'standalone'){
    if(!state?.project.model_import||mode===packageMode||busy||publishDirty||stage)return;
    await run('保存输出方式',async()=>{
      const next=clone(state);
      next.project.model_import.package_mode=mode;
      await save(next,'保存输出方式');
      setNotice(t(mode==='patch'?'已选择补丁版':'已选择独立版'));
    });
  }
  async function build() {
    if (!state) return;
    await run('暂存生成', async () => {
      const result = await bridge<Row>('build', { revision: state.project.revision, package_mode:state.project.model_import?packageMode:undefined });
      setStage(result); setPage('build'); setNotice('暂存生成完成，请核对差异后发布');
    });
  }
  async function importFile(file: File) {
    if (!state) return;
    await run('预览导入', async () => {
      const path = await upload(file);
      const result = await bridge<Row>('import_preview', { path, revision: state.project.revision });
      setImportPreview({ ...result, path, filename: file.name }); setPage('build');
    });
  }
  async function commitImport() {
    if (!state || !importPreview) return;
    await run('提交导入', async () => {
      const result = await bridge<Snapshot>('import', { path: importPreview.path, sha256: importPreview.sha256, revision: state.project.revision });
      setSnap(result); setImportPreview(null); setNotice('表格已导入');
    });
  }
  async function previewReorder() {
    if (!state || !editor || editor.kind !== 'family') return;
    await run('预览家族排序', async () => {
      const result = await bridge<Row>('reorder_preview', { uid: editor.row.family_uid, before: beforeFamily || null, revision: state.project.revision });
      setPendingSave({ state: result.state, changes: result.changes });
      setNotice('已生成家族排序预览，确认后保存');
    });
  }
  function updateEditor(field: string, value: unknown) { setPendingSave(null); setEditor(current => current && ({ ...current, row: { ...current.row, [field]: value } })); }
  function newModel(family: Row) {
    if (!state) return;
    const siblings = state.models.filter(m=>m.family_uid===family.family_uid);
    const template = siblings.find(m=>!m.deleted) || siblings[0] || {};
    setEditor({ kind:'model', fresh:true, row:{ ...clone(template), tech_choices:{}, original_registrations:[], linked_names:{}, independent_variant_name:false, model_uid:uid(), family_uid:family.family_uid, name_en:'', name_zh:'', variant_suffix:'', symbol_slug:'', enabled:false, deleted:false, numbering_member:true, is_base:false, _game_tag:countryMap.get(family.country_uid)?.game_tag || '' } });
  }
  async function deleteFamily(family: Row) {
    if (!state) return;
    await run('删除家族', async()=>{
      const next=clone(state);
      next.families.find(f=>f.family_uid===family.family_uid)!.deleted=true;
      next.models.filter(m=>m.family_uid===family.family_uid).forEach(m=>{m.deleted=true;m.enabled=false;});
      await save(next,'soft_delete_family');
    });
  }
  function editModel(model: Row) { setEditor({ kind: 'model', row: { ...clone(model), _game_tag: state?.deployments.find(r => r.model_uid === model.model_uid)?.game_tag || '' } }); }
  function newFamily() {
    if (!state) return;
    if(!middle[branch==='all'?'T':branch]?.length){setNotice('请先在游戏定位与链路中添加该装备类别的装备系列');return;}
    setEditor({ kind: 'family', fresh: true, row: { family_uid: uid(), country_uid: state.countries.find(r => r.source_tag === (country === 'all' ? 'USA' : country))?.country_uid || state.countries[0]?.country_uid, major_class: branch !== 'all' ? branch : 'T', subrange: middle[branch !== 'all' ? branch : 'T']?.[0]?.[0] || '', name_en: '', name_zh: '', sort_mode: 'auto', numbering_member: true } });
  }

  return <div className="shell">
    <div className="window-titlebar"><Button appearance="subtle" icon={<Navigation24Regular />} aria-label={leftOpen ? t("隐藏侧边栏") : t("显示侧边栏")} aria-expanded={leftOpen} onClick={() => setLeftOpen(!leftOpen)} /><span>HIO4-Model Studio 4.4</span></div>
    {stage && overwriteStage===stage && <Dialog open modalType="alert" onOpenChange={(_,d)=>{if(!d.open)setOverwriteStage(null);}}>
      <DialogSurface><DialogBody>
        <DialogTitle>{t('确认覆盖现有 Mod？')}</DialogTitle>
        <DialogContent>
          <p>{t('发布将替换以下目录中的现有版本。')}</p>
          <strong style={{overflowWrap:'anywhere'}}>{stage.target}</strong>
          <p>{t('新增文件')} {stage.diff.added.length} · {t('修改文件')} {stage.diff.changed.length} · {t('移除文件')} {stage.diff.removed.length}</p>
          <p>{t('当前版本将备份到同级 .previous 目录。更早的备份会加上时间戳保留。取消后可继续核对暂存内容。')}</p>
        </DialogContent>
        <DialogActions>
          <Button autoFocus onClick={()=>setOverwriteStage(null)}>{t('取消')}</Button>
          <Button appearance="primary" disabled={!!busy||publishDirty} onClick={()=>publishStage(true)}>{t('备份并覆盖')}</Button>
        </DialogActions>
      </DialogBody></DialogSurface>
    </Dialog>}
    {state&&<ModelImportDialog snapshot={snap!} model={importModel} open={physicalOpen} onClose={()=>setPhysicalOpen(false)} revision={state.project.revision} onImported={(snapshot,report)=>{setPendingSave(null);setStage(null);setSnap(snapshot);setNotice(`已导入 ${report.files} 个模型文件。${report.warnings.join(' ')}`);if(editor?.kind==='model'){const saved=snapshot.state.models.find(m=>m.model_uid===editor.row.model_uid);if(saved)setEditor({...editor,row:{...saved,_game_tag:editor.row._game_tag}});}}}/>}
    {state&&<IconImportDialog snapshot={snap!} model={importModel} open={iconOpen} onClose={()=>setIconOpen(false)} revision={state.project.revision} onImported={(snapshot,report)=>{setStage(null);setSnap(snapshot);setNotice(`已导入装备图标。${report.warnings.join(' ')}`);}}/>}    <input ref={projectRef} type="file" accept=".sqlite,.db" hidden onChange={e => { const f = e.target.files?.[0]; if (f) void openFile(f); e.target.value = ''; }} />


    <div className="body">
      <ProjectNavigation modelView={modelView} flags={snap?.country_flags} open={leftOpen} onToggle={()=>setLeftOpen(!leftOpen)} page={page} onPage={p=>{setPage(p);setNavFilter('all');setEditor(null);setCreatingPosition(false);setCreatingLink(false);}} contextFilter={navFilter} onContextFilter={value=>{setNavFilter(value);setCreatingPosition(false);setCreatingLink(false);}} state={page==='preparation'?(preparedState||state):state} country={country} branch={branch} onFilter={(c,b)=>{setCountry(c);setBranch(b);setMajor('all');}} />

      <main className={`main ${(page === 'models'||page === 'preparation') && state ? 'models-page' : ''} ${state&&(page==='library'||page==='reality'||(page==='ordering'&&navFilter==='countries'))?'catalog-page':''}`}>
        
        
        {page === 'assets' ? <AssetWorkspace gameRoot={state?.project.game_root}/> : !state ? (page === 'settings' ? <section><div className="pagehead"><Text size={700} weight="semibold">{t("设置")}</Text></div><div className="card"><InterfaceLanguageSettings/></div></section> : <section className="welcome"><div className="welcome-icon"><Box24Regular /></div><Text size={700} weight="semibold">{t("开始管理模型项目")}</Text><p>{t("新建空白项目，或复制已验证的海陆空样例作为独立工作副本。")}</p><div className="actions"><Button appearance="primary" icon={<Add24Regular />} disabled={!!busy} onClick={() => createProject()}>{t("新建项目")}</Button><Button icon={<FolderOpen24Regular />} disabled={!!busy} onClick={() => projectRef.current?.click()}>{t("打开 SQLite 副本")}</Button></div></section>) : <>
          {page === 'models' && <>
            <div className="pagehead"><div><div className="management-heading"><Text size={700} weight="semibold">{t("模型管理")}</Text><span className="country-context"><img className="country-flag" src={countryInfo(country,state.project).image} alt={countryInfo(country,state.project).zh}/> {country==='all'?<CodeName code="ALL" name={countryInfo(country,state.project)[language]}/>:<CodeName code={country} name={countryInfo(country,state.project)[language]}/>}</span>{country!=='all'&&<DeleteScope label={t("移除当前国家")} state={state} scope={{kind:'country',id:state.countries.find(c=>c.source_tag===country)?.country_uid}} onSave={async next=>{await save(next,'移除模型国家');setCountry('all');setBranch('all');}}/>}</div><p>{state.project.utt_assignment_version===2?t('UTT 分类项目 · 等级为导入快照。可按国家、年份、型号或旧编号搜索。表格导出位于「构建与发布」。'):state.project.registration_review==='UTT 1.1'?t('UTT 1.1 复核 · 等级和权重来自补丁快照。编辑保存在本项目，海军仅供复核。'):t("按来源、类别和家族浏览。点击具体型号在右侧编辑。")}</p></div><div className="actions"><ModPicker state={state} save={async next=>{await save(next,'选择 Mod');}}/><Button onClick={()=>{setEditor(null);setPage('preparation');}}>{t("识别模型 Mod")}</Button><Button icon={<Add24Regular />} onClick={newFamily}>{t("添加基础型号")}</Button></div></div>
            <AssetPreview state={state} model={selectedModel} label={selectedModel?snap?.model_labels?.[selectedModel.model_uid]:undefined}/>
            <ListPanel header={<div className="toolbar-row"><Input contentBefore={<Search24Regular />} placeholder={state.project.registration_review?t('搜索年份、定位、型号、实体或视觉等级'):t("搜索名称、编号、UUID、Entity")} value={search} onChange={(_, d) => setSearch(d.value)} className="search" />
             <div className="catalog-view" role="group" aria-label={t('分类视图')}>
              {(['reality','game'] as const).map(mode=><Button size="small" key={mode} data-view={mode}
               appearance={modelView===mode?'primary':'subtle'} aria-pressed={modelView===mode}
               onClick={()=>changeView(mode)}>{mode==='reality'?t('现实定位'):t('游戏定位')}</Button>)}
             </div>
             <Text size={200}>{new Set(models.map(m=>m.model_uid)).size}{" "}{t("个单位")}</Text></div>}>
            <ModelHierarchy view={modelView} key={`${modelView}/${country}/${branch}`} snap={snap!} models={models} selected={selected} onSelect={setSelected} onEdit={row=>editModel(state.models.find(m=>m.model_uid===row.model_uid)!)} onAdd={newModel} onFamilyEdit={f=>setEditor({kind:'family',row:clone(f)})} onFamilyDelete={deleteFamily} country={country} major={branch} search={search} /></ListPanel>
          </>}
          {page==='preparation'&&<Preparation main={snap!} onMerged={refresh} onState={setPreparedState} countryFilter={country} majorFilter={branch}/>}
          {page==='reality'&&<RealitySettings key={state.project.model_import?.host_kind} hostControls={<HostAdaptation compact key={state.project.revision} state={state} onSave={async next=>{await save(next,t('保存宿主装备适配'));setNavFilter('all');setCreatingPosition(false);setCreatingLink(false);}}/>} onOpen={()=>setCreatingPosition(false)} creating={creatingPosition||creatingLink} onCreate={()=>{setEditor(null);setCreatingLink(false);setCreatingPosition(true);}} filter={navFilter} state={state} onSave={async next=>{await save(next,'保存现实定位');}}/>}
          {page === 'library' && <>
            <RouteLibrary onOpenMiddle={()=>{setEditor(null);setCreatingLink(false);setCreatingPosition(false);}} key={state.project.model_import?.host_kind} host={<HostAdaptation key={state.project.revision} state={state} onSave={async next=>{await save(next,t('保存宿主装备适配'));setNavFilter('all');setCreatingPosition(false);setCreatingLink(false);}}/>} onSave={async next=>{await save(next,'调整编号区间');}} onAddLink={()=>{setEditor(null);setCreatingPosition(false);setCreatingLink(true);}} state={state} filter={navFilter} onCreate={()=>{setEditor(null);setCreatingLink(false);setCreatingPosition(true);}} onEdit={r=>{setCreatingPosition(false);setCreatingLink(false);setEditor({kind:'route',row:clone(r)});}}/>
          </>}
          {page === 'ordering' && navFilter==='countries'&&<CountryManager state={state} onSave={async next=>{await save(next,'保存国家管理');setCountry('all');setBranch('all');}}/>}
          {page === 'ordering' && navFilter!=='countries'&& <ClassificationOrder state={state} onSave={async next=>{await save(next,'调整全局分类顺序');}}/>}
          {page === 'build' && <>
            <div className="pagehead"><div><Text size={700} weight="semibold">{t("构建与发布")}</Text><p>{t("由 Python 内核完整生成到暂存目录，核对差异后发布到项目输出目录。")}</p></div></div>
            <div className="card studio-reports">
              <div><strong>{t("分类与链路报表")}</strong>
              <p>{t("导出已保存的全部型号，含停用及未分类项。链路表中的登记字段来自导入快照。需要回导时请使用维护数据表。")}</p></div>
              <div className="actions">
                <Button data-report="classification" icon={<ArrowDownload24Regular/>} disabled={!!busy} onClick={()=>void exportReport('classification')}>{t("导出分类表")}</Button>
                <Button data-report="routes" icon={<ArrowDownload24Regular/>} disabled={!!busy} onClick={()=>void exportReport('routes')}>{t("导出链路表")}</Button>
              </div>
            </div>
            <HostAdaptation key={state.project.revision} state={state} onSave={async next=>{await save(next,t('保存宿主装备适配'));}}/>
            <WorkshopMedia value={workshop} onChange={setWorkshop} utt={state.project.utt_assignment_version===2 && state.project.model_import?.host_kind==="utt"}/>
            <div className="card"><strong>{t("发布设置")}</strong><Field label={t("Mod 名称（启动器中显示）")}><Input value={publishName} onChange={(_,d)=>setPublishName(d.value)} disabled={!!busy}/></Field><Field label={t('Mod 版本号')}><Input value={publishVersion} onChange={(_,d)=>{setPublishVersion(d.value.replace(/^v/i,''));if(!useParent){setUseParent(true);setPublishPath(p=>p.replace(/[^\\/]+$/,''))}}}/></Field><PathField directory label={t(useParent?'Mod 输出父目录':'当前输出目录（重新选择后作为父目录）')} value={publishPath} onChange={selectParent}/>{useParent&&<small>{t('生成文件夹')} · {targetFolder(publishName,publishVersion)}</small>}<WorkshopSettings value={workshop} onChange={setWorkshop} modName={publishName} game={state.project.game_root} dirty={publishDirty||!!busy}/><Button disabled={!!busy||!publishDirty||(workshop.cover==='custom'&&!workshop.image.trim())} onClick={()=>void run('保存发布设置',async()=>{if(!publishName.trim())throw new Error('请输入 Mod 名称');if(!publishPath.trim())throw new Error('请选择 Mod 输出目录');if(/["\r\n]/.test(publishName))throw new Error('Mod 名称不能包含引号或换行');const next=clone(state);next.project.workshop=workshop;next.project.mod_name=publishName.trim();next.project.publish_version=publishVersion.trim();if(useParent)next.project.output_parent=publishPath.trim();else next.project.output_dir=publishPath.trim();await save(next,'保存发布设置');})}>{t("保存发布设置")}</Button>{publishDirty&&<p>{t("请先保存设置，再重新暂存生成。已有发布包不会自动移动。")}</p>}</div><div className="card"><div className="cardhead"><strong>{t("当前项目")}</strong><Badge appearance="tint">{t("修订")}{" "}{state.project.revision}</Badge></div><div className="kv"><span>{t("Mod 输出目录")}</span><code>{state.project.output_dir || t("未设置")}</code><span>{t("维护数据表目录")}</span><code>{state.project.maintenance_output_dir || t("项目数据库旁的 exports 文件夹")}</code><span>{t("项目校验")}</span><span>{snap!.errors.length ? t("{0} 项问题", snap!.errors.length) : t("通过")}</span></div>{snap!.errors.length > 0 && <ul className="validation">{snap!.errors.map((x, i) => <li key={i}>{localizeMessage(x)}</li>)}</ul>}<Toolbar><ToolbarButton icon={<ArrowUndo24Regular />} disabled={!!busy} onClick={() => action('undo')}>{t("撤销上次修改")}</ToolbarButton><ToolbarButton icon={<ArrowDownload24Regular />} disabled={!!busy} onClick={() => void run('导出维护数据表', async()=>{const result=await bridge<{path:string}>('export');setNotice(t('维护数据表已导出：')+result.path);})}>{t("导出维护数据表")}</ToolbarButton><ToolbarButton icon={<ArrowUpload24Regular />} onClick={() => fileRef.current?.click()}>{t("导入 XLSX")}</ToolbarButton></Toolbar><input ref={fileRef} type="file" accept=".xlsx" hidden onChange={e => { const f = e.target.files?.[0]; if (f) void importFile(f); e.target.value = ''; }} /></div>
            {importPreview && <div className="card"><div className="cardhead"><strong>{t("导入预览 ·")}{" "}{importPreview.filename}</strong><Button appearance="subtle" icon={<Dismiss24Regular />} onClick={() => setImportPreview(null)} /></div><pre className="report">{JSON.stringify(importPreview.report, null, 2)}</pre><Button appearance="primary" disabled={!!busy} onClick={commitImport}>{t("确认导入")}</Button></div>}
            <div className="card"><div className="cardhead"><strong>{t("生成 Mod")}</strong><Badge appearance="tint" color={stage ? 'success' : 'subtle'}>{stage ? t("待发布") : t("无暂存包")}</Badge></div><p>{t("生成会读取已配置的成功资源链。发布前检查目标目录和文件变化。")}</p><Button onClick={()=>setPhysicalOpen(true)}>{t("导入物理模型")}</Button><Button onClick={()=>setIconOpen(true)}>{t("导入装备图标")}</Button>{!state.project.model_import&&<Field label={t("统一导入方式")}><Select value={state.project.export_import_mode||'verified'} onChange={e=>{const next=clone(state);next.project.export_import_mode=e.target.value;void run('保存导出设置',async()=>{await save(next,'设置统一导入方式');setStage(null);});}}><option value="verified">{t("沿用已验证链路")}</option><option value="auxiliary">{t("陆空专用装备；海军国家池")}</option><option value="direct_pool">{t("海陆空统一国家池")}</option></Select></Field>}
            <div className="actions spaced" style={{alignItems:'center',flexWrap:'wrap'}}>
              {state.project.model_import&&<div className="host-buttons package-mode" role="group" aria-label={t('输出方式')}>
                <strong>{t('输出方式')}</strong>
                {(['patch','standalone'] as const).map(mode=><Button key={mode} data-package-mode={mode}
                  appearance={packageMode===mode?'primary':'secondary'} aria-pressed={packageMode===mode}
                  disabled={!!busy||publishDirty||!!stage||!!editor} onClick={()=>void selectPackageMode(mode)}>
                  {t(mode==='patch'?'补丁版':'独立版')}
                </Button>)}
              </div>}
              <Button appearance="primary" icon={<Play24Regular />} disabled={!!busy || publishDirty || snap!.errors.length > 0} onClick={build}>{t("暂存生成")}</Button>
            </div>
            {state.project.model_import&&<p className="package-hint" aria-live="polite">
              {t(packageMode==='patch'?'补丁版仅输出改动，保留宿主依赖。':'独立版按标准 Mod 目录合并宿主文件，保留资源相对路径，仅供本地使用。')}
              {publishDirty?t('请先保存发布设置再切换。'):stage?t('请先发布或丢弃暂存包再切换。'):null}
            </p>}
            {stage && <><div className="stage-path">{stage.manifest?.package_mode&&<div><strong>{t('暂存方式')} · {t(stage.manifest.package_mode==='patch'?'补丁版':'独立版')}</strong>{stage.manifest.host_mod_dependencies?.length>0&&<div>{t('所需 Mod')} · {stage.manifest.host_mod_dependencies.join('、')}</div>}</div>}{t("暂存：")}<code>{stage.stage}</code><br />{t("目标：")}<code>{stage.target}</code>{stage.manifest?.files?.["mapping/visual_check.json"]&&<div>{t("模型定义一致性校验通过")} · mapping/visual_check.json</div>}</div><div className="diffs"><Badge color="success">{t("新增")}{" "}{stage.diff.added.length}</Badge><Badge color="warning">{t("修改")}{" "}{stage.diff.changed.length}</Badge><Badge color="danger">{t("移除")}{" "}{stage.diff.removed.length}</Badge></div><details><summary>{t("查看文件和编号差异")}</summary><pre className="report">{JSON.stringify({ diff: stage.diff, number_changes: stage.number_changes }, null, 2)}</pre></details><div className="actions spaced"><Button appearance="primary" disabled={!!busy||publishDirty} onClick={() => publishStage(false)}>{t("发布此版本")}</Button><Button disabled={!!busy} onClick={() => action('discard_stage', { stage: stage.stage })}>{t("丢弃暂存")}</Button></div></>}</div>
            <div className="card"><div className="cardhead"><strong>{t("启动器安装")}</strong><Badge>{launcherStatus?.installed?t("已注册"):t("未注册")}</Badge></div><p>{t("操作当前输出目录的已发布版本；卸载只移除启动器注册，保留 Mod 文件和项目数据。输出目录中的 install.cmd 和 uninstall.cmd 仍可使用。")}</p>{launcherStatus?.reason&&<p>{localizeMessage(launcherStatus.reason)}</p>}{launcherStatus?.conflict&&<p className="validation">{t("注册文件属于其他项目，无法覆盖。")}</p>}<div className="actions spaced"><Button appearance="primary" disabled={!!busy||publishDirty||!launcherStatus?.published||!!launcherStatus?.conflict} onClick={()=>void manageLauncher('launcher_install')}>{t("安装到启动器")}</Button><Button disabled={!!busy||publishDirty||!launcherStatus?.installed} onClick={()=>void manageLauncher('launcher_uninstall')}>{t("从启动器卸载")}</Button></div></div><div className="card"><div className="cardhead"><strong>{t("生成历史")}</strong><Button disabled={!!busy} onClick={() => action('rollback')}>{t("回退上一版")}</Button></div>{snap!.builds.length ? snap!.builds.map(r => <div className="history" key={r.build_uid}><span>{short(r.build_uid)}{" "}{t("· 修订")}{" "}{r.revision}</span><span>{r.created_at}</span></div>) : <p>{t("尚无发布记录。")}</p>}</div>
          </>}
          {page === 'settings' && <>
            <div className="pagehead"><div><Text size={700} weight="semibold">{t("设置")}</Text><p>{t("外观偏好独立保存在本机。项目配置由 Python 内核按修订保存。")}</p></div></div>
            <div className="card"><div className="cardhead"><strong>{t("外观")}</strong></div><Field label={t("颜色模式")}><Select value={mode} onChange={e => onMode(e.target.value)}><option value="system">{t("跟随系统")}</option><option value="light">{t("浅色")}</option><option value="dark">{t("深色")}</option></Select></Field></div>
            {state.project.utt_assignment_version===2&&state.project.model_import?.host_kind==='utt'&&<div className="card">
              <div className="cardhead"><strong>{t("UTT 图标匹配")}</strong>
                <Button disabled={!!busy||!!editor} onClick={()=>void run(t("匹配 UTT 图标"),async()=>{
                  const result=await bridge<{project:Snapshot;added:number}>('match_utt_icons',{revision:state.project.revision});
                  setSnap(result.project);setStage(null);setNotice(t('新增图标绑定')+' · '+result.added);
                })}>{t("补齐缺失图标")}</Button></div>
              <small>{t("读取原科技、各年代底盘和设计器图标池。保留现有绑定，自动保存新增匹配。")}</small>
            </div>}
            <GameNameSettings key={state.project.revision} value={state.project.model_import} disabled={!!busy||!!editor} onSave={options=>void run('保存局内名称',()=>save({...state,project:{...state.project,model_import:options}},'game_name_settings'))}/>
            <div className="card"><InterfaceLanguageSettings/></div><div className="card"><CountryLanguageSettings/></div><DisclosureSettings/><ColorSettings/><div className="card"><div className="cardhead"><strong>{t("项目配置")}</strong><Button icon={<Edit24Regular />} onClick={() => setEditor({ kind: 'settings', row: clone(state.project) })}>{t("编辑")}</Button></div><div className="kv"><span>{t("项目名称")}</span><strong>{state.project.name}</strong><span>{t("游戏目录")}</span><code>{state.project.game_root || t("未设置")}</code><span>{t("Mod 输出目录")}</span><code>{state.project.output_dir || t("未设置")}</code><span>{t("维护数据表目录")}</span><code>{state.project.maintenance_output_dir || t("项目数据库旁的 exports 文件夹")}</code><span>{t("文件前缀")}</span><code>{state.project.file_prefix}</code><span>{t("符号前缀")}</span><code>{state.project.symbol_prefix}</code></div><div className="actions spaced"><Button icon={<Add24Regular />} disabled={!!busy} onClick={() => createProject()}>{t("新建项目")}</Button><Button icon={<FolderOpen24Regular />} disabled={!!busy} onClick={() => projectRef.current?.click()}>{t("打开 SQLite 副本")}</Button></div></div>
            <div className="card"><div className="cardhead"><strong>{t("数据概览")}</strong></div><div className="stats"><div><strong>{state.models.length}</strong><span>{t("模型条目")}</span></div><div><strong>{state.families.length}</strong><span>{t("家族")}</span></div><div><strong>{state.routes.length}</strong><span>{t("路线模板")}</span></div><div><strong>{state.sources.length}</strong><span>{t("资源来源")}</span></div></div><p className="muted">{t("来源和路线使用现有内核记录。新增适配器、通用资源解析等规范目标尚未实现。")}</p></div>
          </>}
        </>}
      </main>

      {page==='preparation'&&<div id="preparation-editor-host"/>}
      {page==='ordering'&&<div id="ordering-editor-host"/>}
      {(page==='library'||page==='reality')&&<div id="position-editor-host"/>}
      {editor?.kind==='route'&&state&&<PositionLinkPanel defaults={snap?.chassis_preview} key={editor.row.route_uid} state={state} initial={editor.row} onSave={async next=>{await save(next,'编辑链路');}} onClose={()=>setEditor(null)}/>}
      {creatingLink&&state&&(page==='reality'||page==='library')&&<PositionLinkPanel defaults={snap?.chassis_preview} key={page} state={state} onSave={async next=>{await save(next,'保存链路');}} onClose={()=>setCreatingLink(false)}/>}
      {creatingPosition&&state&&(page==='reality'||page==='library')&&<PositionCreatePanel key={`${page}/${navFilter}`} state={state} mode={page==='reality'?'reality':'game'} filter={navFilter} onSave={async next=>{await save(next,'新增定位');}} onClose={()=>setCreatingPosition(false)}/>}
      <div className={`editor-shell ${editor && editor.kind!=='route' ? 'is-open' : 'is-closed'}`}>{editor && editor.kind!=='route' && state && <aside className="editor"><div className="editor-head"><div><strong>{editor.kind === 'settings' ? t("编辑项目设置") : `${t(editor.fresh ? "添加{0}" : "编辑{0}", { model: t("单位"), family: editor.fresh ? t("基础型号") : t("家族"), source: t("来源"), route: t("路线"), appearance: t("外观") }[editor.kind])}`}</strong><small>{t("修改完成后保存到项目数据库")}</small></div><Button appearance="subtle" icon={<Dismiss24Regular />} aria-label={t("关闭编辑")} onClick={() => setEditor(null)} /></div><div className="editor-scroll">
        {editor.kind === 'model' && <>
          {editor.row.original_registrations?.length>1&&<details><summary>{t('合并前的科技登记')} · {editor.row.original_registrations.length}</summary>
           {editor.row.original_registrations.map((entry:Row)=><div key={entry.model_uid}>{entry.record.科技年} · {entry.record.具体装备} · {entry.record.科技}</div>)}
          </details>}
          {editor.row.registration_record&&<RegistrationTree key={editor.row.model_uid} model={editor.row} project={state.project}><RegistrationRecord row={editor.row.registration_record}/></RegistrationTree>}
          <FamilyRoutes state={state} row={{...familyMap.get(editor.row.family_uid),...editor.row,reality_role:editor.row.reality_role??familyMap.get(editor.row.family_uid)?.reality_role,route_uids:editor.row.route_uids||(editor.row.route_uid?[editor.row.route_uid]:[])}} onChange={patch=>{setPendingSave(null);const row={...editor.row,...patch};setEditor({...editor,row});}}/>
          <Button className="physical-import-button" onClick={()=>setPhysicalOpen(true)}>{t("物理模型 · 导入与关联")}</Button>
          <Button className="physical-import-button" disabled={!state.models.some(m=>m.model_uid===editor.row.model_uid)} onClick={()=>setIconOpen(true)}>{t("图标导入")}</Button>
          {!editor.row.is_base&&!editor.row.independent_variant_name?<><Field label={t("英文改型后缀")}><Input contentBefore={<span className="variant-base-prefix">{state.models.find(m=>m.family_uid===editor.row.family_uid&&m.is_base&&!m.deleted)?.name_en||familyMap.get(editor.row.family_uid)?.name_en||state.models.find(m=>m.family_uid===editor.row.family_uid&&m.is_base&&!m.deleted)?.name_zh}</span>} value={editor.row.variant_suffix} onChange={(_,d)=>updateEditor('variant_suffix',d.value)}/><Text size={200}>{t("基础名称继承自家族：")}{familyMap.get(editor.row.family_uid)?.name_en}</Text></Field><Field label={t("中文改型后缀")}><Input contentBefore={<span className="variant-base-prefix">{familyMap.get(editor.row.family_uid)?.name_zh||familyMap.get(editor.row.family_uid)?.name_en}</span>} value={editor.row.variant_suffix_zh||''} onChange={(_,d)=>updateEditor('variant_suffix_zh',d.value)}/><Text size={200}>{t("留空时使用英文后缀。")}</Text></Field></>:<><Field label={<FieldHelp field="name_en"/>}><Input value={editor.row.name_en || ''} onChange={(_,d)=>updateEditor('name_en',d.value)}/></Field><Field label={<FieldHelp field="name_zh"/>}><Input value={editor.row.name_zh || ''} onChange={(_,d)=>updateEditor('name_zh',d.value)}/></Field></>}
          {(editor.row.is_base||editor.row.independent_variant_name)&&<Field label={editor.row.is_base?t("基础型号服役起始年份"):t("服役起始年份")}><Input type="number" value={editor.row.first_service_year??familyMap.get(editor.row.family_uid)?.first_service_year??''} onChange={(_,d)=>updateEditor('first_service_year',d.value?Number(d.value):null)}/><Text size={200}>{t("家族年份、名称与定位由基础型号统一维护。")}</Text></Field>}
          {editor.row.is_base&&<section className="mapped-position-list">
            <strong><span className="level-badge">IV</span> {t('型号系列')}</strong>
            <Field label={t('系列名称')}><Input value={editor.row.series_name??familyMap.get(editor.row.family_uid)?.series_name??''} placeholder="F-16" onChange={(_,d)=>updateEditor('series_name',d.value)}/></Field>
            <Field label={t('家族显示名称')}><Input value={editor.row.series_family_label??familyMap.get(editor.row.family_uid)?.series_family_label??''} placeholder={uiLanguage()==='en'?editor.row.name_en:editor.row.name_zh} onChange={(_,d)=>updateEditor('series_family_label',d.value)}/></Field>
            <Text size={200}>{t('同一国家和定位下，系列名称相同的家族会归到一起。各家族独立选择科技。')}</Text>
          </section>}
          <ModelTechnology key={editor.row.model_uid} state={state} row={editor.row} onChange={v=>updateEditor('tech_choices',v)}/>
          <details><summary>{t("技术标识（默认自动生成）")}</summary><Field label={t("稳定代码名称片段 symbol_slug（修改会影响生成名称）")}><Input value={editor.row.symbol_slug || ''} onChange={(_,d)=>updateEditor('symbol_slug',d.value)}/></Field></details>
          <div className="checks"><Checkbox label={t("基础型号")} title={t("家族内只能有一个基础型号；选择其他型号后自动替换，保存时重新计算编号。")} checked={!!editor.row.is_base} onChange={(_, d) => updateEditor('is_base', !!d.checked)} /><Checkbox label={t("纳入编号")} title={t("参与正式编号分配；取消后保留为未编号草稿。")} checked={!!editor.row.numbering_member} onChange={(_, d) => updateEditor('numbering_member', !!d.checked)} /><Checkbox label={t("启用生成")} title={t("输出到 Mod；必须同时具有正式编号、接收范围和完整定位资源链。")} checked={!!editor.row.enabled} onChange={(_, d) => updateEditor('enabled', !!d.checked)} /></div>
          {(state.project.model_import?.method === 'hybrid' || state.project.model_import?.method === 'chassis_pool' || state.project.model_import?.trigger === 'technology') &&
            <Checkbox label={t("设为对应底盘的默认模型")} checked={!!editor.row.preferred_default}
              onChange={(_, data) => updateEditor('preferred_default', !!data.checked)}/>}
          <div className="uuid">UUID · {editor.row.model_uid}</div>
        </>}
        {editor.kind === 'family' && <>
          <FamilyRoutes state={state} row={editor.row} onChange={patch=>setEditor({...editor,row:{...editor.row,...patch}})}/>
          <Field label={<FieldHelp field="name_en"/>}><Input value={editor.row.name_en || ''} onChange={(_,d)=>updateEditor('name_en',d.value)}/></Field>
          <Field label={<FieldHelp field="name_zh"/>}><Input value={editor.row.name_zh || ''} onChange={(_,d)=>updateEditor('name_zh',d.value)}/></Field>
          {country==='all' && <Field label={t("国家")}><Select value={editor.row.country_uid} onChange={e=>updateEditor('country_uid',e.target.value)}>{state.countries.map(c=><option key={c.country_uid} value={c.country_uid}>{countryLabel(c.game_tag||c.source_tag,language,state.project)}</option>)}</Select></Field>}
          <Field label={<span>{t("基础型号服役起始年份")}{" "}<code>first_service_year</code> <span className="field-required">{t("生成必填")}</span></span>}><Input type="number" value={editor.row.first_service_year ?? ''} onChange={(_, d) => updateEditor('first_service_year', d.value ? Number(d.value) : null)} /><Text size={200}>{t("装备 year 与图标 weight 均继承此值；草稿可暂留空。")}</Text></Field>
          <div className="uuid">UUID · {editor.row.family_uid}</div>
        </>}
        {editor.kind === 'source' && <>
          <Field label={t("来源名称")}><Input value={editor.row.name || ''} onChange={(_, d) => updateEditor('name', d.value)} /></Field>
          <Field label={t("来源根目录")}><Input value={editor.row.root_path || ''} onChange={(_, d) => updateEditor('root_path', d.value)} /></Field>
          <Field label={t("支持游戏版本")}><Input value={editor.row.supported_version || ''} onChange={(_, d) => updateEditor('supported_version', d.value)} /></Field>
          <div className="uuid">UUID · {editor.row.source_uid}</div>
        </>}
        {editor.kind === 'appearance' && <>
          <Field label={t("外观名称")}><Input value={editor.row.name || ''} onChange={(_, d) => updateEditor('name', d.value)} /></Field>
          <div className="uuid">UUID · {editor.row.appearance_uid}</div>
        </>}
        {editor.kind === 'settings' && <>
          <Field label={t("项目名称")}><Input value={editor.row.name || ''} onChange={(_, d) => updateEditor('name', d.value)} /></Field>
          <Field label={t("游戏根目录")}><Input value={editor.row.game_root || ''} onChange={(_, d) => updateEditor('game_root', d.value)} /></Field>
          <PathField directory label={t(editor.row.output_parent?'Mod 输出父目录':'当前输出目录（重新选择后作为父目录）')} value={editor.row.output_parent??editor.row.output_dir??''} onChange={value=>updateEditor('output_parent',value)}/>{editor.row.output_parent&&<small>{t('生成文件夹')} · {targetFolder(editor.row.mod_name||editor.row.name,versionFor(editor.row))}</small>}<PathField directory label={t("维护数据表输出目录")} value={editor.row.maintenance_output_dir || ''} onChange={value=>updateEditor('maintenance_output_dir',value)}/>
          <Field label={t("文件前缀")}><Input value={editor.row.file_prefix || ''} onChange={(_, d) => updateEditor('file_prefix', d.value)} /></Field>
          <Field label={t("符号前缀")}><Input value={editor.row.symbol_prefix || ''} onChange={(_, d) => updateEditor('symbol_prefix', d.value)} /></Field>
          <ModelImportSettings value={editor.row.model_import} onChange={value => updateEditor('model_import', value)}/>
          <div className="uuid">{t("项目 UUID ·")}{" "}{editor.row.project_uid}</div>
        </>}
      </div>{pendingSave && <div className="number-preview"><strong>{t("编号变化预览")}</strong>{pendingSave.changes.slice(0, 12).map(r => <div key={r.uuid}>{short(r.uuid)}：{r.before || t("无")} → {r.after || t("无")}</div>)}{pendingSave.changes.length > 12 && <small>{t("另有")}{" "}{pendingSave.changes.length - 12}{" "}{t("项变化")}</small>}</div>}<div className="editor-foot">{editor.kind==='model'&&!editor.fresh&&<Button icon={<Delete24Regular />} disabled={!!busy} onClick={()=>action('delete',{uid:editor.row.model_uid})}>{t("清除型号")}</Button>}<Button onClick={() => { setEditor(null); setPendingSave(null); }}>{t("取消")}</Button><Button appearance="primary" icon={<Save24Regular />} disabled={!!busy} onClick={saveEditor}>{pendingSave ? t("确认编号变化并保存") : t("保存")}</Button></div></aside>}</div>
    </div>
  </div>;
}

