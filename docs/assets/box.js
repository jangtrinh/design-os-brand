/* The tea box, folded on its own creases. box.json comes from the tool; the print is the sheet that goes to the printer. */
window.foldingBox = async ({ stage, root, stamp, live, handle, slider }) => {
  const { THREE: T } = window.CK3D, clamp = x => Math.max(0, Math.min(1, x)), lerp = (a, b, u) => a + (b - a) * u, inout = x => (x = clamp(x), x * x * x * (x * (x * 6 - 15) + 10))
  const [data, print] = await Promise.all([fetch(root + 'box.json' + stamp).then(r => r.json()), new T.TextureLoader().loadAsync(root + 'img/sheet.webp')])
  const gl = new T.WebGLRenderer({ alpha: true, antialias: true, powerPreference: 'low-power' }), scene = new T.Scene(), eye = new T.PerspectiveCamera(24, 1, 80, 4000)
  gl.shadowMap.enabled = true; gl.shadowMap.type = T.PCFShadowMap; gl.setClearColor(0, 0)
  print.colorSpace = T.SRGBColorSpace; print.anisotropy = gl.capabilities.getMaxAnisotropy()
  const [PW, PH] = data.page, BOARD = .45
  const front = new T.MeshLambertMaterial({ map: print }), back = new T.MeshLambertMaterial({ color: '#f4f1ea', side: T.BackSide }), edge = new T.MeshLambertMaterial({ color: '#e9e6dd', side: T.DoubleSide })
  // when each piece folds, from the flat sheet to the shut box
  const WHEN = { left: [.04, .4], right: [.08, .44], glue: [.12, .4], back: [.24, .6], 'bottom-left': [.46, .62], 'bottom-right': [.48, .64], 'base-tuck': [.5, .66], base: [.56, .78], 'top-left': [.6, .76], 'top-right': [.62, .78], 'lid-tuck': [.64, .8], lid: [.74, 1] }
  const UNDER = { glue: .5, 'top-left': .5, 'top-right': .5, 'bottom-left': .5, 'bottom-right': .5 }
  const pack = new T.Group(), parts = {}
  for (const p of data.panels) {
    const g = new T.Group(), shape = new T.Shape(p.ring.map(([x, y]) => new T.Vector2(x, -y))), face = new T.ShapeGeometry(shape), at = face.attributes.position, uv = face.attributes.uv, dz = -(UNDER[p.name] || 0)
    for (let i = 0; i < at.count; i++) uv.setXY(i, at.getX(i) / PW, 1 + at.getY(i) / PH)
    const a = new T.Mesh(face, front), b = new T.Mesh(face, back); a.position.z = dz; b.position.z = dz - BOARD
    // the white of the board shows where the knife cut, never along a crease
    const creases = data.panels.filter(q => q.on && (q === p || q.on === p.name)), on = (q, x, y) => Math.abs((x - q.at[0]) * q.axis[1] - (y - q.at[1]) * q.axis[0]) < .05 * Math.hypot(...q.axis)
    const rim = [], pts = p.ring; pts.forEach(([x, y], i) => { const [u, v] = pts[(i + 1) % pts.length]; if (creases.some(q => on(q, x, y) && on(q, u, v))) return; rim.push(x, -y, dz, u, -v, dz, x, -y, dz - BOARD, u, -v, dz, u, -v, dz - BOARD, x, -y, dz - BOARD) })
    const strip = new T.BufferGeometry(); strip.setAttribute('position', new T.Float32BufferAttribute(rim, 3)); strip.computeVertexNormals()
    const c = new T.Mesh(strip, edge); for (const m of [a, b]) { m.castShadow = m.receiveShadow = true } g.add(a, b, c); g.matrixAutoUpdate = false
    parts[p.name] = { ...p, g }; (p.on ? parts[p.on].g : pack).add(g)
    if (p.on) { parts[p.name].axis = new T.Vector3(p.axis[0], -p.axis[1], 0).normalize(); parts[p.name].point = new T.Vector3(p.at[0], -p.at[1], 0) }
  }
  const FX = 117.335, FY = -138.22, body = new T.Group(), turn = new T.Group(); pack.position.set(-FX, -FY, 0); body.add(pack); turn.add(body); scene.add(turn)
  const floor = new T.Mesh(new T.PlaneGeometry(4000, 4000), new T.ShadowMaterial({ color: '#235142', opacity: .3 })); floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true; scene.add(floor)
  const SUNS = 8; for (let i = 0; i < SUNS; i++) {
    const sun = new T.DirectionalLight('#fffdf6', 2.1 / SUNS), a = i * 2.4, r = 20 * Math.sqrt(i / SUNS); sun.castShadow = true; sun.shadow.mapSize.set(1024, 1024); sun.shadow.radius = 9; sun.shadow.bias = -.0008; sun.shadow.normalBias = .6
    Object.assign(sun.shadow.camera, { left: -300, right: 300, top: 300, bottom: -300, near: 50, far: 1400 }); sun.position.set(-330 + Math.cos(a) * r, 420 + Math.sin(a) * r, 330 + Math.sin(a * 1.7) * r); scene.add(sun, sun.target)
  }
  scene.add(new T.HemisphereLight('#ffffff', '#dfe3c9', 2.0)); const lamp = new T.PointLight('#fffbf0', 24000, 0, 2); lamp.position.set(-70, 210, 190); scene.add(lamp)
  // where the box meets the table almost no light gets in
  const dab = document.createElement('canvas'); dab.width = dab.height = 256; const pen = dab.getContext('2d'); pen.filter = 'blur(13px)'; pen.fillStyle = '#1d3a2c'; pen.fillRect(40, 56, 176, 144)
  const ground = new T.Mesh(new T.PlaneGeometry(78.2 * 256 / 176 + 6, 48.2 * 256 / 144 + 6), new T.MeshBasicMaterial({ map: new T.CanvasTexture(dab), transparent: true, depthWrite: false })); ground.rotation.x = -Math.PI / 2; ground.position.y = .15 - 60; turn.add(ground)
  const m1 = new T.Matrix4(), m2 = new T.Matrix4()
  let W, H, free, fold = live ? 0 : 1, yaw = 0, dirty = false
  const pose = p => {
    for (const n in WHEN) { const f = parts[n], [a, b] = WHEN[n], q = f.angle * Math.PI / 180 * inout((p - a) / (b - a)); f.g.matrix.makeTranslation(f.point.x, f.point.y, 0).multiply(m1.makeRotationAxis(f.axis, q)).multiply(m2.makeTranslation(-f.point.x, -f.point.y, 0)) }
    // flat, it hangs over the table and leans back; shut, it stands on it. The turn is about the middle of the box.
    const s = inout((p - .1) / .75), low = inout((p - .52) / .42); body.position.z = lerp(0, 24.1, s); turn.rotation.set(lerp(-.62, 0, s), yaw, 0, 'YXZ'); turn.position.set(lerp(-32, 0, s), lerp(128, 60, low), 0)
    return low
  }
  // the box gets the largest place the words leave free, and never stands on them
  const shape = [...document.querySelectorAll('.hero h1 b')], say = document.querySelector('.hero .say'), seats = {}, corner = new T.Vector3()
  const look = (k, s) => {
    const far = H / (2 * Math.tan(eye.fov * Math.PI / 360) * k), az = lerp(.1, .52, s), el = lerp(.42, .3, s)
    eye.clearViewOffset(); eye.position.set(Math.sin(az) * Math.cos(el) * far, 60 + Math.sin(el) * far, Math.cos(az) * Math.cos(el) * far); eye.lookAt(0, 60, 0); eye.near = far * .4; eye.far = far * 2.4; eye.updateProjectionMatrix(); eye.updateMatrixWorld()
  }
  const extent = () => { scene.updateMatrixWorld(); const b = [1e9, 1e9, -1e9, -1e9]; for (const n in parts) for (const [x, y] of parts[n].ring) { corner.set(x, -y, 0).applyMatrix4(parts[n].g.matrixWorld).project(eye); const X = (corner.x + 1) / 2 * W, Y = (1 - corner.y) / 2 * H; b[0] = Math.min(b[0], X); b[1] = Math.min(b[1], Y); b[2] = Math.max(b[2], X); b[3] = Math.max(b[3], Y) } return b }
  const place = () => {
    const line = b => { const p = b.parentNode; return { right: p.offsetLeft + b.offsetWidth, foot: p.offsetTop + p.offsetHeight } }, lines = shape.map(line), side = shape[0].parentNode.offsetLeft, last = lines.at(-1).foot, under = say.offsetTop + say.offsetHeight, foot = handle.offsetTop || H - 80
    free = W < H * .95 ? (say.offsetTop - last > foot - under ? [side, last, W - side, say.offsetTop] : [side, under, W - side, foot]) : [Math.max(lines[1].right, lines[2].right) + W * .025, lines[0].foot - H * .01, W - side * .6, foot]
    free[1] += 14; free[3] -= 14
    const was = yaw; yaw = 0
    for (const s of [0, 1]) { let k = 2; pose(s); for (let i = 0; i < 5; i++) { look(k, s); const b = extent(); k *= Math.min((free[2] - free[0]) / (b[2] - b[0]), (free[3] - free[1]) / (b[3] - b[1]), s ? H * .56 / (b[3] - b[1]) : 9) } look(k, s); const b = extent(); seats[s] = { k: k * (s ? .94 : .98), x: (free[0] + free[2] - b[0] - b[2]) / 2, y: (free[1] + free[3] - b[1] - b[3]) / 2 } }
    yaw = was
  }
  const draw = () => {
    dirty = false; const s = pose(fold), [a, b] = [seats[0], seats[1]]; let k = lerp(a.k, b.k, s), x = lerp(a.x, b.x, s), y = lerp(a.y, b.y, s)
    const aim = () => { look(k, s); eye.setViewOffset(W, H, -x, -y, W, H); eye.updateProjectionMatrix(); return extent() }
    // half folded, the lid stands up: make room for it
    for (let i = 0; i < 3; i++) { const e = aim(); k *= Math.min(1, (free[2] - free[0]) / (e[2] - e[0]), (free[3] - free[1]) / (e[3] - e[1])) }
    const e = aim(); x += Math.max(0, free[0] - e[0]) + Math.min(0, free[2] - e[2]); y += Math.max(0, free[1] - e[1]) + Math.min(0, free[3] - e[3]); aim()
    ground.material.opacity = inout((fold - .5) / .4); gl.render(scene, eye)
  }
  const redraw = () => { if (!dirty) { dirty = true; requestAnimationFrame(draw) } }
  const size = () => { W = stage.clientWidth; H = stage.clientHeight; gl.setPixelRatio(2); gl.setSize(W, H, false); place(); redraw() }
  const c = gl.domElement; c.tabIndex = 0; c.setAttribute('aria-label', stage.getAttribute('aria-label')); c.setAttribute('role', 'img')
  handle.hidden = false; size(); draw(); stage.append(c); stage.querySelector('.still').remove(); new ResizeObserver(size).observe(stage); document.fonts.ready.then(size)

  const show = slider(handle.querySelector('.slide'), 100, 5, v => { cancelAnimationFrame(run); fold = v / 100; redraw() })
  let run = 0; const go = (to, ms) => { const from = fold, t0 = performance.now(); const step = t => { const u = clamp((t - t0) / ms); fold = lerp(from, to, u); show(fold * 100); draw(); if (u < 1) run = requestAnimationFrame(step) }; run = requestAnimationFrame(step) }
  show(fold * 100); if (live) setTimeout(() => go(1, 3400), 350)

  // drag to turn; it keeps a little of its speed
  let held = null, speed = 0; const spin = () => { if (held !== null || Math.abs(speed) < .0004) return; yaw += speed; speed *= .94; redraw(); requestAnimationFrame(spin) }
  c.addEventListener('pointerdown', e => { held = e.clientX; speed = 0; c.setPointerCapture(e.pointerId) })
  c.addEventListener('pointermove', e => { if (held === null) return; speed = (e.clientX - held) * .008; yaw += speed; held = e.clientX; redraw() })
  for (const n of ['pointerup', 'pointercancel']) c.addEventListener(n, () => { if (held !== null) { held = null; if (live) spin() } })
  c.addEventListener('keydown', e => { const by = { ArrowLeft: -.15, ArrowRight: .15 }[e.key]; if (by) { e.preventDefault(); yaw += by; redraw() } })
  window.boxAt = (p, y = 0) => { cancelAnimationFrame(run); fold = p; yaw = y; show(p * 100); draw(); return extent() }
}
