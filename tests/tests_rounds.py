# Tur kuralları: 4 oyuncu (A,C Turuncu · B,D Mavi) + tur ortası katılan E
import sys, math, time
from playwright.sync_api import sync_playwright
import harness
from harness import Touch, st, center, RTC_STUB
results=[]
def check(name,ok,detail): results.append(ok); print(('PASS' if ok else 'FAIL'),name,'::',detail,flush=True)
def wait_until(fn,timeout=8000,step=150,pg=None):
    t=time.time()
    while (time.time()-t)*1000<timeout:
        v=fn()
        if v: return v
        pg.wait_for_timeout(step)
    return fn()
with sync_playwright() as p:
    b=p.chromium.launch(); ctx=b.new_context(viewport={'width':737,'height':287},is_mobile=True,has_touch=True); errs=[]
    def route(r):
        u=r.request.url
        if 'three' in u and u.endswith('.js'): r.fulfill(path='three_stub.js',content_type='text/javascript')
        elif 'peerjs' in u: r.fulfill(path='peer_stub.js',content_type='text/javascript')
        elif u.startswith('https://game.test/'): r.fulfill(body=harness.html,content_type='text/html')
        else: r.abort()
    ctx.route('**/*',route)
    def mk(name):
        pg=ctx.new_page(); pg.add_init_script(RTC_STUB); pg.on('pageerror',lambda e,n=name: errs.append(f'{n}: {e}'))
        pg.goto('https://game.test/Strike_Zone/'); pg.fill('#name',name); return pg
    A=mk('Ahmet'); A.wait_for_timeout(300); A.click('#create'); A.wait_for_timeout(300); code=st(A)['roomCode']
    hp=lambda: {q['id']:q for q in A.evaluate('window.__t.host.players()')}
    check('Tek takım varken ısınma',st(A)['ph']=='warmup',f"aşama={st(A)['ph']}")
    def join(pg):
        pg.fill('#code',code); pg.click('#join'); return wait_until(lambda: st(pg)['playing'],5000,150,pg)
    B=mk('Burak'); join(B); wait_until(lambda: st(A)['ph']=='live',3000,100,A)
    s=st(A); P=hp()
    check('İki takım olunca tur 1 başlar',s['ph']=='live' and s['rn']==1,f"aşama={s['ph']}, tur={s['rn']}")
    xa=[q for q in P.values() if q['team']=='O'][0]['x']; xb=[q for q in P.values() if q['team']=='B'][0]['x']
    check('Takımlar haritanın iki ucunda doğar',xa<3 and xb>17,f"Turuncu x={xa}, Mavi x={xb}")
    C=mk('Cem'); join(C); D=mk('Deniz'); join(D); A.wait_for_timeout(300)
    # Tur ortası katılan: tur bitene kadar izler. 4 kişiyi aynı anda başlatmak için turu bitirip yeni turu bekle.
    A.evaluate("window.__t.host.timeout()"); wait_until(lambda: st(A)['ph']=='end',2000,100,A)
    rw=st(A)['rw']; sc0=st(A)['sc']
    check('Süre dolunca tur berabere biter',rw is None and sc0=={'O':0,'B':0},f"kazanan={rw}, skor={sc0}")
    wait_until(lambda: st(A)['ph']=='live',6000,150,A); s=st(A); P=hp()
    spawn={i:(round(q['x'],2),round(q['z'],2)) for i,q in P.items()}
    teams={i:q['team'] for i,q in P.items()}
    check('Yeni turda 4 oyuncu da canlı',s['rn']==2 and all(q['alive'] for q in P.values()) and len(P)==4,f"tur={s['rn']}, canlı={[q['alive'] for q in P.values()]}, takımlar={sorted(teams.values())}")
    check('Her oyuncunun ayrı doğuş noktası var',len(set(spawn.values()))==4,f"noktalar={sorted(spawn.values())}")
    bid,did=[i for i,t in teams.items() if t=='B']; aid=st(A)['myId']
    def kill(target):
        # Atıcıyı hedefin 4 birim önündeki açık alana koy, hedefe bakarak 4 gövde atışı yap (tek adımda)
        q=hp()[target]; tz=q['z']; pt=math.atan2(1.0-1.6,4)
        sz,yaw=(tz-4,math.pi) if tz>6 else (tz+4,0)
        A.evaluate(f"(()=>{{const h=window.__t.host; h.setView({yaw},{pt}); h.place('{aid}',{q['x']},{sz},{yaw},{pt}); for(let i=0;i<4;i++) h.shoot('{aid}');}})()")
    # B'yi öldür: tur sürer, B ölü kalır (ısınmadaki 3 sn yeniden doğma yok)
    A.evaluate(f"(()=>{{const pl=window.__t.host; pl.place('{did}',12.5,10.5,0,0);}})()")
    kill(bid); A.wait_for_timeout(200)
    check('Oyuncu ölünce tur devam eder',not hp()[bid]['alive'] and st(A)['ph']=='live',f"B canlı={hp()[bid]['alive']}, aşama={st(A)['ph']}")
    A.wait_for_timeout(3600)
    check('Ölen oyuncu tur bitene kadar ölü kalır (3,6 sn sonra)',not hp()[bid]['alive'],f"B canlı={hp()[bid]['alive']}")
    Bs=st(B); B.wait_for_timeout(200)
    check('Ölü oyuncunun ekranı turun sürdüğünü bilir',Bs['playing'] and Bs['ph']=='live' and not [q for q in hp().values() if q['id']==bid][0]['alive'],f"B aşaması {Bs['ph']}")
    # Tur ortası katılan E
    E=mk('Ece'); join(E); A.wait_for_timeout(400); eid=st(E)['myId']
    check('Tur ortasında katılan sonraki tura kadar izler',not hp()[eid]['alive'],f"E canlı={hp()[eid]['alive']}, takım={hp()[eid]['team']}")
    # D'yi öldür: Mavi takım tükenir → Turuncu turu kazanır
    sp_before={i:q['sp'] for i,q in hp().items()}
    kill(did); wait_until(lambda: st(A)['ph']=='end',2000,100,A); s=st(A)
    check('Bir takımın hepsi ölünce tur biter, rakip kazanır',s['ph']=='end' and s['rw']=='O' and s['sc']['O']==1,f"aşama={s['ph']}, kazanan={s['rw']}, skor={s['sc']}")
    # Oyuncuları dağıt, yeni turda herkes kendi başlangıç noktasına dönmeli
    A.evaluate(f"window.__t.host.place('{st(C)['myId']}',9.5,4.5,0,0)")
    wait_until(lambda: st(A)['ph']=='live',6000,150,A); P=hp(); s=st(A)
    back=all((round(P[i]['x'],2),round(P[i]['z'],2))==spawn[i] for i in spawn)
    check('Yeni tur: herkes ilk doğduğu yerden canlı başlar',s['rn']==3 and back and all(q['alive'] for q in P.values()),f"tur={s['rn']}, başlangıç noktaları aynı={back}, E canlı={P[eid]['alive']}")
    B.wait_for_timeout(300); by=st(B)['myYaw']
    check('Yeniden doğan oyuncu rakip tarafa bakar',abs(by-math.pi/2)<0.01,f"Mavi B bakış {by:.2f} rad (beklenen {math.pi/2:.2f})")
    # Mavi takımın hepsi ayrılırsa ısınmaya dönülür
    for pg in (B,D):
        T=Touch(pg,ctx.new_cdp_session(pg)); mx,my=center(pg,'#tbMenu'); T.tap(1,mx,my); pg.wait_for_timeout(200); ex,ey=center(pg,'#mExit'); T.tap(1,ex,ey); pg.wait_for_timeout(200)
    blue=[q for q in hp().values() if q['team']=='B']
    if blue:   # E Mavi olabilir
        T=Touch(E,ctx.new_cdp_session(E)); mx,my=center(E,'#tbMenu'); T.tap(1,mx,my); E.wait_for_timeout(200); ex,ey=center(E,'#mExit'); T.tap(1,ex,ey)
    ok=wait_until(lambda: st(A)['ph']=='warmup',3000,150,A)
    check('Rakip takım boşalınca ısınmaya dönülür',bool(ok),f"aşama={st(A)['ph']}")
    check('Sayfa hatası yok',not errs,'; '.join(errs[:3]) or 'yok')
    b.close()
print(f"\nSONUÇ: {sum(results)}/{len(results)} geçti")
