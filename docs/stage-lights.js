// Optional: dust drifting in the hero photograph's real spotlight beam.
//
// What it does: a few dozen faint motes float slowly through the beam that is
// already in the photo. Their brightness comes from a small mask made from the
// photo itself (assets/stage-beam.png, built by art/build.sh), so they only
// catch the light where the real beam is and fade as they drift out of it.
// The mask is in photo coordinates, so the motes stay on the beam at every
// crop and screen size.
//
// Why it is optional: the hero is complete as a static photograph. This file
// adds a small amount of life to it. It never loads Three.js when the visitor
// prefers reduced motion or WebGL is unavailable, and it quietly gives up if
// the module, mask or GPU context fails. It never receives pointer or keyboard
// input, loads only the local Three.js subset in ./vendor, is capped at about
// 30 frames per second, and pauses while the hero is off screen or the tab is
// hidden.

const frame = document.querySelector('.hero__photo');
const photo = frame && frame.querySelector('img');
const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)');

if (photo && !reduceMotion.matches && hasWebGL()) {
  Promise.all([import('./vendor/three.stage.min.js'), loadMask('assets/stage-beam.png')])
    .then(([THREE, mask]) => start(THREE, mask))
    .catch(() => { /* the static photograph stays */ });
}

function hasWebGL() {
  try {
    const gl = document.createElement('canvas').getContext('webgl2');
    if (!gl) return false;
    gl.getExtension('WEBGL_lose_context')?.loseContext();
    return true;
  } catch { return false; }
}

// Read the beam mask into a grid of 0–1 values.
function loadMask(url) {
  return new Promise((resolve, reject) => {
    const image = new Image();
    image.onload = () => {
      try {
        const canvas = document.createElement('canvas');
        canvas.width = image.naturalWidth;
        canvas.height = image.naturalHeight;
        const context = canvas.getContext('2d', { willReadFrequently: true });
        if (!context) throw new Error('Image canvas unavailable');
        context.drawImage(image, 0, 0);
        const { data, width, height } = context.getImageData(0, 0, canvas.width, canvas.height);
        const values = new Float32Array(width * height);
        for (let i = 0; i < values.length; i++) values[i] = data[i * 4] / 255;
        resolve({ values, width, height });
      } catch (error) { reject(error); }
    };
    image.onerror = reject;
    image.src = url;
  });
}

function start(THREE, mask) {
  // The preference can change while the module and mask are loading.
  if (reduceMotion.matches) return;
  let stopped = false;
  let observer;
  const small = window.innerWidth < 700;
  const COUNT = small ? 34 : 72;
  const MAX_PIXEL_RATIO = 1.5;

  const canvas = document.createElement('canvas');
  let renderer;
  try {
    const context = canvas.getContext('webgl2', { alpha: true, antialias: false, powerPreference: 'low-power' });
    if (!context) return;
    renderer = new THREE.WebGLRenderer({ canvas, context, alpha: true, antialias: false, powerPreference: 'low-power' });
  } catch (error) {
    return; // no WebGL: keep the static photograph
  }

  canvas.className = 'hero__dust';
  canvas.setAttribute('aria-hidden', 'true');
  frame.appendChild(canvas);
  renderer.setClearColor(0x000000, 0);

  const world = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(); // unused: points are placed in clip space

  // Mask lookup in photo coordinates (u, v from 0 to 1).
  const sample = (u, v) => {
    if (u < 0 || v < 0 || u >= 1 || v >= 1) return 0;
    return mask.values[Math.floor(v * mask.height) * mask.width + Math.floor(u * mask.width)];
  };

  // Spawn points: mask cells bright enough to be inside the beam, weighted by
  // brightness so most motes start where the light is strongest.
  const cells = [];
  let total = 0;
  for (let y = 0; y < mask.height; y++) {
    for (let x = 0; x < mask.width; x++) {
      const value = mask.values[y * mask.width + x];
      if (value > 0.22) { total += value; cells.push([x, y, total]); }
    }
  }
  if (!cells.length) {
    canvas.remove();
    renderer.dispose();
    return;
  }

  // Deterministic pseudo-random numbers: the same motion each visit.
  let seed = 11;
  const rand = () => ((seed = (seed * 16807) % 2147483647) - 1) / 2147483646;

  function spawnPoint() {
    const target = rand() * total;
    let low = 0;
    let high = cells.length - 1;
    while (low < high) {
      const middle = (low + high) >> 1;
      if (cells[middle][2] < target) low = middle + 1; else high = middle;
    }
    return [(cells[low][0] + rand()) / mask.width, (cells[low][1] + rand()) / mask.height];
  }

  // Each mote: position in photo coordinates, depth, drift and a lifetime.
  // Most are tiny and sharp; a few near the lens are large, soft and faint.
  const motes = Array.from({ length: COUNT }, (_, i) => {
    const near = i % 9 === 0;
    const mote = {
      near,
      size: near ? 8 + rand() * 8 : 1.2 + rand() * 1.6,
      peak: near ? 0.16 : 0.5 + rand() * 0.35,
      speed: (near ? 0.011 : 0.004) * (0.7 + rand() * 0.6),
      phase: rand() * 100,
      glint: 0.4 + rand() * 1.4,
    };
    respawn(mote);
    mote.age = rand() * mote.life; // stagger so they don't all appear together
    return mote;
  });
  function respawn(mote) {
    [mote.u, mote.v] = spawnPoint();
    mote.age = 0;
    mote.life = 7 + rand() * 8;
  }

  const positions = new Float32Array(COUNT * 3);
  const sizes = new Float32Array(COUNT);
  const alphas = new Float32Array(COUNT);
  const softness = new Float32Array(COUNT);
  motes.forEach((mote, i) => { sizes[i] = mote.size; softness[i] = mote.near ? 1 : 0; });

  const geometry = new THREE.BufferGeometry();
  const positionAttribute = new THREE.BufferAttribute(positions, 3);
  const alphaAttribute = new THREE.BufferAttribute(alphas, 1);
  positionAttribute.usage = alphaAttribute.usage = 35048; // gl.DYNAMIC_DRAW
  geometry.setAttribute('position', positionAttribute);
  geometry.setAttribute('aSize', new THREE.BufferAttribute(sizes, 1));
  geometry.setAttribute('aAlpha', alphaAttribute);
  geometry.setAttribute('aSoft', new THREE.BufferAttribute(softness, 1));

  const uniforms = { uPixelRatio: { value: 1 } };
  const material = new THREE.ShaderMaterial({
    uniforms,
    vertexShader: `
      attribute float aSize;
      attribute float aAlpha;
      attribute float aSoft;
      uniform float uPixelRatio;
      varying float vAlpha;
      varying float vSoft;
      void main() {
        gl_Position = vec4(position.xy, 0.0, 1.0);
        gl_PointSize = aSize * uPixelRatio;
        vAlpha = aAlpha;
        vSoft = aSoft;
      }`,
    fragmentShader: `
      precision mediump float;
      varying float vAlpha;
      varying float vSoft;
      void main() {
        float d = length(gl_PointCoord - 0.5) * 2.0;
        float sharp = 1.0 - smoothstep(0.3, 1.0, d);
        float soft = 1.0 - smoothstep(0.0, 1.0, d);
        float a = mix(sharp, soft * soft, vSoft) * vAlpha;
        if (a <= 0.003) discard;
        // the beam's own warm white
        gl_FragColor = vec4(1.0, 0.95, 0.86, a);
      }`,
    transparent: true,
    depthTest: false,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
  });
  const points = new THREE.Points(geometry, material);
  points.frustumCulled = false;
  world.add(points);

  // Where the photo is drawn inside its frame (object-fit: cover).
  const view = { width: 1, height: 1, scaleX: 1, scaleY: 1, offsetX: 0, offsetY: 0 };
  function resize() {
    if (stopped) return;
    const width = frame.clientWidth;
    const height = frame.clientHeight;
    if (!width || !height) return;
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, MAX_PIXEL_RATIO));
    renderer.setSize(width, height, false);
    uniforms.uPixelRatio.value = renderer.getPixelRatio();
    const ratio = (photo.naturalWidth || 4) / (photo.naturalHeight || 3);
    const scale = Math.max(width / ratio, height);
    const drawnWidth = scale * ratio;
    const drawnHeight = scale;
    const [x, y] = (getComputedStyle(photo).objectPosition.match(/-?[\d.]+(?=%)/g) || [50, 50]).map(Number);
    Object.assign(view, {
      width, height,
      scaleX: drawnWidth, scaleY: drawnHeight,
      offsetX: (width - drawnWidth) * (x / 100),
      offsetY: (height - drawnHeight) * (y / 100),
    });
  }

  function update(time, step) {
    motes.forEach((mote, i) => {
      mote.age += step;
      if (mote.age > mote.life) respawn(mote);
      // Slow, wandering drift with a slight rise in the lamp's warm air.
      const t = time * 0.25 + mote.phase;
      mote.u += (Math.sin(t * 0.9) * 0.7 + Math.sin(t * 2.3) * 0.3) * mote.speed * step;
      mote.v += (Math.cos(t * 0.7) * 0.6 - 0.25) * mote.speed * step;

      const fade = Math.min(1, mote.age / 1.5, (mote.life - mote.age) / 1.5);
      const sparkle = 0.55 + 0.45 * Math.sin(time * mote.glint + mote.phase) ** 2;
      alphas[i] = mote.peak * Math.pow(sample(mote.u, mote.v), 1.3) * fade * sparkle;
      positions[i * 3] = ((view.offsetX + mote.u * view.scaleX) / view.width) * 2 - 1;
      positions[i * 3 + 1] = 1 - ((view.offsetY + mote.v * view.scaleY) / view.height) * 2;
    });
    positionAttribute.needsUpdate = true;
    alphaAttribute.needsUpdate = true;
  }

  let request = 0;
  let visible = true;
  let last = null;
  let elapsed = 0;
  let lit = false;

  function render(now) {
    request = requestAnimationFrame(render);
    // The first frame after starting or resuming only sets the clock.
    if (last === null) { last = now; return; }
    // Slow dust needs at most 30 frames per second. The small allowance keeps
    // a steady 30 on 60 Hz screens, whose frames arrive slightly early or late.
    const delta = now - last;
    if (delta < 1000 / 30 - 3) return;
    // Advance by real time, but never jump after a pause.
    const step = Math.min(delta / 1000, 0.05);
    elapsed += step;
    last = now;
    update(elapsed, step);
    renderer.render(world, camera);
    if (!lit) { lit = true; canvas.classList.add('is-lit'); }
  }
  function play() {
    if (stopped || request || !visible || document.hidden || reduceMotion.matches) return;
    last = null;
    request = requestAnimationFrame(render);
  }
  function pause() {
    cancelAnimationFrame(request);
    request = 0;
  }
  function stop() {
    // Give up for good and return to the static photograph.
    if (stopped) return;
    stopped = true;
    observer?.disconnect();
    pause();
    visible = false;
    canvas.remove();
    geometry.dispose();
    material.dispose();
    renderer.dispose();
  }

  resize();
  if (!photo.complete) photo.addEventListener('load', resize, { once: true });
  window.addEventListener('resize', resize);
  document.addEventListener('visibilitychange', () => (document.hidden ? pause() : play()));
  if ('IntersectionObserver' in window) {
    observer = new IntersectionObserver((entries) => {
      visible = entries[0].isIntersecting;
      visible ? play() : pause();
    });
    observer.observe(frame);
  }
  reduceMotion.addEventListener('change', () => { if (reduceMotion.matches) stop(); });
  canvas.addEventListener('webglcontextlost', (event) => { event.preventDefault(); stop(); });

  play();
}
