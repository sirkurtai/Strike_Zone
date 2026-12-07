# Strike Zone test düzeneği: gerçek HTML + taklit THREE/PeerJS, Chrome dokunmatik olay hattı (CDP)
import sys, json, time, re
from playwright.sync_api import sync_playwright
SRC=sys.argv[1] if len(sys.argv)>1 else '/home/claude/strike_zone_3d.html'
HOOK="""
window.__t={get:()=>({fireId,fireTouch,ptrFire,ptrId,ptrSeen,myYaw,myPitch,recOn,joyId,aimId,view:!!view,
  me:(()=>{const p=players.get(myId);return p?{x:+p.x.toFixed(3),z:+p.z.toFixed(3),fire:p.fire,mx:p.mx,my:p.my}:null})(),
  shotSeq, playing:document.body.classList.contains('playing'), dbg:getComputedStyle(document.getElementById('dbg')).display,
  n:players.size, viewN:view?view.pl.length:0, myId, roomCode, netKey:(typeof netKey!=='undefined'?netKey:null), lan:[...lanRooms.values()].map(r=>r.code), sfx:{...sfx},
  meshes:[...meshes].map(([id,m])=>({id,x:+m.g.position.x.toFixed(3),z:+m.g.position.z.toFixed(3),vis:m.g.visible,leg:+m.legL.rotation.x.toFixed(3),tag:m.tag.visible,tilt:+m.g.rotation.x.toFixed(3),arm:+m.arms.rotation.x.toFixed(3)})),
  vm:vm.visible, vmKick, myHitT, netKeys:(typeof netKeys!=='undefined'?netKeys:null), lanTag:(typeof lanTag==='function'?lanTag():''), status:document.getElementById('status').textContent, diag:(document.getElementById('lanDiag')||{}).textContent||'', menu:document.getElementById('menu')?document.getElementById('menu').classList.contains('open'):null, settings:document.getElementById('settings')?document.getElementById('settings').classList.contains('open'):null, cfg:(typeof cfg!=='undefined'?JSON.parse(JSON.stringify(cfg)):null), PTR_FIRE, ph:view?view.ph:null, rn:view?view.rn:null, sc:view?view.sc:null, rw:view?view.rw:null, calK:(typeof K!=='undefined'?{phase:K.phase,map:K.map,weak:K.weak}:null), calOpen:!!(document.getElementById('calib')&&document.getElementById('calib').classList.contains('open')), calStep:(document.getElementById('calStep')||{}).textContent||''})};
window.__t.host={players:()=>[...players.values()].map(p=>({id:p.id,team:p.team,x:p.x,z:p.z,hp:p.hp,alive:p.alive,slot:p.slot,sp:p.sp})), phase:()=>({phase,roundNo,scores:{...scores}}), timeout:()=>{roundEndsAt=now();},
  place:(id,x,z,yaw,pitch)=>{const p=players.get(id); p.x=x; p.z=z; p.yaw=yaw; p.pitch=pitch; p.alive=true; p.hp=HP;},
  shoot:(id)=>{const p=players.get(id); shoot(p,now());},
  setInput:(id,mx,my)=>{const p=players.get(id); p.mx=mx; p.my=my;},
  setView:(y,pt)=>{myYaw=y; myPitch=pt;},
  setCfg:(o)=>{Object.assign(cfg,o); saveCfg();}};
window.__t.cross=()=>crossEl.classList.contains('on');
window.__t.dbgAuto=()=>({ph:view&&view.ph, yaw:myYaw, pitch:myPitch, me:view&&view.pl.find(p=>p.id===myId), last:lastPls&&lastPls.map(q=>({id:q.id.slice(0,6),tm:q.tm,x:q.x,z:q.z,al:q.al})), onT:autoTargetNow(), mode:cfg.mode, playing:document.body.classList.contains('playing')});
"""
html=open(SRC,encoding='utf8').read()
i=html.rindex('</script>'); html=html[:i]+HOOK+html[i:]
W,H=737,287
RTC_STUB="""window.RTCPeerConnection=class{constructor(){this.onicecandidate=null;} createDataChannel(){return {};} createOffer(){return Promise.resolve({});}
 setLocalDescription(){ setTimeout(()=>{ const ip=window.__fakeIP||'203.0.113.7';
   this.onicecandidate&&this.onicecandidate({candidate:{candidate:'candidate:1 1 udp 2122260223 192.168.1.20 50000 typ host generation 0'}});
   if(ip!=='none') this.onicecandidate&&this.onicecandidate({candidate:{candidate:'candidate:2 1 udp 1677729535 '+ip+' 54321 typ srflx raddr 0.0.0.0 rport 0 generation 0'}});
   if(window.__fakeIP6) this.onicecandidate&&this.onicecandidate({candidate:{candidate:'candidate:3 1 udp 1677729535 '+window.__fakeIP6+' 54322 typ srflx raddr :: rport 0 generation 0'}});
   this.onicecandidate&&this.onicecandidate({candidate:null}); },20); return Promise.resolve(); } close(){} };"""
def run(tests):
    res=[]
    with sync_playwright() as p:
        b=p.chromium.launch()
        ctx=b.new_context(viewport={'width':W,'height':H},device_scale_factor=3,is_mobile=True,has_touch=True)
        page=ctx.new_page(); page.add_init_script(RTC_STUB)
        errors=[]; navs=[]
        page.on('pageerror',lambda e: errors.append(str(e)))
        page.on('console',lambda m: errors.append('console.'+m.type+': '+m.text) if m.type=='error' else None)
        def route(r):
            u=r.request.url
            if 'three' in u and u.endswith('.js'): r.fulfill(path='three_stub.js',content_type='text/javascript')
            elif 'peerjs' in u: r.fulfill(path='peer_stub.js',content_type='text/javascript')
            elif u.startswith('https://game.test/'):
                if '?v=' in u: navs.append(u)
                r.fulfill(body=html,content_type='text/html')
            else: r.abort()
        page.route('**/*',route)
        page.goto('https://game.test/Strike_Zone/')
        cdp=ctx.new_cdp_session(page)
        T=Touch(page,cdp)
        for name,fn in tests:
            errors.clear()
            try:
                ok,detail=fn(page,T,navs)
            except Exception as e:
                ok,detail=False,'EXC '+repr(e)[:300]
            if errors: detail+=' | HATALAR: '+' ; '.join(errors[:3])
            res.append((name,ok and not errors,detail))
            print(('PASS' if ok and not errors else 'FAIL'),name,'::',detail,flush=True)
        b.close()
    return res
class Touch:
    """Çoklu parmak: aktif noktalar listesi korunur, her olayda tamamı gönderilir."""
    def __init__(s,page,cdp): s.page=page; s.cdp=cdp; s.pts={}; s.seq=100
    def _send(s,typ):
        # Her yeni dokunuşa yeni kimlik (iOS gibi); aynı kimliğin tekrar kullanımı Chrome'da yeni dokunuş sayılmıyor
        pts=[dict(x=v['x'],y=v['y'],radiusX=v['r'],radiusY=v['r'],force=v.get('f',0),id=v['uid']) for k,v in s.pts.items()]
        s.cdp.send('Input.dispatchTouchEvent',{'type':typ,'touchPoints':pts})
    def down(s,i,x,y,r=12): s.seq+=1; s.pts[i]={'x':x,'y':y,'r':r,'uid':s.seq}; s._send('touchStart')
    def move(s,i,x=None,y=None,r=None):
        p=s.pts[i]
        if x is not None: p['x']=x
        if y is not None: p['y']=y
        if r is not None: p['r']=r
        s._send('touchMove')
    def up(s,i):
        del s.pts[i]
        if s.pts: s._send('touchMove')   # kalan noktalar: eksik olan bırakılmış sayılır
        else: s._send('touchEnd')
    def tap(s,i,x,y): s.down(i,x,y); s.page.wait_for_timeout(60); s.up(i)
def st(page): return page.evaluate('window.__t.get()')
def center(page,sel):
    bb=page.locator(sel).bounding_box(); return bb['x']+bb['width']/2, bb['y']+bb['height']/2
