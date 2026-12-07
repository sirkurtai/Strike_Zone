import sys
from harness import *
def wait(page,ms): page.wait_for_timeout(ms)
def tap_el(page,T,sel,dy=0,dx=0):
    x,y=center(page,sel); T.tap(1,x+dx,y+dy); wait(page,150)
def open_menu(page,T): tap_el(page,T,'#tbMenu'); return st(page)['menu']
def menu_do(page,T,btn):
    if not st(page)['menu']: open_menu(page,T)
    tap_el(page,T,btn)
def rec_tap(page,T): menu_do(page,T,'#mRec'); return st(page)

def t_create(page,T,navs):
    page.click('#create'); wait(page,200); s=st(page)
    return s['playing'] and s['me'] is not None, f"oyunda={s['playing']}"
def t_edge_zones(page,T,navs):
    r=page.locator('#tbMenu').bounding_box()
    return r['y']>=80 and r['x']>=24, f"☰ tuşu üst kenardan {r['y']:.0f}px, sol kenardan {r['x']:.0f}px (iOS kenar hareket bölgelerinin dışında)"
def t_menu_open(page,T,navs):
    a=open_menu(page,T); tap_el(page,T,'#mResume'); b=st(page)['menu']
    return a and not b and st(page)['fireId'] is None and st(page)['joyId'] is None, f"☰ → menü açık={a}; 'Oyuna dön' → kapalı={not b}; nişan/joystick yanlışlıkla başlamadı"
def t_rec_tap(page,T,navs):
    s0=st(page)['recOn']; a=rec_tap(page,T); b=rec_tap(page,T)
    return a['recOn']!=s0 and a['dbg']==('block' if a['recOn'] else 'none') and b['recOn']==s0 and not a['menu'], f"{s0} → {a['recOn']} (panel {a['dbg']}) → {b['recOn']}; REC sonrası menü kapandı={not a['menu']}"
def t_menu_with_joy(page,T,navs):
    T.down(5,120,200); wait(page,80); a=open_menu(page,T); tap_el(page,T,'#mResume'); T.up(5); wait(page,80)
    return a, f"joystick basılıyken ☰ açıldı={a}"
def t_menu_with_fire(page,T,navs):
    T.down(6,560,200,r=24); wait(page,80); f0=st(page)['fireId']; a=open_menu(page,T); s=st(page); tap_el(page,T,'#mResume'); T.up(6); wait(page,80)
    return a and s['fireId']==f0, f"nişan parmağı basılıyken ☰ açıldı={a}, nişan parmağı korundu={s['fireId']==f0}"
def t_near_miss(page,T,navs):
    bb=page.locator('#tbMenu').bounding_box(); T.down(1,bb['x']+bb['width']/2,bb['y']+bb['height']+8); wait(page,80); a=st(page); T.up(1); wait(page,80)
    if a['menu']: tap_el(page,T,'#mResume')
    return a['menu'] and a['joyId'] is None, f"☰'nin 8 px altı: menü açıldı={a['menu']}, joystick başlamadı={a['joyId'] is None}"
def t_all_btn_hits(page,T,navs):
    bb=page.locator('#tbMenu').bounding_box(); ok=0; n=0
    for dx,dy in [(0.5,0.5),(0.05,0.05),(0.95,0.95),(0.05,0.95),(0.95,0.05)]:
        T.tap(1,bb['x']+bb['width']*dx,bb['y']+bb['height']*dy); wait(page,120); n+=1
        if st(page)['menu']: ok+=1; tap_el(page,T,'#mResume')
    return ok==n, f"☰ tuşunun 5 noktası: {ok}/{n}"
def t_menu_blocks_game(page,T,navs):
    open_menu(page,T); T.down(2,560,250,r=50); T.move(2,580,r=50); wait(page,150); a=st(page); T.up(2); wait(page,60); tap_el(page,T,'#mResume')
    return a['fireId'] is None and not a['fireTouch'], f"menü açıkken arkadaki oyuna dokunuş geçmedi (nişan={a['fireId']}, ateş={a['fireTouch']})"
def t_joystick(page,T,navs):
    # Doğuş noktası rastgele: dört yöne dene, girişi ve en büyük yer değişimini ölç
    best=0; inp=[]
    for dx,dy in [(0,50),(0,-50),(50,0),(-50,0)]:
        a=st(page)['me']; T.down(5,150,150); T.move(5,150+dx,150+dy); wait(page,350); m=st(page)['me']; T.up(5); wait(page,80)
        inp.append((round(m['mx'],2),round(m['my'],2))); best=max(best,abs(m['x']-a['x'])+abs(m['z']-a['z']))
    ok=inp==[(0,1),(0,-1),(1,0),(-1,0)] and best>0.5
    return ok, f"joystick girişi {inp}, en büyük yer değişimi {best:.2f} birim"
def t_aim_prop(page,T,navs):
    T.down(2,450,150,r=24); wait(page,50); y0=st(page)['myYaw']
    T.move(2,510); wait(page,60); y1=st(page)['myYaw']; T.move(2,630); wait(page,60); y2=st(page)['myYaw']
    wait(page,400); y3=st(page)['myYaw']; T.up(2); wait(page,80)
    d1,d2=y0-y1,y0-y2; ok=d1>0 and abs(d2/d1-3)<0.05 and abs(y3-y2)<1e-9
    return ok, f"60px→{d1:.3f} rad, 180px→{d2:.3f} rad (oran {d2/max(d1,1e-9):.2f}, beklenen 3: çember sınırı yok), durunca kayma {abs(y3-y2):.4f}"
def t_fire_cycle(page,T,navs):
    T.down(2,520,160,r=24); wait(page,120); a=st(page)
    T.move(2,525,r=50); wait(page,120); b=st(page); s0=b['shotSeq']; wait(page,400); c=st(page)
    T.move(2,530,r=36); wait(page,120); d=st(page); wait(page,300); e=st(page); T.up(2); wait(page,100)
    ok=(not a['fireTouch']) and b['fireTouch'] and c['shotSeq']-s0>=2 and (not d['fireTouch']) and e['shotSeq']-d['shotSeq']==0
    return ok, f"hafif={a['fireTouch']} sert={b['fireTouch']} atış+={c['shotSeq']-s0} gevşet→ateş={d['fireTouch']} sonra atış+={e['shotSeq']-d['shotSeq']}"
def t_hold_still(page,T,navs):
    T.down(2,520,160,r=24); wait(page,80); T.move(2,522,r=50); wait(page,100); s0=st(page)['shotSeq']
    wait(page,500); a=st(page); wait(page,600); b=st(page); T.up(2); wait(page,100)
    return a['fireTouch'] and a['shotSeq']-s0>=3 and not b['fireTouch'], f"hareketsiz sert: 0.5 sn'de ateş={a['fireTouch']} atış={a['shotSeq']-s0}; bilgi gelmezse 1.1 sn'de güvenli durdu={not b['fireTouch']}"
def t_first_hard(page,T,navs):
    T.down(2,520,160,r=50); wait(page,120); a=st(page); T.move(2,526,r=24); wait(page,150); b=st(page); T.up(2); wait(page,80)
    return not b['fireTouch'], f"sert başlayıp hafifleyince ateş={b['fireTouch']}"
def t_fire_walk(page,T,navs):
    T.down(2,520,160,r=24); T.move(2,523,r=50); wait(page,150); a=st(page)['fireTouch']; T.up(2); wait(page,80)
    T.down(5,120,200); T.down(2,520,160,r=24); T.move(2,523,r=50); wait(page,150); b=st(page)['fireTouch']; T.up(2); T.up(5); wait(page,80)
    return a and b, f"yürümeden ateş={a}, yürürken ateş={b}"
def t_stall(page,T,navs):
    T.down(2,520,160,r=24); T.move(2,524,r=50); wait(page,120); a=st(page)['fireTouch']
    page.evaluate("window.__blk=e=>{if(e.target.id==='ui')e.stopImmediatePropagation()}; addEventListener('pointermove',window.__blk,true)")
    for i in range(8): T.move(2,530+i*6,r=50); wait(page,60)
    b=st(page)['fireTouch']; page.evaluate("removeEventListener('pointermove',window.__blk,true)")
    T.move(2,590,r=50); wait(page,100); c=st(page)['fireTouch']; T.up(2); wait(page,80)
    return a and (not b) and c, f"sert={a}; bilgi kesik + parmak hareketli → durdu={not b}; bilgi dönünce ateş={c}"
def t_second_look(page,T,navs):
    T.down(2,480,160,r=24); T.down(3,650,160,r=24); wait(page,50); y0=st(page)['myYaw']
    T.move(3,610); wait(page,60); y1=st(page)['myYaw']; T.up(3); T.up(2); wait(page,80)
    return abs(y1-y0)>0.3, f"sağda ikinci parmakla bakış: {y0-y1:.3f} rad"
def t_ptr_cancel(page,T,navs):
    T.down(2,520,160,r=24); wait(page,60); pid=st(page)['ptrId']
    page.evaluate("document.getElementById('ui').dispatchEvent(new PointerEvent('pointercancel',{pointerId:%s,pointerType:'touch',bubbles:true}))"%pid)
    T.move(2,530,r=50); wait(page,150); a=st(page); T.up(2); wait(page,80)
    T.down(2,520,160,r=24); T.move(2,526,r=50); wait(page,150); b=st(page); T.up(2); wait(page,80)
    return b['fireTouch'], f"iptal edilen dokunuşta ateş={a['fireTouch']} (güvenli), yeni dokunuşta ateş={b['fireTouch']}"
def t_lost_up(page,T,navs):
    T.down(2,520,160,r=24); wait(page,50)
    page.evaluate("document.getElementById('ui').addEventListener('pointerup',e=>e.stopImmediatePropagation(),{capture:true,once:true})")
    T.up(2); wait(page,80)
    T.down(3,540,170,r=24); T.move(3,545,r=50); wait(page,150); b=st(page); T.up(3); wait(page,80)
    return b['fireTouch'], f"kayıp pointerup sonrası yeni dokunuşta ateş={b['fireTouch']}"
def t_rec_joy(page,T,navs):
    if not st(page)['recOn']: rec_tap(page,T)
    T.down(5,150,150); T.move(5,200,150); wait(page,150); m=st(page)['me']; T.up(5); wait(page,80)
    return st(page)['recOn'] and m['mx']==1 and m['my']==0, f"kayıt paneli açıkken joystick girişi: ({m['mx']},{m['my']})"
def t_rec_fire(page,T,navs):
    T.down(2,520,160,r=24); T.move(2,523,r=50); wait(page,150); a=st(page)['fireTouch']; T.move(2,526,r=36); wait(page,120); b=st(page)['fireTouch']; T.up(2); wait(page,80)
    return a and not b, f"kayıt açıkken ateş={a}, gevşet={b}"
def t_copy(page,T,navs):
    menu_do(page,T,'#mCopy'); wait(page,250); txt=page.evaluate("document.getElementById('dbgOut').value")
    if st(page)['menu']: tap_el(page,T,'#mResume')
    return 'POINTER:' in txt and 'ATES_DURDURMA' in txt and ',x,y' in txt and 'genislik esigi 85' in txt, f"kayıt metni {len(txt)} karakter, {len(txt.splitlines())} satır"
def t_exit(page,T,navs):
    menu_do(page,T,'#mExit'); wait(page,200); a=st(page)
    page.click('#create'); wait(page,250); b=st(page)
    return (not a['playing']) and (not a['recOn']) and b['playing'] and b['me'] is not None, f"çıkış→menü={not a['playing']}, kayıt kapandı={not a['recOn']}; tekrar oda kur→oyunda={b['playing']}"
def t_reload(page,T,navs):
    n=len(navs); menu_do(page,T,'#mReload'); wait(page,600); ok=len(navs)>n
    return ok, f"yenileme isteği: {navs[-1] if ok else 'YOK'}"

def t_clear(page,T,navs):
    if not st(page)['recOn']: rec_tap(page,T)
    menu_do(page,T,'#mClear'); tap_el(page,T,'#mResume')
    n=page.evaluate("document.getElementById('dbgText').textContent")
    return any(f'KAYIT: {k} ' in n for k in range(0,4)), f"Kaydı sil sonrası panel: {n.splitlines()[0]}"
def t_version(page,T,navs):
    a=page.evaluate("document.getElementById('ver').textContent")
    page.reload(); page.wait_for_timeout(300); b=page.evaluate("document.getElementById('ver').textContent")
    page.evaluate("localStorage.setItem('sz_ver','1.9')"); page.reload(); page.wait_for_timeout(300); c=page.evaluate("document.getElementById('ver').textContent")
    vis=page.locator('#ver').is_visible()
    return vis and '(yeni)' in a and '(yeni)' not in b and '(yeni)' in c, f"ilk açılış '{a.strip()}', tekrar '{b.strip()}', eski sürümden gelince '{c.strip()}', görünür={vis}"
W=737
def calibrate(page,T,r_norm,r_hard):
    tap_el(page,T,'#calStart'); x,y=center(page,'#calPad')
    for r in (r_norm,r_hard):
        T.down(7,x-40,y,r=r)
        for i in range(30): T.move(7,x-40+i*3,y,r=r); wait(page,100)
        T.up(7); wait(page,200)
    return st(page)
def to_lobby(page,T):
    if st(page)['playing']: menu_do(page,T,'#mExit'); wait(page,200)
def t_calib(page,T,navs):
    to_lobby(page,T); page.click('#settingsBtn'); wait(page,150)
    s=calibrate(page,T,24.3,36.4); step=s['calStep']
    x,y=center(page,'#calPad'); T.down(7,x,y,r=36.4); T.move(7,x+5,y,r=36.4); wait(page,150)
    red=page.evaluate("document.getElementById('calPad').classList.contains('fire')"); T.move(7,x+9,y,r=24.3); wait(page,150)
    calm=not page.evaluate("document.getElementById('calPad').classList.contains('fire')"); T.up(7)
    tap_el(page,T,'#setClose')
    return s['cfg']['fire']==60 and red and calm and not st(page)['settings'], f"normal 49 / sert 73 → eşik {s['cfg']['fire']} ('{step[:60]}…'); deneme: sert=kırmızı {red}, hafif=normal {calm}"
def t_calib_game(page,T,navs):
    page.click('#create'); wait(page,250)
    T.down(2,520,160,r=24.3); T.move(2,524,r=36.4); wait(page,150); a=st(page)['fireTouch']; T.move(2,528,r=24.3); wait(page,150); b=st(page)['fireTouch']; T.up(2); wait(page,80)
    return a and not b and st(page)['PTR_FIRE']==60, f"kalibrasyon sonrası oyunda: 73 genişlik → ateş={a}, 49 → ateş={b} (önceden 73 ateş etmezdi)"
def t_cfg_persist(page,T,navs):
    menu_do(page,T,'#mExit'); page.reload(); wait(page,400); s=st(page)
    return s['cfg']['fire']==60 and s['PTR_FIRE']==60, f"sayfa yenilendikten sonra eşik {s['cfg']['fire']}"
def t_calib_fail(page,T,navs):
    to_lobby(page,T); page.click('#settingsBtn'); wait(page,150); s=calibrate(page,T,24.3,24.3); ok='ayırt edilemedi' in s['calStep'] and s['cfg']['fire']==60
    return ok, f"sert = normal iken: '{s['calStep'][:70]}…', eşik değişmedi={s['cfg']['fire']==60}"
def t_steppers(page,T,navs):
    for _ in range(5): tap_el(page,T,'#fireMinus')
    lo=st(page)['cfg']['fire']; tap_el(page,T,'#firePlus'); one=st(page)['cfg']['fire']
    for _ in range(10): tap_el(page,T,'#aimPlus')
    am=st(page)['cfg']['aim']; tap_el(page,T,'#setClose')
    return lo==30 and one==60 and am==2.0, f"en düşük ateş seviyesi {lo} (dokunmak yeter), +1 → {one}; nişan hızı en fazla {am}×"
def t_aim_speed(page,T,navs):
    page.click('#create'); wait(page,250)
    T.down(2,450,150,r=24); wait(page,50); y0=st(page)['myYaw']; T.move(2,510); wait(page,60); y1=st(page)['myYaw']; T.up(2); wait(page,80)
    return abs((y0-y1)-0.852*2)<0.02, f"2.0× nişan hızında 60px → {y0-y1:.3f} rad (1.0×'de 0.852)"
def t_touch_fire(page,T,navs):
    menu_do(page,T,'#mSettings'); wait(page,100)
    for _ in range(5): tap_el(page,T,'#fireMinus')
    tap_el(page,T,'#setDefault'); d=st(page)['cfg']
    for _ in range(5): tap_el(page,T,'#fireMinus')
    tap_el(page,T,'#setClose')
    T.down(2,520,160,r=24.3); T.move(2,523,r=24.3); wait(page,150); a=st(page)['fireTouch']; T.up(2); wait(page,80)
    menu_do(page,T,'#mSettings'); tap_el(page,T,'#setDefault'); tap_el(page,T,'#setClose')
    return a and d['fire']==85 and d['aim']==1, f"'Dokunmak yeter' seviyesinde hafif dokunuş ateş eder={a}; Varsayılan → {d}"
ALL=[('Ana menüde sürüm',t_version),('Oda kur',t_create),('☰ iOS kenar bölgelerinden uzak',t_edge_zones),('☰ menü açılır/kapanır',t_menu_open),('Menüden REC',t_rec_tap),('Joystick basılıyken ☰',t_menu_with_joy),('Nişan parmağı basılıyken ☰',t_menu_with_fire),('Menü açıkken oyuna dokunuş geçmez',t_menu_blocks_game),
 ('☰ dışına yakın dokunma',t_near_miss),('☰ tuşunun her noktası',t_all_btn_hits),('Joystick',t_joystick),('Nişan orantılı, sınırsız, durunca durur',t_aim_prop),
 ('Ateş: hafif / sert / gevşet',t_fire_cycle),('Ateş: hareketsiz sert basış',t_hold_still),('Ateş: ilk dokunuş belirlememeli',t_first_hard),
 ('Ateş: yürümeden ve yürürken',t_fire_walk),('Bilgi kesintisinde takılmama',t_stall),('Sağda ikinci parmakla bakış',t_second_look),
 ('Pointer iptali sonrası',t_ptr_cancel),('Kayıp pointerup sonrası',t_lost_up),('Kayıt açıkken joystick',t_rec_joy),('Kayıt açıkken ateş',t_rec_fire),
 ('Kaydı kopyala',t_copy),('Kaydı sil',t_clear),('Menüden ana menüye dönüş',t_exit),('Ayarlar: kalibrasyon',t_calib),('Kalibrasyon oyunda uygulanır',t_calib_game),('Ayar kalıcı',t_cfg_persist),('Kalibrasyon: ayırt edilemeyen basış',t_calib_fail),('Ayar düğmeleri',t_steppers),('Nişan hızı oyunda',t_aim_speed),('Dokunmak yeter + Varsayılan',t_touch_fire),('Menüden sayfayı yenile',t_reload)]
if __name__=='__main__':
    r=run(ALL); print(f"\nSONUÇ: {sum(1 for x in r if x[1])}/{len(r)} geçti")
