# Strike Zone test düzeneği: gerçek HTML + taklit THREE/PeerJS, Chrome dokunmatik olay hattı (CDP)
import sys, json, time, re
from playwright.sync_api import sync_playwright
SRC=sys.argv[1] if len(sys.argv)>1 else '/home/claude/strike_zone_3d.html'
HOOK="""
window.__t={get:()=>({fireId,fireTouch,ptrFire,ptrId,ptrSeen,myYaw,myPitch,recOn,joyId,aimId,view:!!view,
  me:(()=>{const p=players.get(myId);return p?{x:+p.x.toFixed(3),z:+p.z.toFixed(3),fire:p.fire,mx:p.mx,my:p.my}:null})(),
  shotSeq, playing:document.body.classList.contains('playing'), dbg:getComputedStyle(document.getElementById('dbg')).display})};
"""
html=open(SRC,encoding='utf8').read()
i=html.rindex('</script>'); html=html[:i]+HOOK+html[i:]
W,H=737,287
def run(tests):
    res=[]
    with sync_playwright() as p:
        b=p.chromium.launch()
        ctx=b.new_context(viewport={'width':W,'height':H},device_scale_factor=3,is_mobile=True,has_touch=True)
        page=ctx.new_page()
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
