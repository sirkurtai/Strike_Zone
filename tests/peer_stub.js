// PeerJS taklidi: aynı tarayıcıdaki sayfalar arasında BroadcastChannel ile mesaj taşır.
// İki katman ayrı: (1) eşleştirme sunucusu = kimlik, "connection" olayı, metadata; (2) doğrudan bağlantı = open/data.
// window.__noP2P=true olan sayfada (2) hiç kurulamaz (gerçek hayattaki modem/NAT engeli gibi).
(function(){
  const CH='pjs-stub'; const uid=()=>'p'+Math.random().toString(36).slice(2,10);
  class Em{constructor(){this.h={};} on(e,f){(this.h[e]=this.h[e]||[]).push(f);return this;} emit(e,...a){(this.h[e]||[]).slice().forEach(f=>{try{f(...a)}catch(err){console.error('stub handler',err)}});}}
  class Conn extends Em{constructor(p,remote,cid,meta){super();this.peer=remote;this._p=p;this.cid=cid;this.open=false;this.metadata=meta;}
    send(d){ if(this._closed||!this.open) return; this._p._bc.postMessage({k:'data',to:this.peer,from:this._p.id,cid:this.cid,d:JSON.parse(JSON.stringify(d))}); }
    close(){ if(this._closed) return; this._closed=true; this.open=false; try{this._p._bc.postMessage({k:'close',to:this.peer,from:this._p.id,cid:this.cid});}catch(e){} delete this._p._conns[this.cid]; this.emit('close'); } }
  window.__peers=[];
  window.Peer=class extends Em{
    constructor(id){ super(); this.id=id||uid(); this.destroyed=false; this.disconnected=false; this.open=false; this._conns={}; this._bc=new BroadcastChannel(CH); this._bc.onmessage=e=>this._msg(e.data); window.__peers.push(this);
      if(id){ this._claiming=true; this._bc.postMessage({k:'claim',id});
        setTimeout(()=>{ if(this.destroyed) return; this._claiming=false;
          if(this._taken){ this.emit('error',{type:'unavailable-id',message:'ID "'+id+'" is taken'}); this.destroy(); }
          else { this.open=true; this.emit('open',this.id); } },60); }
      else setTimeout(()=>{ if(!this.destroyed){ this.open=true; this.emit('open',this.id);} },10); }
    _msg(m){ if(this.destroyed) return;
      if(m.k==='claim'&&m.id===this.id&&!this._claiming){ this._bc.postMessage({k:'taken',id:m.id}); return; }
      if(m.k==='taken'&&m.id===this.id&&this._claiming){ this._taken=true; return; }
      if(m.to!==this.id||this._claiming) return;
      if(m.k==='conn'){
        const c=new Conn(this,m.from,m.cid,m.meta); this._conns[m.cid]=c;
        this._bc.postMessage({k:'seen',to:m.from,from:this.id,cid:m.cid});          // sunucu: hedef var
        const p2p=!m.np&&!window.__noP2P;
        if(p2p){ c.open=true; this._bc.postMessage({k:'connok',to:m.from,from:this.id,cid:m.cid}); }
        this.emit('connection',c); if(p2p) setTimeout(()=>c.emit('open'),5); }
      else if(m.k==='seen'){ const c=this._conns[m.cid]; if(c) c._seen=true; }
      else if(m.k==='connok'){ const c=this._conns[m.cid]; if(c&&!c.open&&!c._closed){ c.open=true; c.emit('open'); } }
      else if(m.k==='data'){ const c=this._conns[m.cid]; if(c&&!c._closed&&c.open) c.emit('data',m.d); }
      else if(m.k==='close'){ const c=this._conns[m.cid]; if(c&&!c._closed){ c._closed=true; c.open=false; delete this._conns[m.cid]; c.emit('close'); } } }
    connect(id,opts){ const cid=uid(); const c=new Conn(this,id,cid,opts&&opts.metadata); this._conns[cid]=c;
      this._bc.postMessage({k:'conn',to:id,from:this.id,cid,meta:opts&&opts.metadata,np:!!window.__noP2P});
      setTimeout(()=>{ if(!c._seen&&!c._closed&&!this.destroyed){ delete this._conns[cid]; this.emit('error',{type:'peer-unavailable',message:'Could not connect to peer '+id}); } },150); return c; }
    destroy(){ if(this.destroyed) return; for(const c of Object.values(this._conns)) c.close(); this.destroyed=true; this.open=false; this._bc.close(); }
  };
})();
