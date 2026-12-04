import { useEffect, useRef } from 'react'
import * as THREE from 'three'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { DRACOLoader } from 'three/examples/jsm/loaders/DRACOLoader.js'
import { MeshSurfaceSampler } from 'three/examples/jsm/math/MeshSurfaceSampler.js'

export type BrainCanvasProps = {
  interactive?: boolean
  pointCloud?: boolean
  modelUrl?: string
  onRegionSelect?: (id: string) => void
  selectedRegion?: string | null
  className?: string
  failureMessage?: string
  failureDetail?: string
}

const regionPoints: Record<string, [number, number, number]> = {
  skull: [-0.92, 0.74, 0.18], extra_axial: [-0.98, 0.04, 0.56], parenchyma: [-0.28, 0.12, 0.82],
  ventricles: [0.08, 0.06, 0.96], midline: [0, -0.02, 1.15], pituitary_sellar: [0.16, -0.62, 0.84], vessels: [0.84, 0.42, 0.54],
}

export default function BrainCanvas({ interactive = false, pointCloud = true, modelUrl = '/models/brain.glb', onRegionSelect, selectedRegion, className = '', failureMessage = 'Illustrative 3D model unavailable', failureDetail = 'Provide a compatible GLB to replace this illustrative placeholder.' }: BrainCanvasProps) {
  const host = useRef<HTMLDivElement>(null)
  const selectedRef = useRef(selectedRegion)
  const selectRef = useRef(onRegionSelect)
  selectedRef.current = selectedRegion
  selectRef.current = onRegionSelect

  useEffect(() => {
    const el = host.current
    if (!el) return
    const mobile = window.matchMedia('(max-width: 700px)').matches || navigator.maxTouchPoints > 1
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    const scene = new THREE.Scene()
    const camera = new THREE.PerspectiveCamera(42, 1, 0.1, 100)
    camera.position.set(0, 0.05, 4.7)
    let renderer: THREE.WebGLRenderer
    try { renderer = new THREE.WebGLRenderer({ antialias: !mobile, alpha: true, powerPreference: 'high-performance' }) } catch {
      el.innerHTML = `<div class="brain-model-placeholder" role="img" aria-label="${failureMessage}"><span>${failureMessage}</span>${failureDetail ? `<small>${failureDetail}</small>` : ''}</div>`
      return () => { el.innerHTML = '' }
    }
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, mobile ? 1.5 : 2))
    renderer.setClearColor(0x000000, 0)
    renderer.domElement.setAttribute('aria-hidden', 'true')
    renderer.domElement.style.display = 'block'; renderer.domElement.style.width = '100%'; renderer.domElement.style.height = '100%'; renderer.domElement.style.touchAction = 'none'
    el.appendChild(renderer.domElement)

    const root = new THREE.Group(); root.rotation.x = -0.08; scene.add(root)
    const hitGroup = new THREE.Group(); scene.add(hitGroup)
    const raycaster = new THREE.Raycaster(); const pointer = new THREE.Vector2()
    let brain: THREE.Object3D | null = null
    let sampled: THREE.Points | null = null
    let wire: THREE.LineSegments | null = null
    let meshMaterials: THREE.MeshPhysicalMaterial[] = []
    let visible = true; let hidden = document.hidden; let raf = 0; let disposed = false
    let dragging = false; let moved = false; let lastX = 0; let velocity = 0; let idleAt = performance.now()

    const showPlaceholder = (message: string) => { if (!disposed) el.insertAdjacentHTML('beforeend', `<div class="brain-model-placeholder" role="img" aria-label="${message}"><span>${message}</span>${failureDetail ? `<small>${failureDetail}</small>` : ''}</div>`) }
    const draco = new DRACOLoader(); draco.setDecoderPath('/draco/')
    const loader = new GLTFLoader(); loader.setDRACOLoader(draco)
    loader.load(modelUrl, (gltf) => {
      if (disposed) return
      brain = gltf.scene
      const bounds = new THREE.Box3().setFromObject(brain)
      const center = bounds.getCenter(new THREE.Vector3()); const size = bounds.getSize(new THREE.Vector3())
      const scale = 2.35 / Math.max(size.x, size.y, size.z)
      brain.position.sub(center).multiplyScalar(scale); brain.scale.setScalar(scale); root.add(brain); brain.updateWorldMatrix(true, true)
      brain.traverse((object) => {
        if (!(object as THREE.Mesh).isMesh) return
        const mesh = object as THREE.Mesh
        const material = new THREE.MeshPhysicalMaterial({ color: 0x2f6bff, emissive: 0x0b3bce, emissiveIntensity: 1.2, roughness: .46, metalness: .08, transparent: true, opacity: .24, side: THREE.DoubleSide, depthWrite: false })
        mesh.material = material; meshMaterials.push(material)
        if (pointCloud) {
          const sampler = new MeshSurfaceSampler(mesh).build()
          const count = reduced ? 1400 : mobile ? 4000 : 12000
          const positions = new Float32Array(count * 3); const point = new THREE.Vector3()
          for (let i = 0; i < count; i += 1) { sampler.sample(point); point.applyMatrix4(mesh.matrixWorld); positions.set([point.x, point.y, point.z], i * 3) }
          const geometry = new THREE.BufferGeometry(); geometry.setAttribute('position', new THREE.BufferAttribute(positions, 3)); geometry.computeBoundingSphere()
          const points = new THREE.Points(geometry, new THREE.PointsMaterial({ color: 0x62b8ff, size: mobile ? .012 : .008, transparent: true, opacity: .62, blending: THREE.AdditiveBlending, depthWrite: false }));
          if (!sampled) { sampled = points; root.add(points) }
        }
        const edges = new THREE.EdgesGeometry(mesh.geometry, 25); const line = new THREE.LineSegments(edges, new THREE.LineBasicMaterial({ color: 0x4d8dff, transparent: true, opacity: .055, blending: THREE.AdditiveBlending })); line.position.copy(mesh.position); line.rotation.copy(mesh.rotation); line.scale.copy(mesh.scale); if (!wire) { wire = line; root.add(line) }
      })
      el.classList.add('brain-model-ready')
      const hitGeometry = new THREE.SphereGeometry(.27, 12, 8)
      Object.entries(regionPoints).forEach(([id, point]) => { const hit = new THREE.Mesh(hitGeometry, new THREE.MeshBasicMaterial({ transparent: true, opacity: 0, depthWrite: false })); hit.position.set(...point); hit.userData.region = id; hitGroup.add(hit) })
    }, undefined, () => showPlaceholder(failureMessage))

    const onPointerDown = (event: PointerEvent) => { dragging = true; moved = false; lastX = event.clientX; velocity = 0; idleAt = performance.now(); renderer.domElement.setPointerCapture?.(event.pointerId) }
    const onPointerMove = (event: PointerEvent) => { if (!dragging) return; const dx = event.clientX - lastX; if (Math.abs(dx) > 1) moved = true; velocity = dx * .006; lastX = event.clientX; if (brain) brain.rotation.y += velocity }
    const onPointerUp = (event: PointerEvent) => { dragging = false; idleAt = performance.now(); if (!moved && interactive && selectRef.current && hitGroup.children.length) { const rect = renderer.domElement.getBoundingClientRect(); pointer.x = ((event.clientX - rect.left) / rect.width) * 2 - 1; pointer.y = -((event.clientY - rect.top) / rect.height) * 2 + 1; raycaster.setFromCamera(pointer, camera); const hit = raycaster.intersectObjects(hitGroup.children, false)[0]; if (hit?.object.userData.region) selectRef.current(hit.object.userData.region as string) } }
    renderer.domElement.addEventListener('pointerdown', onPointerDown); renderer.domElement.addEventListener('pointermove', onPointerMove); renderer.domElement.addEventListener('pointerup', onPointerUp); renderer.domElement.addEventListener('pointercancel', onPointerUp)
    const observer = new IntersectionObserver(([entry]) => { visible = entry.isIntersecting }, { threshold: .05 }); observer.observe(el)
    const onVisibility = () => { hidden = document.hidden }; document.addEventListener('visibilitychange', onVisibility)
    const resize = () => { const width = Math.max(1, el.clientWidth); const height = Math.max(1, el.clientHeight); renderer.setSize(width, height, false); camera.aspect = width / height; camera.updateProjectionMatrix() }; resize(); window.addEventListener('resize', resize)
    const tick = (time: number) => { if (visible && !hidden) { if (brain) { if (!dragging) { brain.rotation.y += velocity; velocity *= .94; if (time - idleAt > 2000 && !reduced) brain.rotation.y += mobile ? .0008 : .0011 }; brain.rotation.x += ((Math.sin(time * .00045) * .035) - brain.rotation.x) * .02; brain.position.y = Math.sin(time * .0007) * .025 } if (sampled) (sampled.material as THREE.PointsMaterial).opacity = reduced ? .78 : .7 + Math.sin(time * .0013) * .12; hitGroup.children.forEach((mesh, index) => { const id = Object.keys(regionPoints)[index]; const active = selectedRef.current === id; mesh.scale.setScalar(active ? 1.25 + Math.sin(time * .003) * .08 : 1) }); renderer.render(scene, camera) } raf = requestAnimationFrame(tick) }; raf = requestAnimationFrame(tick)
    return () => { disposed = true; cancelAnimationFrame(raf); observer.disconnect(); document.removeEventListener('visibilitychange', onVisibility); window.removeEventListener('resize', resize); renderer.domElement.removeEventListener('pointerdown', onPointerDown); renderer.domElement.removeEventListener('pointermove', onPointerMove); renderer.domElement.removeEventListener('pointerup', onPointerUp); renderer.domElement.removeEventListener('pointercancel', onPointerUp); root.traverse((object) => { const mesh = object as THREE.Mesh; if (mesh.geometry) mesh.geometry.dispose(); const material = mesh.material; if (Array.isArray(material)) material.forEach((item) => item.dispose()); else if (material) material.dispose() }); hitGroup.traverse((object) => { const mesh = object as THREE.Mesh; mesh.geometry?.dispose(); const material = mesh.material; if (Array.isArray(material)) material.forEach((item) => item.dispose()); else if (material) material.dispose() }); draco.dispose(); renderer.dispose(); if (el.contains(renderer.domElement)) el.removeChild(renderer.domElement); el.querySelector('.brain-model-placeholder')?.remove() }
  }, [interactive, pointCloud, modelUrl, failureMessage, failureDetail])

  return <div ref={host} className={`brain-canvas ${className}`} />
}
