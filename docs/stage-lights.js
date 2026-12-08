// Optional stage-light accents for the hero.
//
// What it does: draws a few slow, out-of-focus warm lights (bokeh) and fine
// dust drifting through the stage light, in real 3D depth, over the
// photographic scene.
//
// Why it is optional: the hero is complete as static photographs and CSS.
// This file only adds atmosphere. It does nothing when the visitor prefers
// reduced motion, and it quietly gives up if the module, WebGL or the GPU
// context is unavailable. It never receives pointer or keyboard input, loads
// only the local Three.js copy in ./vendor, and stops rendering while the hero
// is off screen or the tab is hidden.

const scene = document.querySelector('.stage__scene');
const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)');

if (scene && !reduceMotion.matches && hasWebGL()) {
  // Loaded on demand so reduced-motion visitors never download the library.
  import('./vendor/three.stage.min.js').then(start).catch(() => { /* static scene stays */ });
}

function hasWebGL() {
  try {
    const gl = document.createElement('canvas').getContext('webgl2');
    if (!gl) return false;
    gl.getExtension('WEBGL_lose_context')?.loseContext();
    return true;
  } catch { return false; }
}

function start(THREE) {
  const small = window.innerWidth < 700;
  const BOKEH = small ? 16 : 30;   // large soft lights
  const DUST = small ? 60 : 140;   // tiny motes
  const MAX_PIXEL_RATIO = 1.5;

  const canvas = document.createElement('canvas');
  let renderer;
  try {
    const context = canvas.getContext('webgl2', { alpha: true, antialias: false, powerPreference: 'low-power' });
    if (!context) return;
    renderer = new THREE.WebGLRenderer({ canvas, context, alpha: true, antialias: false, powerPreference: 'low-power' });
  } catch (error) {
    return; // no WebGL: keep the static scene
  }

  canvas.className = 'stage__lights';
  canvas.setAttribute('aria-hidden', 'true');
  scene.appendChild(canvas);
  renderer.setClearColor(0x000000, 0);

  const world = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(42, 1, 0.1, 60);
  camera.position.set(0, 0, 12);

  // One shader for both layers. Each point is a soft disc; bokeh points get a
  // slightly brighter rim, as real lens bokeh has. Points drift upward, sway,
  // and wrap inside a box so the count stays fixed.
  const uniforms = {
    uTime: { value: 0 },
    uScale: { value: 1 },   // drawing-buffer height, keeps sizes resolution independent
    uRim: { value: 0 },
    uOpacity: { value: 1 },
  };
  const vertexShader = `
    attribute float aSize;
    attribute float aSeed;
    attribute vec3 aTint;
    uniform float uTime;
    uniform float uScale;
    varying vec3 vTint;
    varying float vGlow;
    void main() {
      vec3 p = position;
      float t = uTime * (0.25 + aSeed * 0.35);
      p.y = mod(p.y + 7.0 + t * 0.35, 14.0) - 7.0;
      p.x += sin(t * 0.7 + aSeed * 40.0) * 0.45;
      p.z += cos(t * 0.5 + aSeed * 25.0) * 0.6;
      vec4 mv = modelViewMatrix * vec4(p, 1.0);
      gl_Position = projectionMatrix * mv;
      gl_PointSize = aSize * uScale / -mv.z;
      // fade near the top and bottom of the wrap so nothing pops in or out
      float edge = (1.0 - smoothstep(5.0, 7.0, abs(p.y)));
      float twinkle = 0.72 + 0.28 * sin(uTime * (0.6 + aSeed) + aSeed * 90.0);
      vGlow = edge * twinkle;
      vTint = aTint;
    }`;
  const fragmentShader = `
    precision mediump float;
    uniform float uRim;
    uniform float uOpacity;
    varying vec3 vTint;
    varying float vGlow;
    void main() {
      float d = length(gl_PointCoord - 0.5) * 2.0;
      float disc = (1.0 - smoothstep(0.82, 1.0, d));
      float rim = smoothstep(0.62, 0.92, d) * disc;
      float soft = (1.0 - smoothstep(0.0, 1.0, d));
      float a = mix(soft * soft, disc * (0.72 + rim * 0.28), uRim);
      gl_FragColor = vec4(vTint, a * vGlow * uOpacity);
    }`;

  // Deterministic pseudo-random numbers: the scene looks the same each visit.
  let seed = 7;
  const rand = () => ((seed = (seed * 16807) % 2147483647) - 1) / 2147483646;

  const warm = [[1.0, 0.82, 0.52], [1.0, 0.66, 0.34], [1.0, 0.93, 0.78], [0.95, 0.36, 0.3]];

  function layer(count, spread, sizeMin, sizeMax, rim, opacity) {
    const position = new Float32Array(count * 3);
    const size = new Float32Array(count);
    const seeds = new Float32Array(count);
    const tint = new Float32Array(count * 3);
    for (let i = 0; i < count; i++) {
      position[i * 3] = (rand() - 0.5) * spread.x;
      position[i * 3 + 1] = (rand() - 0.5) * 14;
      position[i * 3 + 2] = spread.zMin + rand() * (spread.zMax - spread.zMin);
      size[i] = sizeMin + rand() * (sizeMax - sizeMin);
      seeds[i] = rand();
      tint.set(warm[Math.floor(rand() * warm.length)], i * 3);
    }
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute('position', new THREE.BufferAttribute(position, 3));
    geometry.setAttribute('aSize', new THREE.BufferAttribute(size, 1));
    geometry.setAttribute('aSeed', new THREE.BufferAttribute(seeds, 1));
    geometry.setAttribute('aTint', new THREE.BufferAttribute(tint, 3));
    const material = new THREE.ShaderMaterial({
      uniforms: {
        uTime: uniforms.uTime,
        uScale: uniforms.uScale,
        uRim: { value: rim },
        uOpacity: { value: opacity },
      },
      vertexShader,
      fragmentShader,
      transparent: true,
      depthTest: false,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
    });
    const points = new THREE.Points(geometry, material);
    points.frustumCulled = false;
    world.add(points);
    return points;
  }

  // Far, large and faint; then near, tiny and brighter.
  layer(BOKEH, { x: 30, zMin: -14, zMax: 2 }, 0.6, 1.9, 1, 0.2);
  layer(DUST, { x: 16, zMin: -2, zMax: 8 }, 0.035, 0.1, 0, 0.7);

  function resize() {
    const width = scene.clientWidth;
    const height = scene.clientHeight;
    if (!width || !height) return;
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, MAX_PIXEL_RATIO));
    renderer.setSize(width, height, false);
    camera.aspect = width / height;
    camera.updateProjectionMatrix();
    uniforms.uScale.value = renderer.domElement.height;
  }

  let frame = 0;
  let visible = true;
  let last = 0;
  let elapsed = 0;
  let lit = false;

  function render(now) {
    frame = requestAnimationFrame(render);
    // These slow accents need at most 30 frames per second.
    if (now - last < 1000 / 30) return;
    // Advance by real time, but never jump after a pause.
    elapsed += Math.min((now - last) / 1000, 0.05);
    last = now;
    uniforms.uTime.value = elapsed;
    // A very slow sway gives the depth layers gentle parallax.
    camera.position.x = Math.sin(elapsed * 0.12) * 0.5;
    camera.lookAt(0, 0, 0);
    renderer.render(world, camera);
    if (!lit) { lit = true; canvas.classList.add('is-lit'); }
  }
  function play() {
    if (frame || !visible || document.hidden || reduceMotion.matches) return;
    last = performance.now();
    frame = requestAnimationFrame(render);
  }
  function pause() {
    cancelAnimationFrame(frame);
    frame = 0;
  }
  function stop() {
    // Give up for good and return to the static scene.
    pause();
    visible = false;
    canvas.remove();
    world.children.forEach((points) => { points.geometry.dispose(); points.material.dispose(); });
    renderer.dispose();
  }

  resize();
  window.addEventListener('resize', resize);
  document.addEventListener('visibilitychange', () => (document.hidden ? pause() : play()));
  if ('IntersectionObserver' in window) {
    new IntersectionObserver((entries) => {
      visible = entries[0].isIntersecting;
      visible ? play() : pause();
    }).observe(scene);
  }
  reduceMotion.addEventListener('change', () => { if (reduceMotion.matches) stop(); });
  canvas.addEventListener('webglcontextlost', (event) => { event.preventDefault(); stop(); });

  play();
}
