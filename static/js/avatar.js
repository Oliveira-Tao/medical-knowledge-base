// ============================================================
// Three.js AI Avatar
// Geometric head with glowing eyes, mouse tracking, state reactions
// ============================================================

import * as THREE from 'three';

const container = document.getElementById('avatarContainer');
const canvas = document.getElementById('avatarCanvas');

// Scene setup
const scene = new THREE.Scene();
const renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));

let W = container.clientWidth;
let H = container.clientHeight;

const camera = new THREE.PerspectiveCamera(40, W / H, 0.1, 100);
camera.position.set(0, 0.3, 5);
camera.lookAt(0, 0, 0);

// Lighting
const ambientLight = new THREE.AmbientLight(0x334466, 1.8);
scene.add(ambientLight);
const pointLight = new THREE.PointLight(0x4da8da, 3, 8, 1.5);
pointLight.position.set(2, 2, 3);
scene.add(pointLight);
const pointLight2 = new THREE.PointLight(0x2eccbf, 2, 6, 1.5);
pointLight2.position.set(-2, -1, 2);
scene.add(pointLight2);

// Materials
const headMaterial = new THREE.MeshPhysicalMaterial({
  color: 0x1a2a3a,
  metalness: 0.15,
  roughness: 0.4,
  clearcoat: 0.3,
  clearcoatRoughness: 0.2,
  emissive: 0x0a1520,
  emissiveIntensity: 0.3,
});

const wireframeMaterial = new THREE.MeshBasicMaterial({
  color: 0x4da8da,
  wireframe: true,
  transparent: true,
  opacity: 0.12,
});

const eyeMaterial = new THREE.MeshBasicMaterial({ color: 0x2eccbf });
const eyeGlowMaterial = new THREE.MeshBasicMaterial({
  color: 0x2eccbf,
  transparent: true,
  opacity: 0.25,
});

// Head group
const headGroup = new THREE.Group();
scene.add(headGroup);

// Main head (icosahedron for geometric look)
const headGeo = new THREE.IcosahedronGeometry(0.8, 2);
const head = new THREE.Mesh(headGeo, headMaterial);
headGroup.add(head);

// Wireframe overlay
const wireframe = new THREE.Mesh(headGeo, wireframeMaterial);
wireframe.scale.set(1.02, 1.02, 1.02);
headGroup.add(wireframe);

// Neck / collar
const collarGeo = new THREE.CylinderGeometry(0.35, 0.45, 0.4, 16);
const collarMat = new THREE.MeshPhysicalMaterial({
  color: 0x152535,
  metalness: 0.2,
  roughness: 0.3,
  emissive: 0x0a1520,
  emissiveIntensity: 0.2,
});
const collar = new THREE.Mesh(collarGeo, collarMat);
collar.position.y = -0.95;
headGroup.add(collar);

// Eyes
const eyeGeo = new THREE.SphereGeometry(0.1, 16, 16);
const leftEye = new THREE.Mesh(eyeGeo, eyeMaterial);
leftEye.position.set(-0.22, 0.15, 0.72);
headGroup.add(leftEye);
const rightEye = new THREE.Mesh(eyeGeo, eyeMaterial);
rightEye.position.set(0.22, 0.15, 0.72);
headGroup.add(rightEye);

// Eye glow
const eyeGlowGeo = new THREE.SphereGeometry(0.18, 16, 16);
const leftGlow = new THREE.Mesh(eyeGlowGeo, eyeGlowMaterial);
leftGlow.position.copy(leftEye.position);
headGroup.add(leftGlow);
const rightGlow = new THREE.Mesh(eyeGlowGeo, eyeGlowMaterial);
rightGlow.position.copy(rightEye.position);
headGroup.add(rightGlow);

// Orbiting particles
const particlesGroup = new THREE.Group();
scene.add(particlesGroup);
const orbitParticles = [];
const orbitCount = 30;
const orbitGeo = new THREE.SphereGeometry(0.025, 8, 8);
for (let i = 0; i < orbitCount; i++) {
  const mat = new THREE.MeshBasicMaterial({
    color: new THREE.Color().setHSL(0.52 + Math.random() * 0.08, 0.7, 0.5 + Math.random() * 0.4),
    transparent: true,
    opacity: 0.7,
  });
  const dot = new THREE.Mesh(orbitGeo, mat);
  dot.userData = {
    angle: Math.random() * Math.PI * 2,
    radius: 1.1 + Math.random() * 0.5,
    height: (Math.random() - 0.5) * 1.8,
    speed: 0.3 + Math.random() * 0.6,
  };
  particlesGroup.add(dot);
  orbitParticles.push(dot);
}

// State
const avatarState = {
  mode: 'idle', // idle | listening | thinking | speaking
  mouseX: 0,
  mouseY: 0,
  targetMouseX: 0,
  targetMouseY: 0,
  time: 0,
  thinkingAngle: 0,
  eyeScale: 1,
  targetEyeScale: 1,
};

// Mouse tracking (global)
document.addEventListener('mousemove', (e) => {
  avatarState.targetMouseX = (e.clientX / window.innerWidth - 0.5) * 1.8;
  avatarState.targetMouseY = -(e.clientY / window.innerHeight - 0.5) * 1.2;
});

document.addEventListener('click', () => {
  avatarState.targetEyeScale = 1.5;
  setTimeout(() => { avatarState.targetEyeScale = 1; }, 300);
});

// Expose for chat.js
window.setAvatarState = (mode) => {
  avatarState.mode = mode;
  if (mode === 'listening') {
    avatarState.targetEyeScale = 1.2;
    wireframeMaterial.opacity = 0.2;
    wireframeMaterial.color.set(0x2eccbf);
    pointLight.intensity = 4;
  } else if (mode === 'thinking') {
    avatarState.targetEyeScale = 0.5;
    wireframeMaterial.opacity = 0.06;
    wireframeMaterial.color.set(0x4da8da);
    pointLight.intensity = 5;
    pointLight2.intensity = 4;
  } else if (mode === 'speaking') {
    avatarState.targetEyeScale = 1.3;
    wireframeMaterial.opacity = 0.22;
    wireframeMaterial.color.set(0x2eccbf);
    pointLight.intensity = 5;
    pointLight2.intensity = 5;
  } else {
    // idle
    avatarState.targetEyeScale = 1;
    wireframeMaterial.opacity = 0.12;
    wireframeMaterial.color.set(0x4da8da);
    pointLight.intensity = 3;
    pointLight2.intensity = 2;
  }
};

// Resize
function resize() {
  W = container.clientWidth;
  H = container.clientHeight;
  renderer.setSize(W, H, false);
  camera.aspect = W / H;
  camera.updateProjectionMatrix();
}
window.addEventListener('resize', resize);

// Animation
function animate(timestamp) {
  requestAnimationFrame(animate);

  const s = avatarState;
  s.time = timestamp * 0.001;

  // Smooth mouse
  s.mouseX += (s.targetMouseX - s.mouseX) * 0.08;
  s.mouseY += (s.targetMouseY - s.mouseY) * 0.08;

  // Smooth eye scale
  s.eyeScale += (s.targetEyeScale - s.eyeScale) * 0.15;

  // Rotate head toward mouse
  headGroup.rotation.y = s.mouseX * 0.45;
  headGroup.rotation.x = s.mouseY * 0.2;

  // Breathing (idle)
  const breathe = 1 + Math.sin(s.time * 1.5) * 0.025;
  const baseScale = 1;

  // Thinking tilt
  if (s.mode === 'thinking') {
    s.thinkingAngle += 0.04;
    headGroup.rotation.z = Math.sin(s.thinkingAngle * 3) * 0.08;
    head.scale.setScalar(baseScale + Math.sin(s.time * 6) * 0.03);
  } else if (s.mode === 'speaking') {
    headGroup.rotation.z = Math.sin(s.time * 10) * 0.04;
    head.scale.setScalar(baseScale + Math.sin(s.time * 8) * 0.04);
    wireframe.scale.setScalar(1.02 + Math.sin(s.time * 8) * 0.03);
  } else {
    s.thinkingAngle *= 0.95;
    headGroup.rotation.z *= 0.9;
    head.scale.setScalar(baseScale * breathe);
    wireframe.scale.setScalar(1.02 * breathe);
  }

  // Eye scale
  const es = s.eyeScale;
  leftEye.scale.setScalar(es);
  rightEye.scale.setScalar(es);
  leftGlow.scale.setScalar(es * 1.1);
  rightGlow.scale.setScalar(es * 1.1);

  // Update eye glow intensity
  if (s.mode === 'thinking') {
    eyeGlowMaterial.opacity = 0.15 + Math.sin(s.time * 12) * 0.1;
  } else if (s.mode === 'speaking') {
    eyeGlowMaterial.opacity = 0.35 + Math.sin(s.time * 10) * 0.15;
  } else {
    eyeGlowMaterial.opacity = 0.25;
  }

  // Orbit particles
  for (const dot of orbitParticles) {
    dot.userData.angle += dot.userData.speed * 0.015;
    const a = dot.userData.angle;
    const r = dot.userData.radius;
    dot.position.x = Math.cos(a) * r;
    dot.position.z = Math.sin(a) * r;
    dot.position.y = dot.userData.height + Math.sin(s.time * 1.5 + a) * 0.15;
    dot.material.opacity = s.mode === 'thinking' ? 0.9 : 0.5 + Math.sin(s.time * 2 + a) * 0.2;
  }

  // Render
  renderer.render(scene, camera);
}

resize();
requestAnimationFrame(animate);