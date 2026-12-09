// arena3d.js: Clean MLYS Arena background with rising golden-orange sparks only
import * as THREE from 'https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js';

const C = {
  orange: 0xff6200,
  amber: 0xff9b1a,
};

export class ArenaScene {
  constructor(containerId = 'arena-3d-canvas') {
    this.containerId = containerId;
    this.container = null;
    this.renderer = null;
    this.frameId = null;
    this._animate = this._animate.bind(this);
    this._resize = this._resize.bind(this);
  }

  // [MOUNT] Initialize WebGL renderer, spark particles, and animation loop
  mount(containerId = this.containerId) {
    this.dispose();
    this.containerId = containerId;
    this.container = document.getElementById(containerId);
    if (!this.container) {
      console.warn(`[ArenaScene] Container #${containerId} not found.`);
      return this;
    }

    // Keep container transparent so .arena-hero background image shows clearly
    this.container.style.background = 'transparent';
    this.container.style.overflow = 'hidden';
    if (!this.container.clientHeight) this.container.style.minHeight = '460px';

    try {
      this.renderer = new THREE.WebGLRenderer({
        antialias: true,
        alpha: true,
        powerPreference: 'high-performance',
      });
    } catch (err) {
      console.warn('[ArenaScene] WebGL unavailable:', err);
      this._showFallback();
      return this;
    }

    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 1.15;
    this.renderer.outputColorSpace = THREE.SRGBColorSpace;
    this.renderer.domElement.style.display = 'block';
    this.renderer.domElement.style.width = '100%';
    this.renderer.domElement.style.height = '100%';
    this.container.appendChild(this.renderer.domElement);

    this.scene = new THREE.Scene();
    this.camera = new THREE.PerspectiveCamera(45, 1, 0.1, 100);
    this.camera.position.set(0, 0, 12);

    this.glowTexture = this._makeGlowTexture();
    this._createSparks();

    if ('ResizeObserver' in window) {
      this.resizeObserver = new ResizeObserver(this._resize);
      this.resizeObserver.observe(this.container);
    } else {
      window.addEventListener('resize', this._resize);
    }
    this._resize();

    this.time = 0;
    this.lastStamp = null;
    this.frameId = requestAnimationFrame(this._animate);
    return this;
  }

  _showFallback() {
    this.fallback = document.createElement('div');
    this.fallback.textContent = 'MLYS DRAGON ARENA';
    this.fallback.style.cssText =
      'display:flex;align-items:center;justify-content:center;width:100%;height:100%;' +
      'min-height:inherit;color:#ffc824;font:700 1.4rem Arial,sans-serif;' +
      'letter-spacing:.18em;text-align:center;';
    this.container.appendChild(this.fallback);
  }

  // [GLOW-TEXTURE] Soft radial spark texture
  _makeGlowTexture() {
    const canvas = document.createElement('canvas');
    canvas.width = canvas.height = 64;
    const ctx = canvas.getContext('2d');
    const g = ctx.createRadialGradient(32, 32, 0, 32, 32, 32);
    g.addColorStop(0, 'rgba(255,255,255,1)');
    g.addColorStop(0.35, 'rgba(255,205,95,0.85)');
    g.addColorStop(1, 'rgba(255,105,0,0)');
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, 64, 64);
    const texture = new THREE.CanvasTexture(canvas);
    texture.colorSpace = THREE.SRGBColorSpace;
    return texture;
  }

  // [SPARKS] Rising golden-orange sparks across the hero banner
  _createSparks() {
    const count = 220;
    const positions = new Float32Array(count * 3);
    this.sparkSpeed = new Float32Array(count);

    for (let i = 0; i < count; i++) {
      positions[i * 3] = (Math.random() - 0.5) * 20;
      positions[i * 3 + 1] = Math.random() * 12 - 6;
      positions[i * 3 + 2] = (Math.random() - 0.5) * 6;
      this.sparkSpeed[i] = 0.4 + Math.random() * 0.95;
    }

    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute('position', new THREE.BufferAttribute(positions, 3));

    const material = new THREE.PointsMaterial({
      map: this.glowTexture,
      color: C.amber,
      size: 0.18,
      transparent: true,
      opacity: 0.85,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
    });

    this.sparks = new THREE.Points(geometry, material);
    this.sparks.frustumCulled = false;
    this.scene.add(this.sparks);
  }

  _resize() {
    if (!this.renderer || !this.container) return;
    const width = this.container.clientWidth;
    const height = this.container.clientHeight;
    if (!width || !height) return;

    this.renderer.setSize(width, height);
    this.camera.aspect = width / height;
    this.camera.updateProjectionMatrix();
    this.renderer.render(this.scene, this.camera);
  }

  // [ANIMATION-LOOP] Float sparks upward gently
  _animate(stamp) {
    this.frameId = requestAnimationFrame(this._animate);
    const dt = this.lastStamp === null ? 0 : Math.min((stamp - this.lastStamp) / 1000, 0.05);
    this.lastStamp = stamp;
    this.time += dt;
    const t = this.time;

    if (this.sparks) {
      const attr = this.sparks.geometry.attributes.position;
      for (let i = 0; i < attr.count; i++) {
        let y = attr.getY(i) + this.sparkSpeed[i] * dt;
        if (y > 6.5) y = -6.5;
        attr.setY(i, y);
        attr.setX(i, attr.getX(i) + Math.sin(t * 1.5 + i) * dt * 0.25);
      }
      attr.needsUpdate = true;
    }

    this.renderer.render(this.scene, this.camera);
  }

  // [CLEANUP] Dispose GPU resources and event listeners
  dispose() {
    if (this.frameId !== null) cancelAnimationFrame(this.frameId);
    this.frameId = null;
    this.resizeObserver?.disconnect();
    this.resizeObserver = null;
    window.removeEventListener('resize', this._resize);

    this.scene?.traverse((obj) => {
      obj.geometry?.dispose();
      if (obj.material) {
        const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
        mats.forEach((m) => m.dispose());
      }
    });

    this.glowTexture?.dispose();
    this.renderer?.dispose();
    this.renderer?.domElement.remove();
    this.fallback?.remove();
    this.scene = this.sparks = this.renderer = this.fallback = this.glowTexture = null;
  }
}