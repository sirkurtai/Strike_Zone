# Çok oyunculu testler: aynı tarayıcıda 4 "telefon". A,B,D aynı modem (aynı dış IP), C başka ağ.
import sys, math, time
from playwright.sync_api import sync_playwright
import harness
from harness import Touch, st, center, RTC_STUB
SRC=sys.argv[1] if len(sys.argv)>1 else '/home/claude/strike_zone_3d.html'
results=[]
def check(name,ok,detail):
    results.append(ok); print(('PASS' if ok else 'FAIL'),name,'::',detail,flush=True)
def lan_codes(pg): return st(pg)['lan']
def wait_until(fn,timeout=8000,step=200,pg=None):
    t=time.time()
    while (time.time()-t)*1000<timeout:
        v=fn()
        if v: return v
        pg.wait_for_timeout(step)
    return fn()
with sync_playwright() as p:
    b=p.chromium.launch(); ctx=b.new_context(viewport={'width':737,'height':287},is_mobile=True,has_touch=True)
    errs=[]
    def route(r):
        u=r.request.url
        if 'three' in u and u.endswith('.js'): r.fulfill(path='three_stub.js',content_type='text/javascript')
        elif 'peerjs' in u: r.fulfill(path='peer_stub.js',content_type='text/javascript')
        elif u.startswith('https://game.test/'): r.fulfill(body=harness.html,content_type='text/html')
        else: r.abort()
    ctx.route('**/*',route)
    def mk(name,ip,extra=''):
        pg=ctx.new_page(); pg.add_init_script(RTC_STUB); pg.add_init_script(f"window.__fakeIP='{ip}';{extra}")
        pg.on('pageerror',lambda e,n=name: errs.append(f'{n}: {e}'))
        pg.goto('https://game.test/Strike_Zone/'); pg.fill('#name',name); return pg
    A=mk('Ahmet','198.51.100.10'); B=mk('Burak','198.51.100.10'); C=mk('Cem','203.0.113.99')
    A.wait_for_timeout(300)
    # 1) Oda kurulunca aynı ağdaki lobi görür, başka ağ görmez
    A.click('#create'); A.wait_for_timeout(300); code=st(A)['roomCode']
    seen=wait_until(lambda: code in lan_codes(B),9000,250,B)
    check('Lobide açık oda görünür',bool(seen),f"A odası {code}; B listesi {lan_codes(B)}")
    vc=wait_until(lambda: code in lan_codes(C),9000,250,C)
    check('Dış IP farklı/değişken olsa da oda görünür (operatör adres havuzu)',bool(vc),f"C (farklı dış IP) listesi {lan_codes(C)}")
    row=B.locator('.lanRow').first.inner_text().replace('\n',' | ')
    check('Liste satırı: kuran + oyuncu sayısı + Katıl',('Ahmet' in row and '1/10' in row and 'Katıl' in row),row)
    # 2) Katıl düğmesi
    B.locator(f'.lanRow button[data-code="{code}"]').click()
    ok=wait_until(lambda: st(B)['playing'] and st(A)['n']==2 and st(B)['viewN']==2,5000,150,B)
    teams={pp['id'][:8]:pp['team'] for pp in A.evaluate('window.__t.host.players()')}
    check('Katıl ile odaya girilir',bool(ok),f"B oyunda={st(B)['playing']}, A oyuncu sayısı={st(A)['n']}, takımlar={list(teams.values())}")
    # 3) Birbirlerini görme: model, düşman ismi gizli
    aid,bid=st(A)['myId'],st(B)['myId']
    B.wait_for_timeout(300)
    mA_onB=[m for m in st(B)['meshes'] if m['id']==aid]; mB_onA=[m for m in st(A)['meshes'] if m['id']==bid]
    check('Rakip modeli görünür, kendi modeli gizli',bool(mA_onB and mA_onB[0]['vis'] and mB_onA and mB_onA[0]['vis'] and not [m for m in st(B)['meshes'] if m['id']==bid][0]['vis']),
          f"B'de A görünür={mA_onB and mA_onB[0]['vis']}, A'da B görünür={mB_onA and mB_onA[0]['vis']}")
    check('Düşman isim etiketi gizli',mA_onB[0]['tag']==False and mB_onA[0]['tag']==False,f"B'de A etiketi={mA_onB[0]['tag']}, A'da B etiketi={mB_onA[0]['tag']}")
    # 4) Hareket: A koşar → B'de yumuşak hareket + bacak animasyonu + ayak sesi
    TA=Touch(A,ctx.new_cdp_session(A))
    A.evaluate(f"window.__t.host.place('{bid}',15.5,1.5,Math.PI/2,0)")
    A.evaluate("window.__t.host.setView(-Math.PI/2,0)")                 # A +x yönüne bakar
    A.evaluate(f"window.__t.host.place('{aid}',2.5,7.5,-Math.PI/2,0)")   # açık sıra (z=7.5)
    B.wait_for_timeout(400); s0=st(B)['sfx']['steps']
    TA.down(5,150,150); TA.move(5,150,100)                              # gerçek joystick: tam ileri (koşu)
    xs=[]; legs=[]
    for i in range(30):
        mm=[m for m in st(B)['meshes'] if m['id']==aid][0]; xs.append(mm['x']); legs.append(abs(mm['leg'])); B.wait_for_timeout(16)
    B.wait_for_timeout(1000); TA.up(5); B.wait_for_timeout(700)
    s1=st(B)['sfx']['steps']; idle=abs([m for m in st(B)['meshes'] if m['id']==aid][0]['leg'])
    distinct=len(set(xs)); mono=all(xs[i+1]>=xs[i]-1e-6 for i in range(len(xs)-1)); steps=[xs[i+1]-xs[i] for i in range(len(xs)-1)]
    check('Uzak oyuncu akıcı hareket eder (ara değer)',distinct>=20 and mono and xs[-1]-xs[0]>0.8,f"30 karede {distinct} farklı konum, {xs[0]:.2f}→{xs[-1]:.2f}, en büyük adım {max(steps):.3f}")
    check('Yürüme animasyonu: koşarken bacak sallanır, durunca durur',max(legs)>0.3 and idle<0.05,f"bacak açısı en fazla {max(legs):.2f} rad, durunca {idle:.3f}")
    check('Koşu ayak sesi duyulur (saniyede ~3 adım)',4<=s1-s0<=8,f"yaklaşık 1,5 sn koşuda B'de {s1-s0} adım sesi")
    A.evaluate(f"window.__t.host.place('{aid}',2.5,7.5,-Math.PI/2,0)"); B.wait_for_timeout(400)
    x0=[m for m in st(B)['meshes'] if m['id']==aid][0]['x']; s2=st(B)['sfx']['steps']
    TA.down(5,150,150); TA.move(5,150,128); B.wait_for_timeout(1000); TA.up(5); B.wait_for_timeout(400)   # joystick az itilmiş: yavaş yürü
    s3=st(B)['sfx']['steps']; x1=[m for m in st(B)['meshes'] if m['id']==aid][0]['x']
    check('Yavaş yürüyüş sessiz (CS gibi)',s3-s2==0 and x1-x0>0.5,f"yavaş yürürken {s3-s2} adım sesi, {x1-x0:.2f} birim yürüdü")
    # 5) Atış: kafa = tek mermi, gövde = 34, ıska
    def setup(): 
        A.evaluate(f"window.__t.host.place('{aid}',2.5,4.5,-Math.PI/2,0)"); A.evaluate(f"window.__t.host.place('{bid}',8.5,4.5,Math.PI/2,0)")
    def fire_at(yaw,pitch):   # A'nın bakışını ayarla ve aynı anda ateş et (giriş döngüsü araya giremez)
        A.evaluate(f"(()=>{{window.__t.host.setView({yaw},{pitch}); window.__t.host.place('{aid}',2.5,4.5,{yaw},{pitch}); window.__t.host.shoot('{aid}');}})()")
    def hpB(): return [q for q in A.evaluate('window.__t.host.players()') if q['id']==bid][0]
    def wait_live(pg,timeout=7000): return wait_until(lambda: st(pg)['ph']=='live',timeout,150,pg)
    wait_live(A); setup(); fire_at(-math.pi/2,0); A.wait_for_timeout(100); hs=hpB()
    check('Kafadan vuruş 80 hasar (tek başına öldürmez)',hs['hp']==20 and hs['alive'],f"B can={hs['hp']}, canlı={hs['alive']}")
    fire_at(-math.pi/2,math.atan2(1.0-1.6,6)); A.wait_for_timeout(120); k=hpB()
    A.wait_for_timeout(450); tilt=[m for m in st(A)['meshes'] if m['id']==bid][0]['tilt']
    check('Kafa + gövde öldürür, ölen yere düşer',(not k['alive']) and tilt>1.2,f"B canlı={k['alive']}, A ekranında B'nin eğimi {tilt:.2f} rad")
    rn0=st(A)['rn']; ok=wait_live(A,7000)
    check('1v1: ölüm turu bitirir, yeni tur başlar',bool(ok) and st(A)['rn']==rn0+1 and st(A)['sc']['O']>=1,f"tur {rn0}→{st(A)['rn']}, skor {st(A)['sc']}")
    setup(); B.wait_for_timeout(400)
    fire_at(-math.pi/2,math.atan2(1.0-1.6,6)); A.wait_for_timeout(120); body=hpB()
    B.wait_for_timeout(250); vign=st(B)['myHitT']
    check('Gövdeden vuruş 25 hasar + vurulan ekranında kırmızı uyarı',body['hp']==75 and vign>0,f"B can={body['hp']}, B ekran uyarısı zamanı={vign:.1f}")
    for i in range(3): fire_at(-math.pi/2,math.atan2(1.0-1.6,6))
    A.wait_for_timeout(100); b4=hpB()
    check('Gövdeye 4 mermi öldürür',not b4['alive'],f"4 gövde vuruşundan sonra B canlı={b4['alive']}")
    wait_live(A,7000); setup(); fire_at(-math.pi/2+0.25,0); A.wait_for_timeout(100)
    check('Iska hasar vermez',hpB()['hp']==100,f"B can={hpB()['hp']}")
    A.wait_for_timeout(400); k0=st(A)['vmKick']; fire_at(-math.pi/2+0.25,0); A.wait_for_timeout(60); k1=st(A)['vmKick']
    check('Kendi silahın görünür ve ateşte geri teper',st(A)['vm'] and k1>0.01,f"silah görünür={st(A)['vm']}, geri tepme {k0:.3f}→{k1:.3f}")
    # 6) Aynı ağda ikinci oda da listelenir (2. işaret yuvası)
    D=mk('Deniz','198.51.100.10'); D.wait_for_timeout(200); D.click('#create'); D.wait_for_timeout(400); code2=st(D)['roomCode']
    B2=ctx.new_page(); B2.add_init_script(RTC_STUB); B2.add_init_script("window.__fakeIP='198.51.100.10'"); B2.goto('https://game.test/Strike_Zone/')
    both=wait_until(lambda: code in lan_codes(B2) and code2 in lan_codes(B2),9000,250,B2)
    check('Aynı ağda iki oda birlikte listelenir',bool(both),f"liste {lan_codes(B2)} (beklenen {code}, {code2})")
    # 7) Ayrılınca liste güncellenir
    T=Touch(B,ctx.new_cdp_session(B)); mx,my=center(B,'#tbMenu'); T.tap(1,mx,my); B.wait_for_timeout(200); ex,ey=center(B,'#mExit'); T.tap(1,ex,ey); B.wait_for_timeout(300)
    back=wait_until(lambda: (not st(B)['playing']) and st(A)['n']==1,4000,150,B)
    check('Oyuncu çıkınca menüye döner, oda 1 kişiye iner',bool(back),f"B menüde={not st(B)['playing']}, A oyuncu sayısı={st(A)['n']}")
    Dt=Touch(D,ctx.new_cdp_session(D)); mx,my=center(D,'#tbMenu'); Dt.tap(1,mx,my); D.wait_for_timeout(200); dx,dy=center(D,'#mExit'); Dt.tap(1,dx,dy)
    gone=wait_until(lambda: code2 not in lan_codes(B2),16000,500,B2)
    check('Kapanan oda listeden düşer',bool(gone) and code in lan_codes(B2),f"liste {lan_codes(B2)}")
    # 8) Gerçekçi arızalar
    check('Oda kuranda "listede görünür" göstergesi',('listede görünür' in st(A)['lanTag']),st(A)['lanTag'])
    check('Lobide sunucu durumu satırı',('Sunucuya bağlı' in st(B)['diag']),st(B)['diag'])
    E=mk('Ece','198.51.100.10','window.__noP2P=true')
    vis=wait_until(lambda: code in lan_codes(E),9000,250,E)
    check('Doğrudan bağlantı ENGELLİYKEN oda yine listede görünür',bool(vis),f"E listesi {lan_codes(E)} (eşleştirme sunucusu üzerinden)")
    E.locator(f'.lanRow button[data-code="{code}"]').click(); E.wait_for_timeout(500); s1=st(E)['status']
    E.wait_for_timeout(12500); s2=st(E)
    check('Bağlanamayınca 12 sn sonra açık hata ve menüye dönüş',(not s2['playing']) and 'bağlanılamadı' in s2['status'] and st(A)['n']==1,f"önce '{s1}' → sonra '{s2['status'][:60]}…', menüde={not s2['playing']}")
    H=mk('Hakan','198.51.100.20','window.__fakeIP6="2001:db8:aa:bb:1111:2222:3333:4444"'); H.wait_for_timeout(200); H.click('#create'); H.wait_for_timeout(300); code3=st(H)['roomCode']
    G=mk('Gizem','none','window.__fakeIP6="2001:db8:aa:bb:9999:8888:7777:6666"')
    v6=wait_until(lambda: code3 in lan_codes(G),9000,250,G)
    check('Yalnız IPv6 ağındaki cihaz da odayı görür',bool(v6),f"G listesi {lan_codes(G)}")
    # Başarısız katılmadan sonra tuşlar ölü kalmamalı
    F=mk('Fatih','192.0.2.5'); F.wait_for_timeout(300)
    F.fill('#code','ZZZZ'); F.click('#join'); F.wait_for_timeout(600); s_fail=st(F)['status']
    ok2=wait_until(lambda: code in lan_codes(F),9000,250,F)
    F.locator(f'.lanRow button[data-code="{code}"]').click()
    joined=wait_until(lambda: st(F)['playing'],5000,150,F)
    check('Başarısız katılmadan sonra Katıl yine çalışır',('bulunamadı' in s_fail) and bool(joined),f"önce: '{s_fail}', sonra listeden katıldı={bool(joined)}")
    check('Sayfa hatası yok',not errs,'; '.join(errs[:3]) or 'yok')
    b.close()
print(f"\nSONUÇ: {sum(results)}/{len(results)} geçti")
