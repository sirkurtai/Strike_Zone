// Test için THREE taklidi: oyun mantığının ihtiyaç duyduğu API yüzeyi
export class Vector3{constructor(x=0,y=0,z=0){this.x=x;this.y=y;this.z=z;}
 set(x,y,z){this.x=x;this.y=y;this.z=z;return this;} copy(v){this.x=v.x;this.y=v.y;this.z=v.z;return this;}
 add(v){this.x+=v.x;this.y+=v.y;this.z+=v.z;return this;} multiplyScalar(s){this.x*=s;this.y*=s;this.z*=s;return this;}
 lerp(v,a){this.x+=(v.x-this.x)*a;this.y+=(v.y-this.y)*a;this.z+=(v.z-this.z)*a;return this;}
 distanceTo(v){return Math.hypot(this.x-v.x,this.y-v.y,this.z-v.z);}}
class Euler{constructor(){this.x=0;this.y=0;this.z=0;this.order='XYZ';} set(x,y,z,o){this.x=x;this.y=y;this.z=z;if(o)this.order=o;return this;}}
class Obj{constructor(){this.position=new Vector3();this.rotation=new Euler();this.scale=new Vector3(1,1,1);this.children=[];this.visible=true;}
 add(o){this.children.push(o);return this;} remove(o){this.children=this.children.filter(c=>c!==o);return this;} lookAt(){}}
export class Scene extends Obj{} export class Group extends Obj{} export class Mesh extends Obj{} export class Sprite extends Obj{} export class Line extends Obj{}
export class HemisphereLight extends Obj{} export class DirectionalLight extends Obj{}
export class PerspectiveCamera extends Obj{constructor(){super();this.aspect=1;} updateProjectionMatrix(){}}
export class Color{constructor(c){this.c=c;} setHex(h){this.c=h;return this;}} export class Fog{constructor(){}}
class Geo{dispose(){} setFromPoints(){return this;}}
export class PlaneGeometry extends Geo{} export class BoxGeometry extends Geo{} export class CylinderGeometry extends Geo{} export class SphereGeometry extends Geo{} export class BufferGeometry extends Geo{}
class Mat{constructor(o){Object.assign(this,o||{}); this.color=new Color(this.color);} dispose(){}}
export class MeshLambertMaterial extends Mat{} export class MeshBasicMaterial extends Mat{} export class SpriteMaterial extends Mat{} export class LineBasicMaterial extends Mat{}
export class CanvasTexture{constructor(c){this.c=c;}}
export class WebGLRenderer{constructor(){window.__renders=0;} setPixelRatio(){} setSize(){} render(){window.__renders++;}}
