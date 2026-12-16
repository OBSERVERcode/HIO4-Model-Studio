import {bridge} from './api';
import {useState} from 'react';
import {Button, Checkbox, Field, Input} from '@fluentui/react-components';
import type {Row} from './api';
import {t} from './i18n';
import PathField from './PathField';
import Select from './SearchSelect';

export const importDefaults = {
  designer_scope: 'selected', blank_designer: false, joint_medium_mask: false, joint_medium_tag: 'USA',
  package_mode: 'patch', shield_game_models: false, shield_game_icons: false, shield_shared: true, add_icons: true,
  method: 'auxiliary', trigger: 'technology', event_timing: 'startup',
  add_models: true, shield_host: false, shield_icons: false, name_language:'auto', name_format:'[year] {name}',
  debug_names: false, host_kind: 'vanilla', host_path: '',
};

import {hostProfiles as profiles} from './hostCatalog';

// Paths, chain settings and masks belong to the target. Naming is project-wide.
function selectProfile(value: Row, profile: typeof profiles[number]):Row {
  const {name_language,name_format,debug_names,...options}=importDefaults;
  const previous = Object.fromEntries(Object.keys(options).map(k=>[k,value[k]??(options as Row)[k]]));
  const saved = {...value.host_profiles,[previous.host_kind]:previous};
  return {...options,shield_host:profile.shield,shield_icons:profile.shield,
    ...saved[profile.id],host_kind:profile.id,host_profiles:saved};
}

type HostProps = {value: Row; onChange: (patch: Row) => void; disabled?: boolean};
export function HostButtons({value,onChange,disabled}:HostProps){
  return <div className="host-buttons" role="group" aria-label={t('适配目标')}>
    <span>{t('适配目标')}</span>
    {profiles.map(profile=>{
      const selected=(value.host_kind||'vanilla')===profile.id;
      return <Button key={profile.id} data-host={profile.id} aria-pressed={selected}
        disabled={disabled} appearance={selected?'primary':'secondary'}
        onClick={()=>{if(!selected)onChange(selectProfile(value,profile))}}>{t(profile.label)}</Button>;
    })}
  </div>;
}

export function HostSelection({value,onChange,pathsOnly}:HostProps & {pathsOnly?:boolean}) {
  const [hint,setHint]=useState('');
  async function find(){
    try{
      const answer=await bridge<{path:string}>('find_utt');
      if(answer.path)onChange({host_path:answer.path});
      setHint(answer.path?t('已找到 UTT'):t('未找到 UTT，请手动选择目录'));
    }catch(e){setHint(String(e));}
  }
  return <>
    {!pathsOnly&&<HostButtons value={value} onChange={patch=>{setHint('');onChange(patch)}}/>}
    {value.host_kind !== 'vanilla' && value.host_kind && <PathField directory label={t('宿主 Mod 根目录')}
      required={value.host_kind === 'custom'} value={value.host_path==='@utt'?'':value.host_path||''} onChange={next => onChange({host_path: next})}/>}
    {value.host_kind==='utt'&&<div className="actions"><Button data-find-utt onClick={find}>{t("自动查找 UTT")}</Button><small role="status">{hint}</small></div>}
  </>;
}

export function ModelImportSettings({value, onChange}: {value?: Row; onChange: (value: Row) => void}) {
  const settings = {...importDefaults, ...value};
  if(settings.host_kind==='vanilla' && value && value.shield_game_models===undefined){
    settings.shield_game_models=!!value.shield_host;
    settings.shield_game_icons=!!value.shield_icons;
    settings.shield_host=settings.shield_icons=false;
  }
  const set = (field: keyof typeof importDefaults, next: string | boolean) => onChange({...settings, [field]: next,
    ...(field === 'shield_game_models' && !next ? {joint_medium_mask: false} : {})});
  return <>
    <Field label={t('输出方式')}>
      <Select value={settings.package_mode} onChange={e=>set('package_mode',e.target.value)}>
        <option value="patch">{t('补丁版 · 依赖所选宿主')}</option>
        <option value="standalone">{t('独立版 · 合并宿主内容，仅本地使用')}</option>
      </Select>
    </Field>
    <HostSelection value={settings} onChange={patch => onChange({...settings, ...patch})}/>
    <strong>{t('1 · 屏蔽来源')}</strong>
    {([['shield_game_models','原版及 DLC 模型'],['shield_game_icons','原版及 DLC 图标池'],['shield_host','Mod 模型'],['shield_icons','Mod 图标池'],['shield_shared','包含共享池（会影响其他国家）']] as const).map(([key,label])=>
      <Checkbox key={key} label={t(label)} disabled={settings.host_kind==='vanilla' && (key==='shield_host'||key==='shield_icons')} checked={settings[key]} onChange={(_,data)=>set(key,!!data.checked)}/>)}
    <small>{t('按生效文件的来源筛选。Mod 覆盖过的原版同名文件归 Mod。')}</small>
    {settings.host_kind === 'vanilla' && <>
      <Checkbox label={t('联合屏蔽中型与现代坦克（原版及 DLC）')} checked={settings.joint_medium_mask && settings.shield_game_models}
        onChange={(_,data)=>onChange({...settings, joint_medium_mask: !!data.checked,
          ...(data.checked ? {shield_game_models:true, shield_game_icons:true, shield_shared:true} : {})})}/>
      <small>{t('开启时同时勾选原版模型、原版图标池和共享池。共享回退会影响其他国家。关闭后各项可单独调整。')}</small>
      {settings.joint_medium_mask && settings.shield_game_models && <>
        <Field label={t('联合屏蔽国家代码')}>
          <Input maxLength={3} value={settings.joint_medium_tag} onChange={(_,data)=>set('joint_medium_tag',data.value.toUpperCase())}/>
        </Field>
        <small>{t('无需导入模型。联合屏蔽只额外定位现代坦克图标池，项目已有目标仍生效。')}</small>
      </>}
    </>}
    <Field label={t('设计器图标屏蔽范围')}>
      <Select value={settings.designer_scope} onChange={event=>set('designer_scope',event.target.value)}>
        <option value="selected">{t('所选国家和装备')}</option>
        <option value="modern">{t('现代坦克 · 各国全年份')}</option>
        <option value="all">{t('所有装备 · 各国全部图标池')}</option>
      </Select>
    </Field>
    <Checkbox label={t('空池使用透明图标，阻止自动回退')} checked={settings.blank_designer}
      onChange={(_,d)=>set('blank_designer',!!d.checked)}/>
    <small>{t('按上方原版或 Mod 图标池开关生效。透明占位已在 UTT 现代坦克验证，其他装备待验证。')}</small>
    {settings.designer_scope!=='selected'&&<small>{t('无需导入模型。勾选共享池会影响其他国家。')}</small>}
    <strong>{t('2 · 模型')}</strong>
    <Field label={t('模型注册方式')}>
      <Select value={settings.method === 'auxiliary' && settings.trigger === 'event' ? 'event' : settings.method}
        onChange={event => {
          const route = event.target.value;
          onChange({...settings, method: route === 'event' ? 'auxiliary' : route,
            trigger: route === 'event' ? 'event' : 'technology'});
        }}>
        <option value="auxiliary">{t('E · 科技具名，默认模型优先')}</option>
        <option value="hybrid">{t('A · 默认模型具名，额外模型按底盘隔离')}</option>
        <option value="chassis_pool">{t('B · 全部按底盘隔离，沿用宿主名称')}</option>
        <option value="event">{t('GEO · 国家事件添加具名候选')}</option>
      </Select>
    </Field>
    {settings.method === 'hybrid' && <small>{t('每个接收国家的每个底盘须选一个默认模型。默认模型可能跨年显示。')}</small>}
    {settings.method === 'auxiliary' && settings.trigger === 'event' && <Field label={t('事件时机')}>
      <Select value={settings.event_timing} onChange={event => set('event_timing', event.target.value)}>
        <option value="startup">{t('开局')}</option>
        <option value="research">{t('完成对应科技')}</option>
      </Select>
    </Field>}

    <Checkbox label={t('添加所选模型')} checked={settings.add_models} onChange={(_,data)=>set('add_models',!!data.checked)}/>
    <small>{t('保存后按国家、精灵、科技档和型号家族自动重算，模型列表显示对应年份和视觉等级。')}</small>
    <strong>{t('3 · 本地化')}</strong>
    <small>{t('在设置页的「局内名称」中调整名称格式。')}</small>
    <Checkbox label={t('生成 test 本地化诊断')} checked={settings.debug_names} onChange={(_, data) => set('debug_names', !!data.checked)}/>
    <strong>{t('4 · 图标')}</strong>
    <Checkbox label={t('添加图标（在图标导入中分别选择科技、生产、派生和候选池）')} checked={settings.add_icons} onChange={(_,data)=>set('add_icons',!!data.checked)}/>
    {!value && <Button onClick={() => onChange({...importDefaults})}>{t('启用 4.4 导入设置')}</Button>}
  </>;
}

const sampleFields:Record<string,string>={author:'UTT',country:'USA',year:'1970',name:'A-7 Corsair II'};
const tokenPattern=/\[([^\[\]{}]*)\]|\{([^\[\]{}]*)\}/g;
function formatExample(template:string,name:string) {
  const values:Record<string,string>={...sampleFields,name};
  const text=template.replace(tokenPattern,(_,bracket,plain)=>bracket?'['+values[bracket]+']':values[plain]);
  return (template.includes('{name}')||template.includes('[name]')?text:text.trimEnd()+' '+name).trim();
}

export function GameNameSettings({value,disabled,onSave}:{value?:Row;disabled:boolean;onSave:(options:Row)=>void}){
  const [draft,setDraft]=useState<Row>(()=>({...importDefaults,...value}));
  const change=(key:string,next:string)=>setDraft(old=>({...old,[key]:next}));
  const template:string=draft.name_format;
  const unknown=Array.from(template.matchAll(tokenPattern)).find(m=>!Object.prototype.hasOwnProperty.call(sampleFields,m[1]||m[2]));
  const error=/[\x00-\x1f"\\]/.test(template)||template.length>160?t('格式不支持双引号、反斜杠或控制字符'):
    /[\[\]{}]/.test(template.replace(tokenPattern,''))?t('括号未配对'):unknown?t('未知名称字段')+' '+unknown[0]:'';
  return <section className="card game-name-settings">
    <div className="cardhead"><strong>{t('局内名称')}</strong>
      <Button appearance="primary" disabled={disabled||!!error} onClick={()=>onSave(draft)}>{t('保存局内名称')}</Button></div>
    <div style={{display:'grid',gridTemplateColumns:'repeat(auto-fit,minmax(210px,1fr))',gap:12,margin:'10px 0'}}>
      <Field label={t('名称格式')} validationMessage={error||undefined} validationState={error?'error':'none'}>
        <Input maxLength={160} value={template} placeholder="[year] {name}" onChange={(_,d)=>change('name_format',d.value)}/>
      </Field>
      <Field label={t('型号名称语言')}><Select value={draft.name_language} onChange={e=>change('name_language',e.target.value)}>
        <option value="en">{t('英文')}</option><option value="zh">{t('中文')}</option><option value="auto">{t('跟随游戏语言')}</option>
      </Select></Field>
    </div>
    <div><small>{t('作者')} [author] · {t('国家')} [country] · {t('年份')} [year] · {t('型号')} {'{name}'}</small></div>
    <small>{t('方括号保留，花括号只填入内容。省略型号时自动在末尾加空格和型号。')}</small>
    <div aria-live="polite" style={{padding:'10px 0',whiteSpace:'pre-wrap',overflowWrap:'anywhere'}}>
      {!error&&<><small>{t('名称预览')}</small>
      {draft.name_language!=='zh'&&<div>{formatExample(template,'A-7 Corsair II')}</div>}
      {draft.name_language!=='en'&&<div>{formatExample(template,'A-7 海盗 II')}</div>}</>}
    </div>
    <Button size="small" onClick={()=>change('name_format',importDefaults.name_format)}>{t('恢复默认格式')}</Button>
  </section>;
}
