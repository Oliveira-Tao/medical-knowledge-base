// ============================================================
// Fluid Flow-Field Particle Animation
// Reacts to mouse movement with Perlin-noise-based flow field
// ============================================================

const canvas = document.getElementById('fluid');
const ctx = canvas.getContext('2d');

let W, H;
let mouse = { x: -1000, y: -1000 };
let targetMouse = { x: -1000, y: -1000 };
let particles = [];
const PARTICLE_COUNT = 480;
const colors = [
  'rgba(46, 204, 191, ALPHA)',   // teal
  'rgba(77, 168, 218, ALPHA)',   // blue
  'rgba(100, 200, 220, ALPHA)',  // light blue
  'rgba(60, 180, 200, ALPHA)',   // cyan
];

function resize() {
  W = canvas.width = window.innerWidth;
  H = canvas.height = window.innerHeight;
}

class Particle {
  constructor() {
    this.reset();
    this.x = Math.random() * W;
    this.y = Math.random() * H;
    this.prevX = this.x;
    this.prevY = this.y;
  }
  reset() {
    const edge = Math.floor(Math.random() * 4);
    switch (edge) {
      case 0: this.x = Math.random() * W; this.y = -10; break;
      case 1: this.x = W + 10; this.y = Math.random() * H; break;
      case 2: this.x = Math.random() * W; this.y = H + 10; break;
      case 3: this.x = -10; this.y = Math.random() * H; break;
    }
    this.prevX = this.x;
    this.prevY = this.y;
    this.vx = 0;
    this.vy = 0;
    this.life = 1;
    this.maxLife = 0.4 + Math.random() * 0.8;
    this.size = 0.6 + Math.random() * 1.4;
    this.colorIdx = Math.floor(Math.random() * colors.length);
  }

  update() {
    this.prevX = this.x;
    this.prevY = this.y;

    // Flow field angle from Perlin-like noise
    const n = noise(this.x * 0.002, this.y * 0.002);
    let angle = n * Math.PI * 4;

    // Mouse influence
    const dx = this.x - mouse.x;
    const dy = this.y - mouse.y;
    const dist = Math.sqrt(dx * dx + dy * dy);
    const influenceRadius = 280;

    if (dist < influenceRadius) {
      const force = (1 - dist / influenceRadius) * 1.8;
      const repelAngle = Math.atan2(dy, dx);
      angle = angle * (1 - force * 0.4) + repelAngle * force * 0.6;
    }

    const speed = 0.6 + Math.random() * 1.2;
    this.vx += Math.cos(angle) * speed * 0.04;
    this.vy += Math.sin(angle) * speed * 0.04;

    // Damping
    this.vx *= 0.95;
    this.vy *= 0.95;

    // Speed limit
    const mag = Math.sqrt(this.vx * this.vx + this.vy * this.vy);
    if (mag > 2.5) {
      this.vx = (this.vx / mag) * 2.5;
      this.vy = (this.vy / mag) * 2.5;
    }

    this.x += this.vx;
    this.y += this.vy;

    this.life -= 0.002;

    if (this.life <= 0 || this.x < -30 || this.x > W + 30 || this.y < -30 || this.y > H + 30) {
      this.reset();
      this.life = this.maxLife;
    }
  }

  draw(ctx) {
    const alpha = this.life * 0.5;
    const color = colors[this.colorIdx].replace('ALPHA', alpha.toFixed(3));
    ctx.beginPath();
    ctx.moveTo(this.prevX, this.prevY);
    ctx.lineTo(this.x, this.y);
    ctx.strokeStyle = color;
    ctx.lineWidth = this.size;
    ctx.lineCap = 'round';
    ctx.stroke();
  }
}

// Simple 2D noise function (value noise with interpolation)
const perm = new Uint8Array(512);
for (let i = 0; i < 256; i++) perm[i] = perm[i + 256] = Math.floor(Math.random() * 256);

function fade(t) { return t * t * t * (t * (t * 6 - 15) + 10); }
function lerp(a, b, t) { return a + (b - a) * t; }

function grad(hash, x, y) {
  const h = hash & 3;
  const u = h < 2 ? x : y;
  const v = h < 2 ? y : x;
  return ((h & 1) === 0 ? u : -u) + ((h & 2) === 0 ? v : -v);
}

function noise(x, y) {
  const X = Math.floor(x) & 255;
  const Y = Math.floor(y) & 255;
  const xf = x - Math.floor(x);
  const yf = y - Math.floor(y);
  const u = fade(xf);
  const v = fade(yf);
  const aa = perm[perm[X] + Y];
  const ab = perm[perm[X] + Y + 1];
  const ba = perm[perm[X + 1] + Y];
  const bb = perm[perm[X + 1] + Y + 1];
  return lerp(
    lerp(grad(aa, xf, yf), grad(ba, xf - 1, yf), u),
    lerp(grad(ab, xf, yf - 1), grad(bb, xf - 1, yf - 1), u),
    v
  );
}

// Initialize particles
function initParticles() {
  particles = [];
  for (let i = 0; i < PARTICLE_COUNT; i++) {
    const p = new Particle();
    p.x = Math.random() * W;
    p.y = Math.random() * H;
    particles.push(p);
  }
}

// Mouse tracking
document.addEventListener('mousemove', (e) => {
  targetMouse.x = e.clientX;
  targetMouse.y = e.clientY;
});
document.addEventListener('mouseleave', () => {
  targetMouse.x = -1000;
  targetMouse.y = -1000;
});

// Touch support
document.addEventListener('touchmove', (e) => {
  targetMouse.x = e.touches[0].clientX;
  targetMouse.y = e.touches[0].clientY;
}, { passive: true });
document.addEventListener('touchend', () => {
  targetMouse.x = -1000;
  targetMouse.y = -1000;
});

// Animation loop
function animate() {
  // Smooth mouse follow
  mouse.x += (targetMouse.x - mouse.x) * 0.12;
  mouse.y += (targetMouse.y - mouse.y) * 0.12;

  // Fade previous frame for trail effect
  ctx.fillStyle = 'rgba(10, 15, 26, 0.15)';
  ctx.fillRect(0, 0, W, H);

  for (const p of particles) {
    p.update();
    p.draw(ctx);
  }

  requestAnimationFrame(animate);
}

// Initialize
resize();
initParticles();
animate();

window.addEventListener('resize', () => {
  resize();
  initParticles();
});