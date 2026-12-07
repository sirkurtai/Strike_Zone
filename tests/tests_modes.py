# Ateş modları: platform varsayılanı, eski ayar dönüşümü, otomatik ateş (2 oyuncu)
import math, time
from playwright.sync_api import sync_playwright
import harness
from harness import st, RTC_STUB
results=[]
def check(n,ok,d): results.append(ok); print(('PASS' if ok else 'FAIL'),n,'::',d,flush=True)
IPHONE='Mozilla/5.0 (iPhone; CPU iPhone OS 18_7 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/26.6.2 Mobile/15E148 Safari/604.1'
ANDROID='Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36'
def route(r):
    u=r.request.url
    if 'three' in u and u.endswith('.js'): r.fulfill(path='three_stub.js',content_type='text/javascript')
    elif 'peerjs' in u: r.fulfill(path='peer_stub.js',content_type='text/javascript')
    elif u.startswith('https://game.test/'): r.fulfill(body=harness.html,content_type='text/html')
    else: r.abort()
with sync_playwright() as p:
    b=p.chromium.launch(); errs=[]
    def ctxp(ua,storage=None):
        c=b.new_context(viewport={'width':737,'height':287},is_mobile=True,has_touch=True,user_agent=ua); c.route('**/*',route)
        pg=c.new_page(); pg.add_init_script(RTC_STUB)
        if storage: pg.add_init_script(f"if(!sessionStorage.getItem('x')){{localStorage.setItem('sz_cfg','{storage}'); sessionStorage.setItem('x','1');}}")
        pg.on('pageerror',lambda e: errs.append(str(e))); pg.goto('https://game.test/Strike_Zone/'); pg.wait_for_timeout(250); return c,pg
    c,pg=ctxp(IPHONE); check('iPhone yeni kurulum: Otomatik ateş',st(pg)['cfg']['mode']=='auto',f"mod={st(pg)['cfg']['mode']}"); c.close()
    c,pg=ctxp(ANDROID); check('Android yeni kurulum: Sert basış',st(pg)['cfg']['mode']=='press',f"mod={st(pg)['cfg']['mode']}"); c.close()
    c,pg=ctxp(IPHONE,'{"aim":1.2,"adj":0,"map":{"c":5,"r":2,"t":[57,81,81,81,57,57,81,81,81,57]}}')
    s=st(pg)['cfg']; check('iPhone eski kayıt: Otomatik, kalibrasyon ve nişan hızı korunur',s['mode']=='auto' and s['aim']==1.2 and s['map'] is not None,f"{s}"); c.close()
    c,pg=ctxp(ANDROID,'{"aim":1,"adj":-2,"map":null}')
    s=st(pg)['cfg']; check("Eski 'Dokunmak yeter' ayarı modlara taşınır",s['mode']=='touch' and s['adj']==0,f"{s}"); c.close()
    # Otomatik ateş: A (oda kuran, Otomatik) ve B
    ctx=b.new_context(viewport={'width':737,'height':287},is_mobile=True,has_touch=True,user_agent=IPHONE); ctx.route('**/*',route)
    def mk():
        pg=ctx.new_page(); pg.add_init_script(RTC_STUB); pg.on('pageerror',lambda e: errs.append(str(e))); pg.goto('https://game.test/Strike_Zone/'); pg.wait_for_timeout(250); return pg
    A=mk(); A.click('#create'); A.wait_for_timeout(300); code=st(A)['roomCode']
    B=mk(); B.fill('#code',code); B.click('#join'); B.wait_for_timeout(900)
    aid,bid=st(A)['myId'],st(B)['myId']
    B.evaluate("window.__t.host.setCfg({mode:'press'})")      # B kendiliğinden ateş etmesin (yalnız A test ediliyor)
    def wait_live(): 
        t=time.time()
        while time.time()-t<8 and st(A)['ph']!='live': A.wait_for_timeout(150)
    def hpB(): return [q for q in A.evaluate('window.__t.host.players()') if q['id']==bid][0]
    def aim(ax,az,yaw,pitch,bx,bz):
        A.evaluate(f"(()=>{{const h=window.__t.host; h.setView({yaw},{pitch}); h.place('{aid}',{ax},{az},{yaw},{pitch}); h.place('{bid}',{bx},{bz},{math.pi/2},0);}})()")
    # 1) hedef yok (düşmana bakmıyor)
    wait_live()
    aim(2.5,4.5,-math.pi/2+0.6,0,8.5,4.5); A.wait_for_timeout(500); s0=st(A)['shotSeq']; A.wait_for_timeout(500)
    check('Düşmana bakmıyorken ateş yok',st(A)['shotSeq']==s0 and not A.evaluate('window.__t.cross()'),f"atış farkı {st(A)['shotSeq']-s0}")
    # 2) nişangah düşmanda → kısa gecikmeyle ateş
    wait_live()
    s0=st(A)['shotSeq']; aim(2.5,4.5,-math.pi/2,math.atan2(1.0-1.6,6),8.5,4.5); A.wait_for_timeout(120)
    early=st(A)['shotSeq']-s0; cross=A.evaluate('window.__t.cross()'); A.wait_for_timeout(500); late=st(A)['shotSeq']-s0; hp=hpB()
    check('Nişangah düşmana gelince kendiliğinden ateş (0,15 sn gecikmeyle)',cross and early==0 and late>=2 and hp['hp']<100,f"nişangah kırmızı={cross}, ilk 0,12 sn atış={early}, 0,6 sn'de atış={late}, B can={hp['hp']}")
    # 3) duvar arkasındaki düşmana ateş etmez
    wait_live()
    aim(1.5,2.5,-math.pi/2,0,6.5,2.5); A.wait_for_timeout(400); s0=st(A)['shotSeq']; A.wait_for_timeout(500)
    check('Duvar arkasındaki düşmana ateş etmez',st(A)['shotSeq']==s0 and not A.evaluate('window.__t.cross()'),f"atış farkı {st(A)['shotSeq']-s0}")
    # 4) Sert basış modunda nişangah kırmızı olur ama kendiliğinden ateş etmez
    wait_live(); A.evaluate("window.__t.host.setCfg({mode:'press'})"); aim(2.5,4.5,-math.pi/2,0,8.5,4.5); A.wait_for_timeout(400); s0=st(A)['shotSeq']; A.wait_for_timeout(400)
    check('Sert basış modunda kendiliğinden ateş yok (nişangah yine kırmızı)',st(A)['shotSeq']==s0 and A.evaluate('window.__t.cross()'),f"atış farkı {st(A)['shotSeq']-s0}")
    check('Sayfa hatası yok',not errs,'; '.join(errs[:3]) or 'yok')
    b.close()
print(f"\nSONUÇ: {sum(results)}/{len(results)} geçti")
