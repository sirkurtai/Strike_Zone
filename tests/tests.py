import sys
from harness import *
def wait(page,ms): page.wait_for_timeout(ms)
def rec_tap(page,T): x,y=center(page,'#tbRec'); T.tap(1,x,y); wait(page,150); return st(page)

def t_create(page,T,navs):
    page.click('#create'); wait(page,200); s=st(page)
    return s['playing'] and s['me'] is not None, f"oyunda={s['playing']}"
def t_rec_tap(page,T,navs):
    s0=st(page)['recOn']; a=rec_tap(page,T); b=rec_tap(page,T)
    return a['recOn']!=s0 and a['dbg']==('block' if a['recOn'] else 'none') and b['recOn']==s0 and a['fireId'] is None, \
        f"{s0} → {a['recOn']} (panel {a['dbg']}) → {b['recOn']}; nişan yanlışlıkla başladı={a['fireId'] is not None}"
def t_rec_with_joy(page,T,navs):
    T.down(5,120,200); wait(page,80); s0=st(page)['recOn']; a=rec_tap(page,T); b=rec_tap(page,T); T.up(5); wait(page,80)
    return a['recOn']!=s0 and b['recOn']==s0, f"joystick basılıyken: {s0} → {a['recOn']} → {b['recOn']}"
def t_rec_with_fire(page,T,navs):
    T.down(6,560,200,r=24); wait(page,80); s0=st(page)['recOn']; f0=st(page)['fireId']
    a=rec_tap(page,T); b=rec_tap(page,T); T.up(6); wait(page,80)
    return a['recOn']!=s0 and b['recOn']==s0 and a['fireId']==f0, f"nişan parmağı basılıyken: {s0} → {a['recOn']} → {b['recOn']}; nişan parmağı korundu={a['fireId']==f0}"
def t_near_miss(page,T,navs):
    s0=st(page)['recOn']; bb=page.locator('#tbRec').bounding_box()
    T.down(1,bb['x']+bb['width']/2,bb['y']+bb['height']+8); wait(page,80); a=st(page); T.up(1); wait(page,80)
    if a['recOn']!=s0: rec_tap(page,T)
    return a['fireId'] is None and a['recOn']!=s0, f"tuşun 8 px altı: REC çalıştı={a['recOn']!=s0}, nişan başlamadı={a['fireId'] is None}"
def t_all_btn_hits(page,T,navs):
    # Her tuşun köşelerine ve merkezine dokunma: hepsi doğru tuşa gitmeli (REC ile ölçülür)
    bb=page.locator('#tbRec').bounding_box(); ok=0; n=0
    for dx,dy in [(0.5,0.5),(0.05,0.05),(0.95,0.95),(0.05,0.95),(0.95,0.05)]:
        s0=st(page)['recOn']; T.tap(1,bb['x']+bb['width']*dx,bb['y']+bb['height']*dy); wait(page,120); n+=1; ok+= st(page)['recOn']!=s0
    return ok==n, f"REC tuşunun 5 noktası: {ok}/{n}"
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
    x,y=center(page,'#tbCopy'); T.tap(1,x,y); wait(page,250); txt=page.evaluate("document.getElementById('dbgOut').value")
    return 'POINTER:' in txt and 'ATES_DURDURMA' in txt and ',x,y' in txt and 'genislik esigi 85' in txt, f"kayıt metni {len(txt)} karakter, {len(txt.splitlines())} satır"
def t_exit(page,T,navs):
    x,y=center(page,'#tbExit'); T.tap(1,x,y); wait(page,200); a=st(page)
    page.click('#create'); wait(page,250); b=st(page)
    return (not a['playing']) and (not a['recOn']) and b['playing'] and b['me'] is not None, f"çıkış→menü={not a['playing']}, kayıt kapandı={not a['recOn']}; tekrar oda kur→oyunda={b['playing']}"
def t_reload(page,T,navs):
    n=len(navs); x,y=center(page,'#tbReload'); T.tap(1,x,y); wait(page,600); ok=len(navs)>n
    return ok, f"yenileme isteği: {navs[-1] if ok else 'YOK'}"

def t_rec_buttons_vis(page,T,navs):
    on=st(page)['recOn']; vis=page.evaluate("getComputedStyle(document.getElementById('recbar')).display")
    if on: rec_tap(page,T)
    vis_off=page.evaluate("getComputedStyle(document.getElementById('recbar')).display")
    # kayıt kapalıyken KOPYALA'nın olduğu yere dokunma tuş değil nişan başlatmalı (gizli tuş yutmamalı)
    rec_tap(page,T); x,y=center(page,'#tbCopy'); rec_tap(page,T)
    T.down(1,x,y+40,r=24); wait(page,60); f=st(page)['fireId']; T.up(1); wait(page,60)
    return on and vis!='none' and vis_off=='none' and f is not None, f"kayıt açıkken KOPYALA görünür={vis!='none'}, kapalıyken gizli={vis_off=='none'}, gizliyken o bölge nişan verir={f is not None}"
def t_clear(page,T,navs):
    if not st(page)['recOn']: rec_tap(page,T)
    x,y=center(page,'#tbClear'); T.tap(1,x,y); wait(page,150)
    n=page.evaluate("document.getElementById('dbgText').textContent")
    return 'KAYIT: 0' in n or 'KAYIT: 1 ' in n or 'KAYIT: 2 ' in n, f"SİL sonrası panel: {n.splitlines()[0]}"
def t_version(page,T,navs):
    a=page.evaluate("document.getElementById('ver').textContent")
    page.reload(); page.wait_for_timeout(300); b=page.evaluate("document.getElementById('ver').textContent")
    page.evaluate("localStorage.setItem('sz_ver','1.9')"); page.reload(); page.wait_for_timeout(300); c=page.evaluate("document.getElementById('ver').textContent")
    vis=page.locator('#ver').is_visible()
    return vis and '(yeni)' in a and '(yeni)' not in b and '(yeni)' in c, f"ilk açılış '{a.strip()}', tekrar '{b.strip()}', eski sürümden gelince '{c.strip()}', görünür={vis}"
def t_edge_zones(page,T,navs):
    # iOS kenar hareketleri (Denetim Merkezi sağ üst köşe, üst kenar, yan kenarlarda geri/ileri kaydırma) tuşları geciktirir
    rs=[page.locator(s).bounding_box() for s in ['#tbRec','#tbReload','#tbExit']]
    top=min(r['y'] for r in rs); right=min(W-(r['x']+r['width']) for r in rs)
    return top>=40 and right>=40, f"tuşların üst kenara uzaklığı {top:.0f}px, sağ kenara {right:.0f}px (en az 40)"
W=737
ALL=[('Ana menüde sürüm',t_version),('Oda kur',t_create),('Tuşlar iOS kenar bölgelerinden uzak',t_edge_zones),('REC iki dokunuş',t_rec_tap),('REC + joystick basılı',t_rec_with_joy),('REC + nişan parmağı basılı',t_rec_with_fire),
 ('Tuşun dışına yakın dokunma',t_near_miss),('REC tuşunun her noktası',t_all_btn_hits),('Joystick',t_joystick),('Nişan orantılı, sınırsız, durunca durur',t_aim_prop),
 ('Ateş: hafif / sert / gevşet',t_fire_cycle),('Ateş: hareketsiz sert basış',t_hold_still),('Ateş: ilk dokunuş belirlememeli',t_first_hard),
 ('Ateş: yürümeden ve yürürken',t_fire_walk),('Bilgi kesintisinde takılmama',t_stall),('Sağda ikinci parmakla bakış',t_second_look),
 ('Pointer iptali sonrası',t_ptr_cancel),('Kayıp pointerup sonrası',t_lost_up),('Kayıt açıkken joystick',t_rec_joy),('Kayıt açıkken ateş',t_rec_fire),
 ('Kaydı kopyala',t_copy),('SİL',t_clear),('Kayıt tuşlarının görünürlüğü',t_rec_buttons_vis),('✕ çıkış ve tekrar giriş',t_exit),('↻ yenile',t_reload)]
if __name__=='__main__':
    r=run(ALL); print(f"\nSONUÇ: {sum(1 for x in r if x[1])}/{len(r)} geçti")
