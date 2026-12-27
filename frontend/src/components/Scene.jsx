import { useEffect, useRef } from 'react';
import * as THREE from 'three';

export default function Scene() {
  const ref = useRef(null);
  useEffect(() => {
    const cv = ref.current;
    try {
 const R=new THREE.WebGLRenderer({canvas:cv,antialias:true,alpha:true}),S=new THREE.Scene(),C=new THREE.PerspectiveCamera(35,1,.1,100);
 S.add(new THREE.HemisphereLight('#cfe8ff','#3a2a18',.9));const sun=new THREE.DirectionalLight('#ffe0a8',1);sun.position.set(6,8,4);S.add(sun);
 const M=c=>new THREE.MeshStandardMaterial({color:c,roughness:.9,flatShading:true}),isle=new THREE.Group();S.add(isle);
 const add=(g,m,x=0,y=0,z=0,par=isle)=>{const o=new THREE.Mesh(g,m);o.position.set(x,y,z);par.add(o);return o};
 const rock=new THREE.CylinderGeometry(4,.7,3.4,18,5),v=rock.attributes.position;
 for(let i=0;i<v.count;i++){const x=v.getX(i),y=v.getY(i),z=v.getZ(i);if(y<1.6){const k=1+.22*Math.sin(x*3.1+y*4)*Math.cos(z*2.7+y);v.setXYZ(i,x*k,y+.25*Math.sin(x*5+z*4),z*k)}}
 rock.computeVertexNormals();add(rock,M('#4a4038'),0,-1.75);
 add(new THREE.CylinderGeometry(4.15,4,.4,40),M('#5d8f34'),0,0);
 for(let r=-6;r<=6;r++){const x=r*.48,len=2*Math.sqrt(12-x*x);add(new THREE.BoxGeometry(.22,.08,len),M('#5a3d24'),x,.22);
  for(let z=-len/2+.15;z<len/2;z+=.32)add(new THREE.ConeGeometry(.11,.3,5),M(r%2?'#a8d94a':'#7fc241'),x,.4,z)}
 [[-3.5,-1.4,1],[-2.8,-2.6,1.3],[3.4,-1.8,1.1],[2.7,-2.8,.8]].forEach(([x,z,s])=>{add(new THREE.CylinderGeometry(.08,.1,.5),M('#6b4a2b'),x,.45,z);add(new THREE.ConeGeometry(.45*s,1.3*s,7),M('#2f6b3a'),x,.6+.65*s,z)});
 const orb=new THREE.Group();orb.position.y=2.9;isle.add(orb);
 add(new THREE.SphereGeometry(1.7,48,32),new THREE.MeshPhongMaterial({color:'#dff6ff',transparent:true,opacity:.22,shininess:120,depthWrite:false}),0,0,0,orb);
 add(new THREE.IcosahedronGeometry(1.72,3),new THREE.MeshBasicMaterial({color:'#e9fff0',wireframe:true,transparent:true,opacity:.18}),0,0,0,orb);
 const sh=new THREE.Shape();sh.moveTo(0,-.9);sh.quadraticCurveTo(1,0,0,1);sh.quadraticCurveTo(-1,0,0,-.9);
 const leaf=add(new THREE.ShapeGeometry(sh),new THREE.MeshBasicMaterial({color:'#d8ff7a',side:THREE.DoubleSide}),0,0,0,orb);
 add(new THREE.BoxGeometry(.04,1.8,.04),M('#4f7f2a'),0,0,0,leaf);
 const ring=add(new THREE.TorusGeometry(2.3,.015,8,120),new THREE.MeshBasicMaterial({color:'#f7dcae'}),0,0,0,orb);ring.rotation.x=1.25;
 const c=document.createElement('canvas');c.width=c.height=128;const g=c.getContext('2d'),gr=g.createRadialGradient(64,64,0,64,64,64);
 gr.addColorStop(0,'rgba(255,250,240,.75)');gr.addColorStop(1,'rgba(255,250,240,0)');g.fillStyle=gr;g.fillRect(0,0,128,128);
 const puff=new THREE.SpriteMaterial({map:new THREE.CanvasTexture(c),transparent:true,opacity:.55,depthWrite:false}),sky=new THREE.Group();S.add(sky);
 for(let i=0;i<60;i++){const s=new THREE.Sprite(puff),k=2+Math.random()*4;s.scale.set(k*1.6,k,1);s.position.set((Math.random()-.5)*30,i<38?-4.5-Math.random()*2:Math.random()*6-1,i<38?Math.random()*7-4:-8-Math.random()*6);sky.add(s)}
 let mx=0;const move=e=>mx=e.clientX/innerWidth-.5;addEventListener('pointermove',move);
 function size(){const w=cv.clientWidth,ht=cv.clientHeight,wide=innerWidth>860;R.setPixelRatio(Math.min(devicePixelRatio,2));R.setSize(w,ht,false);C.aspect=w/ht;C.updateProjectionMatrix();
  C.position.set(0,4,wide?22:19);C.lookAt(0,.4,0);isle.position.x=wide?Math.min(4.4,C.aspect*3):0;isle.position.y=wide?.3:0}
 addEventListener('resize',size);size();
 let frame;const still=matchMedia('(prefers-reduced-motion:reduce)').matches;
 (function tick(n=0){if(!still){orb.position.y=2.9+Math.sin(n/900)*.15;leaf.rotation.y=n/1400;ring.rotation.z=n/3000;sky.position.x=Math.sin(n/9000)}
  isle.rotation.y+=(mx*.5-isle.rotation.y)*.04;R.render(S,C);frame=requestAnimationFrame(tick)})();

      return () => { cancelAnimationFrame(frame); removeEventListener('resize', size); removeEventListener('pointermove', move); R.dispose(); };
    } catch (e) { console.warn('3D unavailable', e); }
  }, []);
  return <canvas id="scene" ref={ref} aria-hidden="true" />;
}
