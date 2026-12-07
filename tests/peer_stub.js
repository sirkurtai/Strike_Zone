// PeerJS taklidi: oda kurma anında "open" olur (tek oyunculu test)
window.Peer=class{constructor(id){this.id=id||('p'+Math.random().toString(36).slice(2));this.h={};setTimeout(()=>this.emit('open',this.id),5);}
 on(e,f){(this.h[e]=this.h[e]||[]).push(f);} emit(e,...a){(this.h[e]||[]).forEach(f=>f(...a));}
 connect(){return {on(){},send(){},close(){},open:false};} destroy(){this.destroyed=true;}};
