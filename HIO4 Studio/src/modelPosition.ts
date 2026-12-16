import type {State,Row} from './api';
import {realityRoleLabel,realityRolesFor} from './realityRoles';
import {gamePositions,gamePositionName} from './gamePositions';
import {catalogue} from './catalog';
// Display placement follows current positioning, independently of numbering fields.
export type ModelView='reality'|'game';

// View rows are transient. Editors and counts always use the underlying model UID.
export function viewRows(model:Row,view:ModelView):Row[]{
 if(view==='reality')return [model];
 const ids:string[]=[...new Set<string>([model.route_uid,...(model.route_uids||[])].filter(Boolean))];
 return ids.length?ids.map(viewRoute=>({...model,viewRoute})):[model];
}
export function modelPositionResolver(state:State,view:ModelView='reality'){
 const roles=new Map(realityRolesFor(state).map(r=>[r.id,r]));
 const routes=new Map(state.routes.map(r=>[r.route_uid,r]));
 if(view==='game')for(const r of gamePositions(state))routes.set(r.route_uid,{...r,name:gamePositionName(r)});
 const categories=catalogue(state.project);
 return (family:Row|undefined,model?:Row)=>{
  const route=routes.get(model?.viewRoute||model?.route_uid||family?.route_uid);
  const role=roles.get(model?.reality_role||family?.reality_role);
  const useReality=view==='reality'&&!!role;
  const major=useReality?role.major:route?.major_class||family?.major_class||'unassigned';
  const sub=useReality?role.subrange||role.group:route?.subrange||family?.subrange||'';
  const mid=categories.find(c=>c.code===major)?.children.find((m:Row)=>m.key===sub);
  return {major_class:major,subrange:useReality?role.group||sub:sub,middleLabel:useReality?`${mid?.code||role.code} ${role.group}`:`${mid?.code||''} ${mid?.name||sub}`,label:useReality?`${role.code} ${realityRoleLabel(role)}`:route?.code&&route?.name?`${route.code} ${route.name}`:undefined};
 };
}
