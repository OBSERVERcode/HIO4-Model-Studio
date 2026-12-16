import { spawn } from 'node:child_process';
import { app, BrowserWindow, dialog, ipcMain, nativeImage } from 'electron';
import { dirname, join, resolve } from 'node:path';
import { existsSync, statSync } from 'node:fs';
import { mkdir, readFile, rename, writeFile } from 'node:fs/promises';
import { startServer } from '../server/index.mjs';

let server;
let window;
let uiLanguage = 'en';
app.setName('HIO4-Model Studio 4.4');
app.setPath('userData', resolve(process.env.HIO4_STUDIO_DATA || resolve(import.meta.dirname, '../data'), 'electron_profile'));
const languageFile = join(app.getPath('userData'), 'ui-language.txt');
if (!app.requestSingleInstanceLock()) app.quit();
else {
  app.on('second-instance', () => {
    if (window) { if (window.isMinimized()) window.restore(); window.show(); window.focus(); }
  });
  app.whenReady().then(async () => {
    const savedLanguage = await readFile(languageFile, 'utf8').catch(() => '');
    uiLanguage = savedLanguage.trim() === 'zh' ? 'zh' : 'en';
    server = await startServer(0);
    const origin = `http://127.0.0.1:${server.address().port}`;
    window = new BrowserWindow({
      title: 'HIO4-Model Studio 4.4', width: 1440, height: 960,
      minWidth: 900, minHeight: 640, show: false, autoHideMenuBar: true,
      backgroundColor: '#f5f5f5',
      titleBarStyle: 'hidden',
      titleBarOverlay: { height: 36, color: '#f5f5f5', symbolColor: '#242424' },
      webPreferences: { contextIsolation: true, nodeIntegration: false, sandbox: true, preload: join(import.meta.dirname, 'preload.cjs') },
    });
    window.removeMenu();
    ipcMain.handle('load-ui-language', event => event.sender === window.webContents ? uiLanguage : null);
    ipcMain.handle('save-ui-language', async (event, language) => {
      if (event.sender !== window.webContents || !['zh', 'en'].includes(language)) {
        throw new Error('Invalid UI language request');
      }
      await mkdir(dirname(languageFile), {recursive: true});
      const temporary = languageFile + '.tmp';
      await writeFile(temporary, language + '\n', 'utf8');
      await rename(temporary, languageFile);
      uiLanguage = language;
    });
    let sendingText=false;
    ipcMain.handle('workshop-submit-text',async(event,item,game,entries)=>{
      if(event.sender!==window.webContents||event.senderFrame!==window.webContents.mainFrame||
         new URL(event.senderFrame.url).origin!==origin||sendingText)throw Error('Invalid request');
      if(!/^[1-9]\d{0,19}$/.test(item)||!Array.isArray(entries)||!entries.length||
         entries.some(e=>!/^[a-z]+$/.test(e.lang)||/[\r\n]/.test(e.title)))throw Error('Invalid metadata');
      const en=uiLanguage==='en';
      if(!game)throw Error(en?'Choose the game directory first':'请先配置游戏目录');
      sendingText=true;
      try{
        const choice=await dialog.showMessageBox(window,{type:'warning',defaultId:0,cancelId:0,
          buttons:en?['Cancel','Update Workshop']:['取消','确认更新工坊'],
          message:(en?'Replace localized titles and descriptions on Steam item ':'确认覆盖 Steam 条目的多语言标题与介绍？\nID ')+item,
          detail:entries.map(e=>e.lang+' · '+e.title).join('\n')+'\n\n'+(en?'This updates Steam immediately. Files, images and visibility are unchanged.':'将立即提交到 Steam。不会修改模组文件、图片或可见性。')});
        if(choice.response!==1)return en?'Cancelled':'已取消';
        const script=resolve(import.meta.dirname,'../kernel/hio4_steam_text.py');
        const exe=resolve(import.meta.dirname,'../../runtime/python/python.exe');
        return await new Promise((ok,fail)=>{
          const child=spawn(exe,['-I','-B',script],{cwd:dirname(script),windowsHide:true,shell:false});
          let out='';
          child.stdout.on('data',data=>{out+=data.toString()});
          child.on('error',fail);child.stdin.on('error',fail);
          child.on('close',code=>{
            if(code!==0)return fail(Error('Steam API error '+code));
            try{
              const response=JSON.parse(out);
              ok((en?'Submitted languages · ':'已提交语言 · ')+(response.done.join(', ')||'—')+
                (response.error?'\n'+(en?'Stopped · ':'已停止 · ')+response.error:''));
            }catch(err){fail(err)}
          });
          child.stdin.end(JSON.stringify({item,game,entries}));
        });
      }finally{sendingText=false}
    });
    ipcMain.handle('workshop-preview', async (event,kind,file)=>{
      if(event.sender!==window.webContents || event.senderFrame!==window.webContents.mainFrame ||
         typeof file!=='string' || !['image','markdown'].includes(kind))return null;
      const path=kind==='image' && ['zh','en'].includes(file)
        ? join(import.meta.dirname,'../samples',file==='zh'?'thumbnail.png':'thumbnail-en.png') : file;
      if(!path || !/^[a-z]:[\\/]/i.test(path))return null;
      try{
        if(kind==='markdown'){
          if(!/\.(?:md|bbcode|txt)$/i.test(path)||statSync(path).size>1024*1024)return null;
          return new TextDecoder('utf-8',{fatal:true}).decode(await readFile(path));
        }
        if(!/\.(png|jpe?g)$/i.test(path))return null;
        const image=nativeImage.createFromPath(path);
        if(image.isEmpty())return null;
        const {width,height}=image.getSize();
        const scaled=Math.max(width,height)>1200 ? image.resize(width>height?{width:1200}:{height:1200}):image;
        return {url:scaled.toDataURL(),width,height};
      }catch{return null;}
    });
    ipcMain.handle('choose-physical', async(event,kind,currentPath)=>{
      if(event.sender!==window.webContents)return [];
      const current=typeof currentPath==='string'&&currentPath.trim()?resolve(currentPath):'';
      const start=current?(existsSync(current)&&statSync(current).isDirectory()?current:dirname(current)):undefined;
      const en = uiLanguage === 'en';
      const result=await dialog.showOpenDialog(window,{title:kind==='gallery'?(en?'Choose preview images':'选择介绍图'):kind==='cover'?(en?'Choose cover':'选择封面'):kind==='markdown'?(en?'Choose Workshop description':'选择创意工坊说明'):kind==='directory'?(en?'Choose an asset folder':'选择资源目录'):kind==='archive'?(en?'Choose a ZIP archive':'选择 ZIP 压缩包'):(en?'Import model files':'导入物理模型文件'),defaultPath:start,properties:kind==='directory'?['openDirectory']:['animations','declarations','resources','gallery'].includes(kind)?['openFile','multiSelections']:['openFile'],filters:['cover','gallery'].includes(kind)?[{name:'PNG / JPEG',extensions:['png','jpg','jpeg']}]:kind==='markdown'?[{name:'BBCode / Text',extensions:['bbcode','txt','md']}]:kind==='archive'?[{name:en?'ZIP archives':'ZIP 压缩包',extensions:['zip']}]:kind==='animations'?[{name:en?'Animation files':'动画文件',extensions:['anim']}]:kind==='declarations'?[{name:en?'Entity and pdxmesh declarations':'Entity 和 pdxmesh 声明',extensions:['asset','gfx']}]:[{name:en?'Models, textures, and declarations':'模型、贴图和声明',extensions:['txt', 'mesh','asset','gfx','anim','dds','tga','png','jpg','jpeg','obj','glb','gltf','mtl','bin']}]});
      return result.canceled?[]:result.filePaths;
    });
    ipcMain.on('title-theme', (event, dark) => {
      if (event.sender !== window.webContents || typeof dark !== 'boolean') return;
      window.setTitleBarOverlay({ color: dark ? '#292929' : '#f5f5f5', symbolColor: dark ? '#ffffff' : '#242424', height: 36 });
    });
    window.webContents.setWindowOpenHandler(() => ({ action: 'deny' }));
    window.webContents.on('will-navigate', (event, url) => {
      if (new URL(url).origin !== origin) event.preventDefault();
    });
    window.webContents.session.setPermissionRequestHandler((_contents, _permission, callback) => callback(false));
    window.once('ready-to-show', () => window.show());
    await window.loadURL(origin);
  }).catch(error => {
    dialog.showErrorBox(uiLanguage === 'en' ? 'HIO4 could not start' : 'HIO4 启动失败', String(error));
    app.quit();
  });
  app.on('window-all-closed', () => app.quit());
  app.on('before-quit', () => server?.close());
}
