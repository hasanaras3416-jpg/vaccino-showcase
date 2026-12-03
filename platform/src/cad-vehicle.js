// Vaccino v3.1 — takımın gerçek CAD montajı (seyreltilmiş GLB) yordamsal görsel parçaların yerine geçer.
// GLB düğüm adları sitenin parça kimlikleridir (frame, suspension, brake, steering, motor, diff, battery, drive,
// seat, hmi, pc, camera, power) ve teker grupları wheel_fl / wheel_fr / wheel_rl / wheel_rr (teker merkezine göre yerel).
// Koordinat: metre, ileri −X, yukarı +Y, sağ −Z, zemin y=0. Dingiller x=−1.0 / +1.0, iz 1.010 m, lastik R 0.279 m (95/80 R16).
export const cadLayout = Object.freeze({frontX:-1.0, rearX:1.0, centerY:.279, halfTrack:.505, radius:.279});

const CORNERS = {wheel_fl:{rear:false,right:false}, wheel_fr:{rear:false,right:true}, wheel_rl:{rear:true,right:false}, wheel_rr:{rear:true,right:true}};

function materials(T){
  const m=(color,metalness,roughness)=>new T.MeshStandardMaterial({color,metalness,roughness});
  return {
    tube:m(0xb9c1c6,.62,.34), bracket:m(0x9aa3a9,.55,.38), sheet:m(0x6e767c,.35,.55),
    arm:m(0x2f363c,.45,.42), spring:m(0xb08a3a,.55,.32), damper:m(0x1d2125,.5,.35),
    machined:m(0xc9d0d5,.72,.26), anodized:m(0x3b434a,.55,.36), cast:m(0x4a5056,.45,.5),
    rubber:m(0x1c1f21,0,.93), disc:m(0x9da3a6,.8,.3), caliper:m(0xb68b3c,.4,.35),
    battery:m(0x2a3a44,.2,.5), electronics:m(0x23282d,.25,.5), screen:m(0x0b1016,.3,.12),
    seat:m(0x262b31,0,.9), belt:m(0x1e2228,0,.85), accent:m(0xcbb98b,.45,.3)
  };
}

function pick(M, group, name){
  const n=name.toLowerCase();
  if(/lastik/.test(n))return M.rubber;
  if(/jant/.test(n))return M.machined;
  if(/fren_diski|disk_tasiyici/.test(n))return M.disc;
  if(/kaliper/.test(n))return M.caliper;
  if(/coilover_yay/.test(n))return M.spring;
  if(/coilover/.test(n))return M.damper;
  if(/salincak|toe_kolu|rot_/.test(n))return M.arm;
  if(/nextion/.test(n))return M.screen;
  if(/kemer_/.test(n))return M.belt;
  if(/koltuk/.test(n))return M.seat;
  if(/(taban|bolme)_saci/.test(n))return M.sheet;
  if(/^b\d{3}/.test(n))return M.tube;
  return ({frame:M.bracket, suspension:M.machined, brake:M.anodized, steering:M.anodized, motor:M.cast, diff:M.anodized,
    battery:M.battery, drive:M.electronics, seat:M.seat, hmi:M.electronics, pc:M.electronics, camera:M.electronics, power:M.electronics})[group]||M.bracket;
}

// GLB boyutu için normaller dosyada yok: 32°'den keskin kenarları koruyan yumuşatılmış normaller burada hesaplanır.
function creased(T, geometry, angle=32){
  const g=geometry.index?geometry.toNonIndexed():geometry;
  const pos=g.attributes.position, n=pos.count, cos=Math.cos(angle*Math.PI/180);
  const face=new Float32Array(n*3), a=new T.Vector3(), b=new T.Vector3(), c=new T.Vector3();
  for(let i=0;i<n;i+=3){
    a.fromBufferAttribute(pos,i);b.fromBufferAttribute(pos,i+1);c.fromBufferAttribute(pos,i+2);
    c.sub(b);a.sub(b);c.cross(a).normalize();
    for(let k=0;k<3;k++){face[(i+k)*3]=c.x;face[(i+k)*3+1]=c.y;face[(i+k)*3+2]=c.z;}
  }
  const key=i=>`${pos.getX(i).toFixed(5)},${pos.getY(i).toFixed(5)},${pos.getZ(i).toFixed(5)}`;
  const buckets=new Map();
  for(let i=0;i<n;i++){const k=key(i);let l=buckets.get(k);if(!l)buckets.set(k,l=[]);l.push(i);}
  const out=new Float32Array(n*3);
  for(const list of buckets.values())for(const i of list){
    let x=0,y=0,z=0;
    for(const j of list){const d=face[i*3]*face[j*3]+face[i*3+1]*face[j*3+1]+face[i*3+2]*face[j*3+2];if(d>=cos){x+=face[j*3];y+=face[j*3+1];z+=face[j*3+2];}}
    const l=Math.hypot(x,y,z)||1;out[i*3]=x/l;out[i*3+1]=y/l;out[i*3+2]=z/l;
  }
  g.setAttribute('normal',new T.BufferAttribute(out,3));
  return g;
}

// keep: yordamsal sahnede korunacak alt ağaçlar (ör. tarihçe hub motoru gösterimi)
export async function loadCadVehicle(T, {url, frame, wheels, rollers, partGroups, keep=[]}) {
  const {GLTFLoader}=await import('../vendor/driver-gltf-loader.js');
  const {scene:root}=await new GLTFLoader().loadAsync(url);
  const M=materials(T);
  const kept=new Set();
  for(const k of keep)k.traverse(o=>kept.add(o));
  const hide=parent=>parent.traverse(o=>{if((o.isMesh||o.isInstancedMesh||o.isLine||o.isPoints)&&!kept.has(o))o.visible=false;});
  hide(frame);hide(wheels);
  const groups=new Map();
  root.traverse(o=>{if(o.name&&(partGroups[o.name]||CORNERS[o.name])&&!groups.has(o.name))groups.set(o.name,o);});
  const added=[];
  for(const [id,node] of groups){
    node.traverse(o=>{
      if(!o.isMesh)return;
      let name='';for(let p=o;p&&p!==node;p=p.parent)if(p.name){name=p.name;break;}
      if(!o.geometry.attributes.normal)o.geometry=creased(T,o.geometry);
      o.material=pick(M,CORNERS[id]?'wheel':id,name||o.name||'');
      o.castShadow=o.receiveShadow=true;o.userData.cad=true;
      if(/fren_hatlari/.test(name))o.userData.brakeColor=/arka/.test(name)?0xe18a5b:0x55bfff;   // ön devre mavi, arka devre bakır
    });
    if(CORNERS[id]){
      const c=CORNERS[id];
      const roller=rollers.find(r=>r.rear===c.rear&&r.right===c.right);
      if(!roller)continue;
      roller.wheel.position.set(c.rear?cadLayout.rearX:cadLayout.frontX,cadLayout.centerY,(c.right?-1:1)*cadLayout.halfTrack);
      node.position.set(0,0,0);roller.wheel.add(node);added.push(node);
    }else{
      const parent=partGroups[id];
      parent.updateWorldMatrix(true,false);
      node.updateWorldMatrix(true,false);
      const world=node.matrixWorld.clone();
      node.removeFromParent();
      node.matrix.copy(parent.matrixWorld.clone().invert().multiply(world));
      node.matrix.decompose(node.position,node.quaternion,node.scale);
      parent.add(node);added.push(node);
    }
  }
  return {added,count:groups.size};
}
