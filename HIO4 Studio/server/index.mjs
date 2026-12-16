import http from 'node:http';
import { spawn } from 'node:child_process';
import { createReadStream, existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join, resolve, relative, isAbsolute } from 'node:path';
import { randomUUID } from 'node:crypto';
import { pathToFileURL } from 'node:url';
import { ddsToPng } from './ddsPreview.mjs';
import { analyzeGameLabels, analyzeAssetIssue, analyzeHostIssue, readAssetAiSettings, saveAssetAiSettings } from './assetAi.mjs';

const root = resolve(import.meta.dirname, '..');
const data = resolve(process.env.HIO4_STUDIO_DATA || join(root, 'data'));
const packageRoot = resolve(root, '..');
const workspace = join(packageRoot, 'deps');
const python = process.env.HIO4_PYTHON || join(packageRoot, 'runtime/python/python.exe');
const bridge = join(root, 'kernel', 'hio4_bridge.py');
const dist = join(root, 'dist');
const currentFile = join(data, 'current.txt');
let db = existsSync(currentFile) ? resolve(data, readFileSync(currentFile, 'utf8').trim()) : join(data, 'project.sqlite');
mkdirSync(data, { recursive: true });
function selectDb(path) { db = path; writeFileSync(currentFile, relative(data, path), 'utf8'); }
function within(path, base) { const target = resolve(path); return target.startsWith(resolve(base) + '\\'); }

function send(res, status, body, type = 'application/json; charset=utf-8') {
  res.writeHead(status, { 'Content-Type': type, 'Cache-Control': 'no-store' });
  res.end(type.startsWith('application/json') ? JSON.stringify(body) : body);
}

async function body(req, limit = 24 * 1024 * 1024) {
  const chunks = [];
  let size = 0;
  for await (const chunk of req) {
    size += chunk.length;
    if (size > limit) throw new Error('请求文件过大');
    chunks.push(chunk);
  }
  return Buffer.concat(chunks);
}

function callBridge(query) {
  return new Promise((finish, reject) => {
    const child = spawn(python, [bridge], {
      cwd: workspace,
      env: { ...process.env, HIO4_WORKSPACE: workspace, PYTHONHOME: '', PYTHONPATH: '', PYTHONNOUSERSITE: '1' },
      windowsHide: true,
      shell: false,
    });
    let out = '';
    let err = '';
    child.stdout.setEncoding('utf8');
    child.stderr.setEncoding('utf8');
    child.stdout.on('data', part => { out += part; });
    child.stderr.on('data', part => { err += part; });
    child.on('error', reject);
    child.on('close', code => {
      try {
        if (code !== 0 && !out) throw new Error(err || `Python 退出代码 ${code}`);
        finish(JSON.parse(out));
      } catch (error) { reject(error); }
    });
    child.stdin.end(JSON.stringify(query));
  });
}

const allowed = new Set(['find_utt', 'init', 'load', 'save', 'delete', 'delete_preview', 'undo', 'preview', 'reorder_preview', 'scan', 'build', 'publish', 'discard_stage', 'rollback', 'import_preview', 'import', 'physical_import', 'export', 'route_inspect', 'source_catalog', 'source_scan', 'source_resolve', 'source_build', 'launcher_status', 'launcher_install', 'launcher_uninstall', 'asset_game_library', 'asset_scan', 'asset_detail', 'asset_export']);

export async function startServer(port = 4318) {
  if (!existsSync(currentFile) && !existsSync(db) && existsSync(join(root, 'samples/utt.json'))) {
    const target=join(data,'projects',randomUUID(),'project.sqlite');
    const init=await callBridge({action:'seed_utt', db:target});
    if(!init.ok)throw Error(init.error);
    selectDb(target);
  }
const server = http.createServer(async (req, res) => {
  try {
    const origin='http://127.0.0.1:'+server.address().port;
    if(req.headers.host!==new URL(origin).host || (req.headers.origin && req.headers.origin!==origin && !['http://127.0.0.1:5173','http://localhost:5173'].includes(req.headers.origin)))return send(res,403,{ok:false,error:'Invalid local origin'});
    const url = new URL(req.url, origin);
    if (req.method === 'GET' && !url.pathname.startsWith('/api/')) {
      const requested = url.pathname === '/' ? 'index.html' : decodeURIComponent(url.pathname).replace(/^\/+/, '');
      const target = resolve(dist, requested);
      if (!within(target, dist) || !existsSync(target)) return send(res, 404, '页面不存在', 'text/plain; charset=utf-8');
      const type = target.endsWith('.html') ? 'text/html; charset=utf-8' : target.endsWith('.js') ? 'text/javascript; charset=utf-8' : target.endsWith('.css') ? 'text/css; charset=utf-8' : target.endsWith('.svg') ? 'image/svg+xml' : target.endsWith('.png') ? 'image/png' : 'application/octet-stream';
      return send(res, 200, readFileSync(target), type);
    }
    if (url.pathname === '/api/health') return send(res, 200, { ok: true, python, workspace });
    if (req.method === 'POST' && url.pathname === '/api/model-preview') {
      const query=JSON.parse((await body(req,4096)).toString('utf8'));
      const answer=await callBridge({action:'model_preview',db,model_uid:query.model_uid});
      if(!answer.ok)return send(res,400,answer);
      for(const [key,texture] of Object.entries(answer.result.textures)){
        try{
          const bytes=Buffer.from(texture.data,'base64');
          const png=texture.extension==='.dds'?ddsToPng(bytes):bytes;
          const mime=texture.extension==='.dds'||texture.extension==='.png'?'image/png':texture.extension==='.tga'?'image/x-tga':texture.extension==='.jpg'||texture.extension==='.jpeg'?'image/jpeg':null;
          if(!mime)throw Error('不支持的贴图格式');
          answer.result.textures[key]={extension:texture.extension==='.dds'?'.png':texture.extension,url:'data:'+mime+';base64,'+png.toString('base64')};
        }catch(error){answer.result.warnings.push('贴图解码失败：'+key+' '+String(error));delete answer.result.textures[key];}
      }
      return send(res,200,answer);
    }
    if (req.method === 'GET' && url.pathname === '/api/resource') {
      const loaded=await callBridge({action:'load',db});
      if(!loaded.ok) return send(res,400,loaded);
      const state=loaded.result.state;
      const resource=state.resources.find(r=>r.resource_uid===url.searchParams.get('uid'));
      const source=resource&&state.sources.find(s=>s.source_uid===resource.source_uid);
      if(!source)throw new Error('资源不存在');
      if(state.project.utt_assignment_version===2 && !state.sources.some(s=>s.name?.includes('3413890094')&&isAbsolute(s.root_path)))throw new Error('UTT folder unavailable');
      const target=resolve(source.root_path,resource.relative_path);
      if(!within(target,source.root_path))throw new Error('资源路径无效');
      const ext=target.split('.').pop().toLowerCase();
      if(ext==='dds'&&url.searchParams.get('preview')==='1')return send(res,200,ddsToPng(readFileSync(target)),'image/png');
      const types={png:'image/png',jpg:'image/jpeg',jpeg:'image/jpeg',glb:'model/gltf-binary',obj:'text/plain',dds:'application/octet-stream',tga:'application/octet-stream'};
      if(!types[ext])throw new Error('该格式不支持直接预览');
      res.writeHead(200,{'Content-Type':types[ext],'Cache-Control':'no-store'});
      const stream=createReadStream(target);stream.on('error',()=>res.destroy());return stream.pipe(res);
    }
    if (req.method === 'GET' && url.pathname === '/api/export') {
      const answer = await callBridge({ action: 'export', db });
      if (!answer.ok) return send(res, 400, answer);
      const target = answer.result.path;
      res.writeHead(200, { 'Content-Type': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', 'Content-Disposition': 'attachment; filename="hio4-project.xlsx"', 'Cache-Control': 'no-store' });
      return createReadStream(target).pipe(res);
    }
    if (req.method === 'POST' && url.pathname === '/api/upload') {
      const bytes = await body(req);
      if (bytes.subarray(0, 2).toString() !== 'PK') throw new Error('请选择 XLSX 文件');
      const target = join(data, 'imports', `${randomUUID()}.xlsx`);
      mkdirSync(dirname(target), { recursive: true });
      writeFileSync(target, bytes);
      return send(res, 200, { ok: true, path: target });
    }
    if (req.method === 'POST' && url.pathname === '/api/open') {
      const bytes = await body(req);
      if (bytes.subarray(0, 16).toString('ascii') !== 'SQLite format 3\0') throw new Error('请选择有效的 SQLite 项目数据库');
      const target = join(data, 'projects', randomUUID(), 'project.sqlite');
      mkdirSync(dirname(target), { recursive: true });
      writeFileSync(target, bytes);
      const answer = await callBridge({ action: 'load', db: target });
      if (!answer.ok) return send(res, 400, answer);
      const working = answer.result.state;
      working.project.output_dir = join(dirname(target), 'published');
      const rebound = await callBridge({ action: 'save', db: target, state: working, revision: working.project.revision, label: 'open_working_copy' });
      if (!rebound.ok) return send(res, 400, rebound);
      selectDb(target);
      return send(res, 200, rebound);
    }
    if (req.method !== 'POST' || url.pathname !== '/api/bridge') return send(res, 404, { ok: false, error: '接口不存在' });
    const query = JSON.parse((await body(req)).toString('utf8'));
    if (typeof query.action === 'string' && (query.action.startsWith('asset_') ||
        ['host_preview', 'host_review', 'host_ai_analyze'].includes(query.action))) {
      const host = req.headers.host || '';
      const loopback = /^(?:localhost|127\.0\.0\.1|\[::1\])(?::\d+)?$/i.test(host);
      const origin = req.headers.origin;
      if (!loopback || (origin && origin !== 'http://' + host)
          || !/^application\/json(?:\s*;|$)/i.test(req.headers['content-type'] || '')) {
        return send(res, 403, {ok: false, error: 'Blocked resource request from a different origin.'});
      }
    }
    if (query.action === 'asset_ai_settings') {
      const result = query.settings ? await saveAssetAiSettings(data, query.settings) : await readAssetAiSettings(data);
      return send(res, 200, {ok: true, result});
    }
    if (query.action === 'game_label_review') {
      const result = await analyzeGameLabels(data, query.label, query.candidates, query.api_key);
      return send(res, 200, {ok:true, result});
    }
    if (query.action === 'asset_ai_analyze') {
      const {source_path, dependency_roots, game_root, use_game, entry, choices} = query;
      const answer = await callBridge({action: 'asset_detail', source_path, dependency_roots,
                                       game_root, use_game, entry, choices});
      if (!answer.ok) return send(res, 400, answer);
      const issue = answer.result.issues.find(item => item.id === query.issue_id);
      const result = await analyzeAssetIssue(data, issue, query.api_key);
      return send(res, 200, {ok: true, result});
    }
    if (query.action === 'host_ai_analyze') {
      const {options, route, service_year} = query;
      const config = await readAssetAiSettings(data);
      if (!config.enabled || (query.automatic && !config.autoHost)) {
        return send(res, 400, {ok: false, error: 'Host AI assistance is not enabled.'});
      }
      const preview = await callBridge({action: 'host_review', db, options, route, service_year});
      if (!preview.ok) return send(res, 400, preview);
      const {conflict, skill} = preview.result;
      const suggestion = await analyzeHostIssue(data, conflict, skill, query.api_key, query.automatic === true);
      return send(res, 200, {ok: true, result: {kind: conflict.kind, suggestion, skill}});
    }
    if (!allowed.has(query.action) && !['host_preview','host_review','route_discover','route_resolve','model_tech_choices','registration_tree','preparation_load','preparation_scan','preparation_save','preparation_merge','preparation_clear'].includes(query.action)) return send(res, 400, { ok: false, error: '操作不受支持' });
    const dbPath = ['init'].includes(query.action) ? join(data, 'projects', randomUUID(), 'project.sqlite') : db;
    if (['import', 'import_preview'].includes(query.action) && (!query.path || !resolve(query.path).startsWith(join(data, 'imports')))) throw new Error('导入文件必须先上传');
    const answer = await callBridge({ ...query, db: dbPath });
    if (answer.ok && ['init'].includes(query.action)) selectDb(dbPath);
    return send(res, answer.ok ? 200 : 400, answer);
  } catch (error) {
    return send(res, 400, { ok: false, error: error.message || String(error) });
  }
});
return new Promise((resolve, reject) => {
  server.once('error', reject);
  server.listen(port, '127.0.0.1', () => resolve(server));
});
}

if (process.argv[1] && import.meta.url === pathToFileURL(resolve(process.argv[1])).href) {
  startServer().then(() => console.log('HIO4 API: http://127.0.0.1:4318')).catch(error => { console.error(error); process.exitCode = 1; });
}
