import { useEffect, useRef } from 'react'
import * as THREE from 'three'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { DRACOLoader } from 'three/examples/jsm/loaders/DRACOLoader.js'
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js'

export type BrainCanvasProps = {
  interactive?: boolean; pointCloud?: boolean; modelUrl?: string;
  onRegionSelect?: (id: string) => void; selectedRegion?: string | null;
  className?: string; failureMessage?: string; failureDetail?: string;
  variant?: 'brain' | 'ct' | 'mri' | 'network';
}
const regions: Record<string, [number, number, number]> = {
  parenchyma:[-.45,.35,.8], frontal:[0,.46,1], parietal:[.45,.8,.05],
  temporal:[.82,-.2,.25], occipital:[0,.2,-1], cerebellum:[0,-.62,-.65],
  brainstem:[0,-.78,.1], medulla:[0,-1.03,.1], ventricles:[.12,.1,.48],
  midline:[0,.3,.38], thalamus:[0,-.13,.45], hippocampus:[.52,-.34,.35],
  pituitary_sellar:[0,-.53,.75], skull:[-.95,.7,.25], extra_axial:[-.9,.05,.4], vessels:[.8,.35,.5]
}
function tube(points: THREE.Vector3[], color: number, radius = .015) {
  return new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(points), 24, radius, 6, false), new THREE.MeshBasicMaterial({color, transparent:true, opacity:.82}))
}
function dispose(object: THREE.Object3D) {
  object.traverse(o => {
    const mesh = o as THREE.Mesh
    mesh.geometry?.dispose()
    if (Array.isArray(mesh.material)) mesh.material.forEach(m=>m.dispose())
    else mesh.material?.dispose()
  })
}
export default function BrainCanvas({interactive=false, pointCloud=true, modelUrl='/models/brain.glb', onRegionSelect, selectedRegion, className='', failureMessage='Illustrative 3D model unavailable', failureDetail='Try a WebGL-capable browser.', variant='brain'}: BrainCanvasProps) {
  const host=useRef<HTMLDivElement>(null)
  const selection=useRef(selectedRegion); selection.current=selectedRegion
  const callback=useRef(onRegionSelect); callback.current=onRegionSelect
  useEffect(()=>{
    const el=host.current; if(!el) return
    const reduced=matchMedia('(prefers-reduced-motion: reduce)').matches
    const mobile=matchMedia('(max-width: 760px)').matches
    const scene=new THREE.Scene()
    const camera=new THREE.PerspectiveCamera(36,1,.1,60)
    camera.position.set(0,.22,variant==='network'?6.0:5.4)
    let renderer: THREE.WebGLRenderer
    const fail=()=>{ const d=document.createElement('div'); d.className='brain-model-placeholder'; d.textContent=failureMessage+' — '+failureDetail; el.appendChild(d); return d }
    try { renderer=new THREE.WebGLRenderer({alpha:true,antialias:!mobile,powerPreference:'low-power'}) } catch { const d=fail(); return ()=>d.remove() }
    renderer.setPixelRatio(Math.min(devicePixelRatio,mobile?1.25:1.8))
    renderer.setClearColor(0x000000,0)
    renderer.domElement.style.cssText='display:block;width:100%;height:100%;touch-action:none'
    renderer.domElement.setAttribute('aria-label','Illustrative rotating brain model')
    el.appendChild(renderer.domElement)
    const controls=new OrbitControls(camera,renderer.domElement)
    controls.enableDamping=true; controls.enablePan=false; controls.enableZoom=interactive
    controls.enableRotate=interactive; controls.autoRotate=!reduced; controls.autoRotateSpeed=.9
    controls.minDistance=3.2; controls.maxDistance=9
    controls.target.set(0,variant==='network'?-.15:0,0)
    scene.add(new THREE.HemisphereLight(0xc5e5ff,0x25426a,2.0))
    const key=new THREE.DirectionalLight(0xffffff,2.3); key.position.set(3,4,5); scene.add(key)
    const rim=new THREE.DirectionalLight(0x57aaff,2.4); rim.position.set(-4,1,-3); scene.add(rim)
    const group=new THREE.Group(); scene.add(group)
    const markers=new Map<string,THREE.Mesh>()
    const draco=new DRACOLoader(); draco.setDecoderPath('/draco/')
    const loader=new GLTFLoader(); loader.setDRACOLoader(draco)
    let closed=false, frame=0, visible=true, placeholder:HTMLDivElement|undefined
    loader.load(modelUrl, gltf=>{
      if(closed){dispose(gltf.scene);return}
      const model=gltf.scene
      const bounds=new THREE.Box3().setFromObject(model), center=bounds.getCenter(new THREE.Vector3()), size=bounds.getSize(new THREE.Vector3())
      const scale=2.35/Math.max(size.x,size.y,size.z,0.001)
      const centered=new THREE.Group(); centered.add(model); model.position.sub(center); centered.scale.setScalar(scale); group.add(centered)
      model.traverse(o=>{ if(!(o as THREE.Mesh).isMesh)return; const m=o as THREE.Mesh
        const old=m.material; if(Array.isArray(old))old.forEach(x=>x.dispose());else old.dispose()
        const scan=variant==='ct'||variant==='mri'
        m.material=new THREE.MeshStandardMaterial({color:variant==='ct'?0xbac9d8:variant==='mri'?0x7698bc:0x538cf3,emissive:scan?0x10233a:0x103879,emissiveIntensity:.24,roughness:.64,metalness:.12,transparent:scan||variant==='network'||pointCloud,opacity:scan?.38:variant==='network'?.48:pointCloud?.78:1,side:THREE.DoubleSide,depthWrite:!(scan||variant==='network')})
      })
      el.classList.add('brain-model-ready')
      if(variant==='ct'||variant==='mri'){
        const c=variant==='ct'?0xc8e8fa:0x8bb6ff
        for(let i=0;i<7;i++){
          const ring=new THREE.Mesh(new THREE.TorusGeometry(.99-Math.abs(i-3)*.035,.012,6,72),new THREE.MeshBasicMaterial({color:c,transparent:true,opacity:.38}))
          ring.rotation.x=Math.PI/2;ring.position.y=(i-3)*.22;group.add(ring)
        }
        const ring=new THREE.Mesh(new THREE.TorusGeometry(1.42,.035,10,90),new THREE.MeshStandardMaterial({color:c,metalness:.5,roughness:.3}));ring.rotation.y=Math.PI/2;group.add(ring)
        const plane=new THREE.Mesh(new THREE.CircleGeometry(1.02,64),new THREE.MeshBasicMaterial({color:c,transparent:true,opacity:.10,side:THREE.DoubleSide,depthWrite:false}));plane.rotation.x=-Math.PI/2;group.add(plane)
      }
      if(variant==='network'){
        // Schematic brainstem and nerve paths; not patient anatomy or segmentation.
        group.add(tube([new THREE.Vector3(0,-.4,0),new THREE.Vector3(.04,-.83,.05),new THREE.Vector3(0,-1.35,.1)],0xe1b5ff,.095))
        for(let i=0;i<14;i++){
          const a=i*Math.PI*2/14, x=Math.cos(a), z=Math.sin(a)
          const path=[new THREE.Vector3(0,-.7,0),new THREE.Vector3(x*.55,-.23,z*.55),new THREE.Vector3(x*.87,.32,z*.87),new THREE.Vector3(x*.65,.83,z*.65)]
          group.add(tube(path,i%2?0x55d9ff:0xf48ca1,.012))
          const node=new THREE.Mesh(new THREE.SphereGeometry(.035,8,8),new THREE.MeshBasicMaterial({color:i%2?0x55d9ff:0xf48ca1}));node.position.copy(path[3]);group.add(node)
        }
      }
      if(interactive){for(const [id,p] of Object.entries(regions)){
        const marker=new THREE.Mesh(new THREE.SphereGeometry(.075,14,12),new THREE.MeshBasicMaterial({color:0xffdc85,depthTest:false,transparent:true,opacity:.95}));marker.position.set(...p);marker.visible=false;group.add(marker);markers.set(id,marker)
      }}
    },undefined,()=>{if(!closed)placeholder=fail()})
    const resize=()=>{const w=Math.max(1,el.clientWidth),h=Math.max(1,el.clientHeight);renderer.setSize(w,h,false);camera.aspect=w/h;camera.updateProjectionMatrix()}
    const ro=new ResizeObserver(resize);ro.observe(el);resize()
    const io=new IntersectionObserver(([e])=>{visible=e.isIntersecting},{threshold:.02});io.observe(el)
    let downX=0,downY=0
    const down=(e:PointerEvent)=>{downX=e.clientX;downY=e.clientY}
    const up=(e:PointerEvent)=>{if(!callback.current||Math.hypot(e.clientX-downX,e.clientY-downY)>5)return;const rect=renderer.domElement.getBoundingClientRect();const ray=new THREE.Raycaster();ray.setFromCamera(new THREE.Vector2((e.clientX-rect.left)/rect.width*2-1,-(e.clientY-rect.top)/rect.height*2+1),camera);const active=[...markers.entries()].find(([,m])=>m.visible&&ray.intersectObject(m).length);if(active)callback.current(active[0])}
    renderer.domElement.addEventListener('pointerdown',down);renderer.domElement.addEventListener('pointerup',up)
    const tick=()=>{if(visible&&!document.hidden){markers.forEach((m,id)=>m.visible=selection.current===id);controls.update();renderer.render(scene,camera)}frame=requestAnimationFrame(tick)};frame=requestAnimationFrame(tick)
    return ()=>{closed=true;cancelAnimationFrame(frame);io.disconnect();ro.disconnect();controls.dispose();renderer.domElement.removeEventListener('pointerdown',down);renderer.domElement.removeEventListener('pointerup',up);dispose(scene);draco.dispose();renderer.dispose();renderer.domElement.remove();placeholder?.remove();el.classList.remove('brain-model-ready')}
  },[interactive,pointCloud,modelUrl,variant,failureMessage,failureDetail])
  return <div ref={host} className={`brain-canvas ${className}`} />
}
