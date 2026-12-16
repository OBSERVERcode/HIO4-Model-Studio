"""Optional, confirmed desktop-only metadata update. No mod content or visibility changes."""
import ctypes as c
import json, hashlib, os, sys, time
from pathlib import Path

APP=394360
# The known HOI4 Steamworks 1.46 binary uses the 013/009 flat interfaces.
# Never load arbitrary libraries from a project or downloaded mod.
DLL_SHA='f1eb582e607a1e43cdb1654bfb7cb29ad46f6728b3fb89a14f7727e0e8daab69'
I,U,Q,P,S,B=c.c_int32,c.c_uint32,c.c_uint64,c.c_void_p,c.c_char_p,c.c_bool

class Result(c.Structure):
    _fields_=[('result',I),('agreement',B),('item',Q)]

def validated(data):
    item=int(data['item'])
    if not 0<item<2**64-1:raise ValueError('Invalid Workshop item ID')
    entries=[]
    seen=set()
    for row in data['entries']:
        lang={'en':'english','zh':'schinese'}.get(row['lang'],row['lang'])
        title=row['title'].strip().encode()
        text=row['description'].strip().encode()
        if not lang.isascii() or not lang.isalpha() or lang in seen or b'\0' in title+text or not 0<len(title)<129 or not 0<len(text)<8000:
            raise ValueError(lang+' · 检查标题和介绍长度 / Check title and description length')
        seen.add(lang)
        entries.append((lang.encode(),title,text))
    if not entries:raise ValueError('No translations')
    return item,entries

def submit_one(fn,ugc,utils,item,entry):
    lang,title,body=entry
    handle=fn('ISteamUGC_StartItemUpdate',Q,P,U,Q)(ugc,APP,item)
    if handle==2**64-1:raise RuntimeError('Invalid update handle')
    for key,val in [('UpdateLanguage',lang),('Title',title),('Description',body)]:
        if not fn('ISteamUGC_SetItem'+key,B,P,Q,S)(ugc,handle,val):raise RuntimeError('SetItem'+key)
    call=fn('ISteamUGC_SubmitItemUpdate',Q,P,Q,S)(ugc,handle,None)
    if not call:raise RuntimeError('SubmitItemUpdate failed')
    until=time.monotonic()+90
    failed=B()
    while not fn('ISteamUtils_IsAPICallCompleted',B,P,Q,P)(utils,call,c.byref(failed)):
        if time.monotonic()>until:raise RuntimeError('Steam timeout · 请核对工坊页面')
        time.sleep(.2)
    result=Result()
    if failed.value or not fn('ISteamUtils_GetAPICallResult',B,P,Q,P,I,I,P)(utils,call,c.byref(result),c.sizeof(result),3404,c.byref(failed)) or failed.value:
        raise RuntimeError('Steam result unavailable')
    if result.result!=1 or result.item!=item or result.agreement:
        raise RuntimeError('Steam EResult '+str(result.result)+(' · 请接受创意工坊协议 / Accept Workshop agreement' if result.agreement else ''))

def submit(data,done):
    item,entries=validated(data)
    dll=(Path(data['game'])/'steam_api64.dll').resolve(strict=True)
    if hashlib.sha256(dll.read_bytes()).hexdigest()!=DLL_SHA:
        raise ValueError('未验证的 Steam API 版本 / Unsupported Steam API version')
    os.environ['SteamAppId']=str(APP)
    lib=c.CDLL(str(dll),winmode=0x800)
    def fn(name,result,*args):
        f=getattr(lib,'SteamAPI_'+name)
        f.restype=result
        f.argtypes=args
        return f
    if not fn('Init',B)():raise RuntimeError('请启动 Steam 并登录 / Sign in to Steam')
    try:
        lib.SteamClient.restype=P
        client=lib.SteamClient()
        user=fn('GetHSteamUser',I)()
        pipe=fn('GetHSteamPipe',I)()
        if not client or not user or not pipe:raise RuntimeError('Steam unavailable')
        utils=fn('ISteamClient_GetISteamUtils',P,P,I,S)(client,pipe,b'SteamUtils009')
        ugc=fn('ISteamClient_GetISteamUGC',P,P,I,I,S)(client,user,pipe,b'STEAMUGC_INTERFACE_VERSION013')
        if not ugc or not utils or fn('ISteamUtils_GetAppID',U,P)(utils)!=APP:raise RuntimeError('Steam App ID mismatch')
        for entry in entries:
            submit_one(fn,ugc,utils,item,entry)
            done.append(entry[0].decode())
    finally:fn('Shutdown',None)()

if __name__=='__main__':
    done=[]
    try:submit(json.loads(sys.stdin.buffer.read()),done)
    except Exception as exc:print(json.dumps(dict(done=done,error=str(exc))))
    else:print(json.dumps(dict(done=done)))

