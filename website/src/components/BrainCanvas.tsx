import { useEffect, useRef } from 'react'
import * as THREE from 'three'

export default function BrainCanvas() {
  const host = useRef<HTMLDivElement>(null)

  useEffect(() => {
    const el = host.current
    if (!el) return
    const scene = new THREE.Scene()
    const camera = new THREE.PerspectiveCamera(55, 1, 0.1, 100)
    camera.position.z = 5.2
    const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true })
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2))
    el.appendChild(renderer.domElement)

    // procedural brain-like point cloud: two ellipsoid lobes with a gap and folds
    const N = 9000
    const pos = new Float32Array(N * 3)
    for (let i = 0; i < N; i++) {
      const side = i % 2 === 0 ? -1 : 1
      const u = Math.random() * Math.PI * 2
      const v = Math.acos(2 * Math.random() - 1)
      const fold = 1 + 0.08 * Math.sin(7 * u) * Math.sin(6 * v)
      const x = side * 0.62 + 0.95 * Math.sin(v) * Math.cos(u) * fold * 0.78
      const y = 1.05 * Math.cos(v) * fold * 0.82
      const z = 1.35 * Math.sin(v) * Math.sin(u) * fold
      pos.set([x, y, z], i * 3)
    }
    const geo = new THREE.BufferGeometry()
    geo.setAttribute('position', new THREE.BufferAttribute(pos, 3))
    const mat = new THREE.PointsMaterial({ color: 0x4d8dff, size: 0.022, transparent: true, opacity: 0.85 })
    const brain = new THREE.Points(geo, mat)
    scene.add(brain)

    function resize() {
      const w = el!.clientWidth
      const h = el!.clientHeight
      renderer.setSize(w, h)
      camera.aspect = w / h
      camera.updateProjectionMatrix()
    }
    resize()
    window.addEventListener('resize', resize)

    let mx = 0
    let my = 0
    const onMove = (e: MouseEvent) => {
      mx = (e.clientX / window.innerWidth - 0.5) * 2
      my = (e.clientY / window.innerHeight - 0.5) * 2
    }
    window.addEventListener('mousemove', onMove)

    let raf = 0
    const tick = () => {
      brain.rotation.y += 0.0025
      brain.rotation.x += (my * 0.25 - brain.rotation.x) * 0.04
      brain.position.x += (mx * 0.25 - brain.position.x) * 0.04
      renderer.render(scene, camera)
      raf = requestAnimationFrame(tick)
    }
    tick()

    return () => {
      cancelAnimationFrame(raf)
      window.removeEventListener('resize', resize)
      window.removeEventListener('mousemove', onMove)
      geo.dispose()
      mat.dispose()
      renderer.dispose()
      el.removeChild(renderer.domElement)
    }
  }, [])

  return <div ref={host} className="h-full w-full" />
}