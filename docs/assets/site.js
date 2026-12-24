/* The moving parts of the page. Without this file every word and picture is still there. */
(() => {
  const root = document.body.dataset.root + 'assets/', stamp = '?v=' + document.body.dataset.stamp, live = document.documentElement.classList.contains('live')
  const $ = (q, at = document) => at.querySelector(q), $$ = (q, at = document) => [...at.querySelectorAll(q)]
  const clamp = x => Math.max(0, Math.min(1, x)), lerp = (a, b, u) => a + (b - a) * u
  const out5 = x => 1 - (1 - clamp(x)) ** 5, in3 = x => clamp(x) ** 3, inout = x => (x = clamp(x), x < .5 ? 4 * x ** 3 : 1 - (-2 * x + 2) ** 3 / 2)
  const near = (el, then, margin = '60%') => { const o = new IntersectionObserver(e => { if (e.some(x => x.isIntersecting)) { o.disconnect(); then() } }, { rootMargin: margin }); o.observe(el) }

  // ---- copy ----
  document.addEventListener('click', async e => {
    const b = e.target.closest('[data-copy]'); if (!b) return
    const text = $('#' + b.dataset.copy), said = $('#said'), was = b.dataset.was ??= b.textContent
    try { await navigator.clipboard.writeText(text.textContent) } catch { getSelection().selectAllChildren(text); return }
    b.textContent = said.textContent = said.dataset.copied; clearTimeout(b.wait); b.wait = setTimeout(() => { b.textContent = was; said.textContent = '' }, 1800)
  })

  // ---- a slider that belongs to the page ----
  function slider(el, max, step, moved) {
    let value = +el.getAttribute('aria-valuenow'); const show = v => { value = Math.max(0, Math.min(max, v)); el.style.setProperty('--at', value / max); el.setAttribute('aria-valuenow', Math.round(value)) }
    const from = e => { const r = el.getBoundingClientRect(); show((e.clientX - r.left) / r.width * max); moved(value) }
    el.addEventListener('pointerdown', e => { el.setPointerCapture(e.pointerId); el.held = true; from(e) })
    el.addEventListener('pointermove', e => el.held && from(e)); for (const n of ['pointerup', 'pointercancel']) el.addEventListener(n, () => { el.held = false })
    el.addEventListener('keydown', e => {
      const by = { ArrowRight: step, ArrowUp: step, ArrowLeft: -step, ArrowDown: -step, PageUp: step * 4, PageDown: -step * 4, Home: -max, End: max }[e.key]
      if (by) { e.preventDefault(); show(value + by); moved(value) }
    })
    show(value); return show
  }

  // ---- the box ----
  const stage = $('.stage3d')
  const script = src => new Promise((ok, no) => { const s = document.createElement('script'); s.src = src; s.onload = ok; s.onerror = no; document.head.append(s) })
  Promise.all([script(root + 'vendor/three.iife.js'), script(root + 'box.js' + stamp)])
    .then(() => window.foldingBox({ stage, root, stamp, live, handle: $('.fold'), slider }))
    .catch(() => stage.classList.add('plain'))

  // ---- the mark being made ----
  const story = $('.story'); near(story, () => fetch(root + 'mark.json' + stamp).then(r => r.json()).then(tell), '120%')
  function tell(LG) {
    const NS = 'http://www.w3.org/2000/svg', el = (tag, at, into) => { const e = document.createElementNS(NS, tag); for (const k in at) e.setAttribute(k, at[k]); into?.append(e); return e }
    const pin = $('.pin', story), ask = $('.ask', story), beats = $$('li', story).map(li => $$('b', li)), [BL, BT, BR, BB] = LG.box, BW = BR - BL, BH = BB - BT, MX = (BL + BR) / 2
    const PINE = '#235142', LEAF = '#54a44c', GROUND = '#e3ead8', PAPER = '#fbfaf5'
    const mix = (a, b, u) => { const n = x => [1, 3, 5].map(i => parseInt(x.slice(i, i + 2), 16)), p = n(a), q = n(b); return `rgb(${p.map((v, i) => Math.round(lerp(v, q[i], u)))})` }
    const sheet = Object.assign(new Image(), { src: root + 'img/sheet.webp', alt: '', className: 'sheet' }); sheet.style.visibility = 'hidden'; pin.append(sheet)
    const svg = el('svg', { 'aria-hidden': 'true' }); pin.append(svg)
    const drafts = LG.drafts.map(d => { const g = el('g', {}, svg), [x, y, w, h] = d.box.split(' ').map(Number); return { g, cx: x + w / 2, cy: y + h / 2, w, h, parts: d.parts.map(([d, fill]) => el('path', { d, fill }, g)) } })
    const seat = el('g', {}, svg), logo = el('g', { id: 'mark' }, seat), again = [0, 1, 2].map(() => el('use', { href: '#mark' }, el('g', {}, svg)).parentNode), clip = el('clipPath', { id: 'climbs' }, el('defs', {}, svg)), sweep = el('rect', { x: BL - 1, y: -100, width: 0, height: 200 }, clip)
    const land = el('g', { 'clip-path': 'url(#climbs)' }, logo), hill = el('path', { d: LG.hill }, land)
    const inside = el('clipPath', { id: 'hill' }, $('defs', svg)); el('path', { d: LG.hill }, inside)
    const way = el('g', { 'clip-path': 'url(#hill)', 'stroke-linecap': 'round' }, land), road = LG.road.slice(1).map(([x, y, n], i) => el('path', { d: `M${LG.road[i][0]} ${LG.road[i][1]}L${x} ${y}`, 'stroke-width': n }, way))
    const glyph = LG.glyphs.map(g => { const e = el('g', {}, logo); return { ...g, e, body: el('path', { d: g.d }, e), old: g.grave && el('path', { d: g.grave }, e), now: g.stroke && el('path', { d: g.stroke }, e) } })
    const e = glyph.find(g => g.old), OLD = e.old.getBBox(), NEW = e.now.getBBox()
    beats.forEach(words => words.forEach((w, i) => w.style.setProperty('--n', i)))
    const items = $$('li', story), CUES = [0, .9, 1.95, 2.97, 3.98, 4.9]; let W, H, HEAD, ROOM, tall, FULL, CX, CY, S, LAD, shown = -1
    // the words keep the top; the drawing gets the middle of what is left
    const lay = (w = pin.clientWidth, h = pin.clientHeight, head = $('ol', story).offsetTop + Math.max(...items.map(li => li.offsetHeight)) + h * .02) => {
      W = w; H = h; HEAD = head; ROOM = H - HEAD; tall = W < H * .9; svg.setAttribute('viewBox', `0 0 ${W} ${H}`)
      FULL = Math.min(W * (tall ? .88 : .74), ROOM * .8 * BW / BH); CX = W / 2; CY = HEAD + ROOM / 2
      const top = head && $('ol', story).offsetTop + items[5].offsetHeight + h * .02, s = Math.min(W * (tall ? .96 : .7), (H - top) * .95 * 297.9 / 276.45), sh = s * 276.45 / 297.9; S = { w: s, h: sh, x: tall ? (W - s) / 2 : W * .56 - s / 2, y: top + (H - top - sh) / 2, k: s / 297.9 }
      sheet.style.width = s + 'px'; sheet.style.transform = `translate(${S.x}px,${S.y}px)`
      const sizes = tall ? [1, .5, .25] : [1, .5, .25, .125], gap = W * .05, a = Math.min(W * (tall ? .44 : .34), ROOM * .7 * BW / BH), all = a * sizes.reduce((x, y) => x + y) + gap * (sizes.length - 1); let x = (W - all) / 2
      LAD = sizes.map(z => { const one = { w: a * z, x, y: CY + a * BH / BW / 2 }; x += a * z + gap; return one })
    }
    const put = (g, x, y, s, turn, cx, cy) => g.setAttribute('transform', `translate(${x.toFixed(2)} ${y.toFixed(2)}) rotate(${turn.toFixed(2)}) scale(${s.toFixed(4)}) translate(${-cx} ${-cy})`)
    const see = (g, yes) => { g.style.display = yes ? '' : 'none' }
    function draw(u) {
      const now = CUES.findLastIndex(c => u >= c); if (now !== shown) {
        // up or down the page, the old headline leaves at the top and the new one comes in from below, so no two lines cross
        const li = items[now], words = now ? $$('b', li) : []; words.forEach(w => { w.style.transition = 'none' }); li.classList.remove('past'); if (now) li.getBoundingClientRect(); words.forEach(w => { w.style.transition = '' })
        items.forEach((q, i) => { if (i && i !== now && q.classList.contains('on')) { q.classList.add('past'); q.classList.remove('on') } }); li.classList.add('on'); items[0].classList.add('on')
        shown = now; story.classList.toggle('first', !now) }
      // the first line and the sentence leave the page together, so neither runs into the other
      const gone = `translateY(${-in3((u - .6) / .32) * (H * 1.05)}px)`; ask.style.transform = items[0].style.transform = gone; ask.style.visibility = u > .93 ? 'hidden' : ''
      const k = FULL / BW
      // three ideas: two fall away, the one that stays takes its seat
      drafts.forEach((d, n) => {
        const from = tall ? .79 : .74, on = u > from && u < (n ? 2.1 : 2.45); see(d.g, on); if (!on) return
        const w = tall ? Math.min(W * .74, ROOM * .25 * d.w / d.h) : Math.min(W * .265, ROOM * .8 * d.w / d.h), s = w / d.w, x0 = tall ? W / 2 : W * [.2, .5, .8][n], y0 = tall ? HEAD + ROOM * [.17, .5, .83][n] : CY
        const enter = 1 - out5((u - from - n * .08) / .5), fall = Math.max(0, (u - 1.62) / .4), keep = inout((u - 1.66) / .32)
        if (n) return put(d.g, x0, y0 + enter * H + (fall ? fall * fall * H * 1.3 - fall * H * .06 : 0), s, fall * (n > 1 ? 26 : -30), d.cx, d.cy)
        const drop = Math.max(0, u - 2.02); see(d.parts[0], u < 2)
        put(d.g, lerp(x0, CX + (d.cx - MX) * k, keep), lerp(y0 + enter * H, CY + (d.cy + 13) * k, keep) + drop * drop * H * 7, lerp(s, k, keep), drop * 20, d.cx, d.cy)
      })
      see(seat, u >= 2); if (u < 2) { again.forEach(g => see(g, false)); sheet.style.visibility = 'hidden'; return }
      const settle = inout((u - 2.06) / .3), apart = inout((u - 2.42) / .3), climb = u - 3.12, front = lerp(BL - 12, BR + 14, clamp(climb / .46)), dig = inout((u - 3.6) / .34) * road.length, white = inout((u - 5.06) / .06)
      const ink = mix(PINE, PAPER, white)
      glyph.forEach(g => {
        const x = lerp(lerp(g.was + LG.gap * g.n, g.was, settle), g.x, apart), up = climb > 0 ? out5((front - g.mid) / 34) : 0, y = -lerp(LG.first * g.mid * (1 - settle), g.rise, up)
        g.e.setAttribute('transform', `translate(${x.toFixed(3)} ${y.toFixed(3)})`); g.body.style.fill = ink
      })
      const off = 1 - inout((u - 2.46) / .2), d = out5((u - 2.44) / .3), mx = OLD.x + OLD.width / 2, my = OLD.y + OLD.height / 2
      see(e.old, off > 0); e.old.style.fill = PINE; e.old.setAttribute('transform', `translate(${mx} ${my}) scale(${off}) translate(${-mx} ${-my})`)
      see(e.now, d > 0); e.now.setAttribute('transform', `translate(${NEW.x + 1.9} ${NEW.y + 1.9}) scale(${d}) translate(${-NEW.x - 1.9} ${-NEW.y - 1.9})`); e.now.style.fill = white ? ink : climb > .3 ? mix(LEAF, PINE, inout((climb - .3) / .2)) : LEAF
      see(land, climb > 0); sweep.setAttribute('width', Math.max(0, front - BL + 1)); hill.style.fill = mix(LEAF, PAPER, white); way.setAttribute('stroke', mix(GROUND, PINE, white)); road.forEach((l, i) => see(l, i < dig))
      // small enough to turn under the words, turned over, turned back beside smaller copies of itself, and on its way to the sheet
      const over = inout((u - 4.12) / .3), small = inout((u - 4.46) / .3), sit = inout((u - 4.9) / .17), mid = lerp(-13, (BT + BB) / 2, inout(climb / .5))
      const fit = Math.min(FULL, Math.min(ROOM, W) * .94 / Math.hypot(1, BH / BW)), turning = lerp(FULL, fit, inout((u - 3.98) / .18)), [first] = LAD
      const w = lerp(lerp(turning, first.w, small), 62 * S.k, sit), px = S.x + (86.32 + 31) * S.k, py = S.y + (82.82 + 31 * BH / BW) * S.k
      put(seat, lerp(lerp(CX, first.x + first.w / 2, small), px, sit), lerp(CY, py, sit), w / BW, 180 * (over + small), MX, mid)
      again.forEach((g, i) => { const p = LAD[i + 1], z = p ? out5((u - 4.6 - i * .06) / .16) * (1 - inout((u - 4.88) / .08)) : 0; see(g, z > 0); if (z > 0) put(g, p.x, p.y, p.w / BW * z, 0, BL, BB) })
      // it lands where it is printed, and the sheet rolls out from under it
      const roll = inout((u - 5.06) / .42); sheet.style.visibility = roll > 0 ? 'visible' : 'hidden'
      if (roll > 0) { const l = (86.32 - 4) / 297.9 * 100, r = 100 - (86.32 + 66) / 297.9 * 100, t = 80 / 276.45 * 100, b = 100 - 110 / 276.45 * 100, c = 1 - roll; sheet.style.clipPath = `inset(${t * c}% ${r * c}% ${b * c}% ${l * c}%)` }
      see(seat, u < 5.47)
    }
    let at = -1, goal = 0, busy = false
    const aim = () => { const r = story.getBoundingClientRect(), span = r.height - H; goal = clamp(-r.top / span) * 6; if (!busy && Math.abs(goal - at) > 1e-4) { busy = true; requestAnimationFrame(tick) } }
    const tick = () => { at = at < 0 || Math.abs(goal - at) > 1.4 ? goal : at + (goal - at) * .22; if (Math.abs(goal - at) < .0008) at = goal; draw(at); if (at === goal) busy = false; else requestAnimationFrame(tick) }
    // without motion the same six moments stand under their words
    if (!live) {
      const wide = story.clientWidth - 2 * parseFloat(getComputedStyle(pin).paddingLeft)
      lay(wide, Math.max(260, wide * .42), 0); for (const [i, u] of [[1, 1.58], [2, 2.9], [3, 3.96], [4, 4.86]]) {
        draw(u); const one = svg.cloneNode(true); one.innerHTML = one.innerHTML.replace(/(id="|url\(#|href="#)(climbs|hill|mark)/g, `$1$2-${i}`); items[i].append(one)
      }
      ask.removeAttribute('style'); items[0].removeAttribute('style'); items[0].append(ask)
      svg.remove(); sheet.removeAttribute('style'); sheet.className = ''; items[5].append(sheet); $('.final', story).remove(); return
    }
    lay(); draw(0); aim(); addEventListener('scroll', aim, { passive: true }); addEventListener('resize', () => { lay(); at = -1; aim() })
    window.storyAt = u => { goal = at = u; draw(u) }
  }

  // ---- the coffee button comes with the install part, so it covers no picture before that ----
  new IntersectionObserver(e => document.body.classList.toggle('told', e[0].isIntersecting || e[0].boundingClientRect.top < 0)).observe($('#install'))

  // ---- short clips play once when you reach them ----
  $$('.clip').forEach(c => {
    const v = $('video', c), again = $('button', c)
    v.addEventListener('playing', () => v.classList.add('seen'))
    const run = () => { if (!v.src) v.src = v.dataset.tall && matchMedia('(max-width: 760px)').matches ? v.dataset.tall : v.dataset.src; again.hidden = true; v.currentTime = 0; v.play().catch(() => { again.hidden = false }) }
    v.addEventListener('ended', () => { again.hidden = false }); again.addEventListener('click', run)
    if (live) { const o = new IntersectionObserver(e => { if (e[0].isIntersecting) { o.disconnect(); run() } }, { threshold: .55 }); o.observe(c) } else again.hidden = false
  })

  // ---- the film ----
  const player = $('.player'); if (player) {
    const v = $('video', player), bar = $('.bar', player), start = $('.start', player), out = $('output', bar), seek = $('.slide', bar), long = +seek.getAttribute('aria-valuemax'), b = n => $(`[data-do=${n}]`, bar)
    const clock = s => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`
    v.controls = false; player.classList.add('ready')
    const show = slider(seek, long, 2, s => { v.currentTime = s })
    const flip = () => v.paused ? v.play() : v.pause()
    start.addEventListener('click', () => { player.classList.add('on'); start.hidden = true; v.play(); b('play').focus({ preventScroll: true }) })
    v.addEventListener('click', () => player.classList.contains('on') && flip()); b('play').addEventListener('click', flip)
    for (const n of ['play', 'pause']) v.addEventListener(n, () => { b('play').textContent = b('play').dataset[v.paused ? 'off' : 'on'] })
    v.addEventListener('timeupdate', () => { if (!seek.held) show(v.currentTime); out.textContent = `${clock(v.currentTime)} / ${clock(long)}`; seek.setAttribute('aria-valuetext', clock(v.currentTime)) })
    b('mute').addEventListener('click', () => { v.muted = !v.muted; b('mute').textContent = b('mute').dataset[v.muted ? 'on' : 'off'] })
    // the captions have a line of their own, so they never cover the film; only a phone's own full screen draws them on it
    const t = v.textTracks[0], line = $('.cue', player), said = on => { t.mode = on ? 'hidden' : 'disabled'; line.hidden = !on; b('captions').setAttribute('aria-pressed', on) }
    t.addEventListener('cuechange', () => { line.textContent = [...t.activeCues || []].map(c => c.text).join(' ') })
    b('captions').addEventListener('click', () => said(line.hidden)); for (const [n, mode] of [['begin', 'showing'], ['end', 'hidden']]) v.addEventListener(`webkit${n}fullscreen`, () => { if (!line.hidden) t.mode = mode })
    // the film ends on black: go back to its opening picture and its button
    v.addEventListener('ended', () => { const inside = bar.contains(document.activeElement); if (document.fullscreenElement) document.exitFullscreen(); player.classList.remove('on'); start.hidden = false; v.load(); if (inside) start.focus({ preventScroll: true }) })
    b('full').addEventListener('click', () => document.fullscreenElement ? document.exitFullscreen() : player.requestFullscreen ? player.requestFullscreen() : v.webkitEnterFullscreen?.())
  }
})()
