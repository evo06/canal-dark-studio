import * as THREE from 'three';

export const WIDTH = 1080;
export const HEIGHT = 1920;

export const clamp01 = (x) => Math.max(0, Math.min(1, x));
export const lerp = (a, b, t) => a + (b - a) * t;
export const easeOut = (t) => 1 - Math.pow(1 - clamp01(t), 3);
export const easeInOut = (t) => {
  const x = clamp01(t);
  return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;
};

export function loadImage(src) {
  return new Promise((resolve, reject) => {
    const img = new Image();
    img.crossOrigin = 'anonymous';
    img.onload = () => resolve(img);
    img.onerror = (err) => reject(new Error(`Failed to load ${src}: ${err}`));
    img.src = src;
  });
}

export function loadColorTexture(src, repeatX = 1, repeatY = 1) {
  return new Promise((resolve, reject) => {
    const loader = new THREE.TextureLoader();
    loader.load(
      src,
      (tex) => {
        tex.colorSpace = THREE.SRGBColorSpace;
        tex.wrapS = repeatX > 1 ? THREE.RepeatWrapping : THREE.ClampToEdgeWrapping;
        tex.wrapT = repeatY > 1 ? THREE.RepeatWrapping : THREE.ClampToEdgeWrapping;
        tex.repeat.set(repeatX, repeatY);
        resolve(tex);
      },
      undefined,
      (err) => reject(new Error(`Failed to load texture ${src}: ${err}`))
    );
  });
}

export class OpenArtSprite {
  constructor(imagesByKey, { height = 2.08, widthRatio = 896 / 1152 } = {}) {
    this.images = imagesByKey;
    this.keys = Object.keys(imagesByKey);
    this.currentKey = null;

    this.canvas = document.createElement('canvas');
    this.canvas.width = 896;
    this.canvas.height = 1152;
    this.ctx = this.canvas.getContext('2d');

    this.texture = new THREE.CanvasTexture(this.canvas);
    this.texture.colorSpace = THREE.SRGBColorSpace;
    this.texture.minFilter = THREE.LinearMipmapLinearFilter;
    this.texture.magFilter = THREE.LinearFilter;

    const w = height * widthRatio;
    this.height = height;
    const geo = new THREE.PlaneGeometry(w, height);
    const mat = new THREE.MeshBasicMaterial({
      map: this.texture,
      transparent: true,
      alphaTest: 0.42,
      side: THREE.DoubleSide,
    });
    const depthMat = new THREE.MeshDepthMaterial({
      depthPacking: THREE.RGBADepthPacking,
      map: this.texture,
      alphaTest: 0.42,
    });

    this.mesh = new THREE.Mesh(geo, mat);
    this.mesh.customDepthMaterial = depthMat;
    this.mesh.castShadow = true;
    this.mesh.receiveShadow = false;
    this.mesh.position.y = height * 0.5;

    this.group = new THREE.Group();
    this.group.add(this.mesh);
    this.draw(this.keys[0]);
  }

  draw(key) {
    const img = this.images[key];
    if (!img || this.currentKey === key) return;
    this.currentKey = key;
    this.ctx.clearRect(0, 0, this.canvas.width, this.canvas.height);
    this.ctx.drawImage(img, 0, 0, this.canvas.width, this.canvas.height);
    this.texture.needsUpdate = true;
  }

  faceCamera(camPos, { tiltZ = 0, bobY = 0, squash = 1.0 } = {}) {
    const p = this.group.position;
    const yaw = Math.atan2(camPos.x - p.x, camPos.z - p.z);
    this.group.rotation.set(0, yaw, tiltZ);
    this.mesh.position.y = this.height * 0.5 + bobY;
    this.mesh.scale.set(1 / Math.sqrt(squash), squash, 1);
  }
}

export function makeBadgePlane(topText, subText, accentHex = '#d8364b', width = 1.44, height = 0.56) {
  const c = document.createElement('canvas');
  c.width = 680;
  c.height = 280;
  const ctx = c.getContext('2d');
  ctx.fillStyle = '#fcf9f5';
  ctx.strokeStyle = '#060501';
  ctx.lineWidth = 14;
  ctx.beginPath();
  ctx.roundRect(14, 14, 652, 252, 36);
  ctx.fill();
  ctx.stroke();

  ctx.fillStyle = accentHex;
  ctx.beginPath();
  ctx.roundRect(28, 28, 624, 24, 10);
  ctx.fill();

  ctx.fillStyle = '#060501';
  let topSize = 66;
  ctx.font = `800 ${topSize}px "Poppins", Arial, sans-serif`;
  while (ctx.measureText(topText).width > 580 && topSize > 32) {
    topSize -= 4;
    ctx.font = `800 ${topSize}px "Poppins", Arial, sans-serif`;
  }
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.fillText(topText, 340, 128);

  ctx.fillStyle = '#1c2544';
  let subSize = 32;
  ctx.font = `800 ${subSize}px "Poppins", Arial, sans-serif`;
  while (ctx.measureText(subText).width > 580 && subSize > 18) {
    subSize -= 2;
    ctx.font = `800 ${subSize}px "Poppins", Arial, sans-serif`;
  }
  ctx.fillText(subText, 340, 212);

  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  return new THREE.Mesh(
    new THREE.PlaneGeometry(width, height),
    new THREE.MeshBasicMaterial({ map: tex, transparent: true, alphaTest: 0.2, side: THREE.DoubleSide })
  );
}

export function createStageSystem({ bgColor = 0x1c60ba, fogColor = 0x7cc0ee, fogNear = 26, fogFar = 68 } = {}) {
  const captionEl = document.getElementById('caption-text');
  const canvas = document.getElementById('gl-canvas');
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true });
  renderer.setSize(WIDTH, HEIGHT, false);
  renderer.setPixelRatio(1);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.NoToneMapping;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(bgColor);
  scene.fog = new THREE.Fog(fogColor, fogNear, fogFar);
  const camera = new THREE.PerspectiveCamera(45, WIDTH / HEIGHT, 0.1, 140);

  const depthTexture = new THREE.DepthTexture(WIDTH, HEIGHT);
  depthTexture.type = THREE.UnsignedIntType;
  const mainRT = new THREE.WebGLRenderTarget(WIDTH, HEIGHT, {
    type: THREE.HalfFloatType,
    minFilter: THREE.LinearFilter,
    magFilter: THREE.LinearFilter,
    format: THREE.RGBAFormat,
    depthTexture,
  });
  const prevRT = new THREE.WebGLRenderTarget(WIDTH, HEIGHT, {
    type: THREE.HalfFloatType,
    minFilter: THREE.LinearFilter,
    magFilter: THREE.LinearFilter,
    format: THREE.RGBAFormat,
  });

  const postScene = new THREE.Scene();
  const postCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  const postMat = new THREE.ShaderMaterial({
    uniforms: {
      tColor: { value: mainRT.texture },
      tPrev: { value: prevRT.texture },
      tDepth: { value: depthTexture },
      uRes: { value: new THREE.Vector2(WIDTH, HEIGHT) },
      uCamNear: { value: 0.1 },
      uCamFar: { value: 140.0 },
      uFocusDist: { value: 5.0 },
      uDofStrength: { value: 0.0 },
      uWhipDir: { value: new THREE.Vector2(0, 0) },
      uWhipAmt: { value: 0.0 },
      uSpeedLines: { value: 0.0 },
      uFadeMix: { value: 0.0 },
      uTime: { value: 0.0 },
    },
    vertexShader: `varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }`,
    fragmentShader: `
      uniform sampler2D tColor;
      uniform sampler2D tPrev;
      uniform sampler2D tDepth;
      uniform vec2 uRes;
      uniform float uCamNear;
      uniform float uCamFar;
      uniform float uFocusDist;
      uniform float uDofStrength;
      uniform vec2 uWhipDir;
      uniform float uWhipAmt;
      uniform float uSpeedLines;
      uniform float uFadeMix;
      uniform float uTime;
      varying vec2 vUv;

      float linearizeDepth(float z) {
        float ndc = z * 2.0 - 1.0;
        return (2.0 * uCamNear * uCamFar) / (uCamFar + uCamNear - ndc * (uCamFar - uCamNear));
      }

      void main() {
        vec3 col = texture2D(tColor, vUv).rgb;
        if (uDofStrength > 0.01) {
          float d = linearizeDepth(texture2D(tDepth, vUv).r);
          float coc = clamp(abs(d - uFocusDist) / 4.2, 0.0, 1.0) * uDofStrength;
          if (coc > 0.02) {
            vec2 px = (1.0 / uRes) * (coc * 9.5);
            vec3 acc = col;
            acc += texture2D(tColor, vUv + vec2( px.x,  0.0)).rgb;
            acc += texture2D(tColor, vUv + vec2(-px.x,  0.0)).rgb;
            acc += texture2D(tColor, vUv + vec2( 0.0,  px.y)).rgb;
            acc += texture2D(tColor, vUv + vec2( 0.0, -px.y)).rgb;
            acc += texture2D(tColor, vUv + vec2( px.x,  px.y) * 0.7).rgb;
            acc += texture2D(tColor, vUv + vec2(-px.x,  px.y) * 0.7).rgb;
            acc += texture2D(tColor, vUv + vec2( px.x, -px.y) * 0.7).rgb;
            acc += texture2D(tColor, vUv + vec2(-px.x, -px.y) * 0.7).rgb;
            col = acc / 9.0;
          }
        }
        if (uWhipAmt > 0.01) {
          vec3 blur = vec3(0.0);
          for (int i = -4; i <= 4; i++) {
            float fi = float(i) / 4.0;
            vec2 suv = clamp(vUv + uWhipDir * fi * uWhipAmt * 0.055, 0.0, 1.0);
            blur += texture2D(tColor, suv).rgb;
          }
          col = mix(col, blur / 9.0, clamp(uWhipAmt, 0.0, 1.0));
        }
        if (uSpeedLines > 0.01) {
          vec2 p = vUv - vec2(0.5, 0.46);
          float r = length(p);
          float ang = atan(p.y, p.x);
          float rays = sin(ang * 38.0 + uTime * 22.0) * 0.5 + 0.5;
          float sharp = smoothstep(0.86, 0.98, rays) * smoothstep(0.27, 0.55, r);
          col = mix(col, vec3(0.99, 0.98, 0.96), sharp * uSpeedLines * 0.75);
        }
        if (uFadeMix > 0.005) {
          vec3 prevCol = texture2D(tPrev, vUv).rgb;
          col = mix(prevCol, col, 1.0 - uFadeMix);
        }
        float luma = dot(col, vec3(0.299, 0.587, 0.114));
        col = mix(vec3(luma), col, 1.06);
        float vig = smoothstep(0.96, 0.38, length(vUv - 0.5));
        col *= mix(0.88, 1.0, vig);
        gl_FragColor = vec4(col, 1.0);
        #include <colorspace_fragment>
      }
    `,
  });
  postScene.add(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), postMat));

  const hemiLight = new THREE.HemisphereLight(0xb2dcff, 0x6f604e, 1.18);
  scene.add(hemiLight);
  const sunLight = new THREE.DirectionalLight(0xfff5e0, 1.55);
  sunLight.position.set(7, 16, 13);
  sunLight.castShadow = true;
  sunLight.shadow.mapSize.set(2048, 2048);
  sunLight.shadow.camera.near = 2;
  sunLight.shadow.camera.far = 50;
  sunLight.shadow.camera.left = -12;
  sunLight.shadow.camera.right = 12;
  sunLight.shadow.camera.top = 12;
  sunLight.shadow.camera.bottom = -12;
  sunLight.shadow.bias = -0.0005;
  scene.add(sunLight);
  const fillLight = new THREE.DirectionalLight(0xd9efff, 0.65);
  fillLight.position.set(-8, 9, 12);
  scene.add(fillLight);

  function setCam(pos, target, fov = 45) {
    camera.fov = fov;
    camera.updateProjectionMatrix();
    camera.position.set(pos[0], pos[1], pos[2]);
    camera.lookAt(target[0], target[1], target[2]);
  }

  return {
    renderer,
    scene,
    camera,
    mainRT,
    prevRT,
    postScene,
    postCam,
    postMat,
    hemiLight,
    sunLight,
    fillLight,
    captionEl,
    setCam,
  };
}
