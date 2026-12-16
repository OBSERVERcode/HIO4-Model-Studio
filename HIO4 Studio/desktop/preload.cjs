const { contextBridge, ipcRenderer, webUtils } = require('electron');
contextBridge.exposeInMainWorld('desktopTheme', { setDark: dark => ipcRenderer.send('title-theme', !!dark) });
contextBridge.exposeInMainWorld('desktopLanguage', {
  load: () => ipcRenderer.invoke('load-ui-language'),
  save: language => ipcRenderer.invoke('save-ui-language', language),
});
contextBridge.exposeInMainWorld('physicalFiles',{choose:(kind,currentPath)=>ipcRenderer.invoke('choose-physical',kind,currentPath),pathFor:file=>webUtils.getPathForFile(file)});

contextBridge.exposeInMainWorld('workshopPreview',(kind,file)=>ipcRenderer.invoke('workshop-preview',kind,file));

contextBridge.exposeInMainWorld('submitWorkshopText',(item,game,entries)=>ipcRenderer.invoke('workshop-submit-text',item,game,entries));
