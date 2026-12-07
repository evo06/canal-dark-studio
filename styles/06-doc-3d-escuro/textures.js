/**
 * Deterministic PRNG and procedural canvas textures for Dark 3D Documentary style.
 */
import * as THREE from '../../vendor/three.js/build/three.module.js';

export function mulberry32(seed) {
  let a = seed >>> 0;
  return function () {
    a |= 0;
    a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export function installDeterministicRandom(seed = 1337) {
  Math.random = mulberry32(seed);
}

function makeCanvas(w, h) {
  const c = document.createElement('canvas');
  c.width = w;
  c.height = h;
  return c;
}

function wrapTexture(canvas, { repeatX = 1, repeatY = 1, srgb = true } = {}) {
  const tex = new THREE.CanvasTexture(canvas);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(repeatX, repeatY);
  tex.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
  tex.anisotropy = 4;
  tex.needsUpdate = true;
  return tex;
}

export function makeDarkFloorTexture(seed = 101) {
  const rng = mulberry32(seed);
  const c = makeCanvas(512, 512);
  const ctx = c.getContext('2d');
  ctx.fillStyle = '#1d2128';
  ctx.fillRect(0, 0, 512, 512);

  for (let i = 0; i < 6500; i++) {
    const x = rng() * 512;
    const y = rng() * 512;
    const r = 1 + rng() * 3.5;
    const v = 22 + Math.floor(rng() * 24);
    ctx.fillStyle = `rgba(${v},${v + 3},${v + 7},0.22)`;
    ctx.fillRect(x, y, r, r);
  }
  return wrapTexture(c, { repeatX: 2, repeatY: 2 });
}

export function makeCobbleTexture(seed = 202) {
  const rng = mulberry32(seed);
  const c = makeCanvas(512, 512);
  const ctx = c.getContext('2d');
  ctx.fillStyle = '#12161c';
  ctx.fillRect(0, 0, 512, 512);

  const rows = 12;
  const cols = 8;
  const ch = 512 / rows;
  const cw = 512 / cols;
  for (let r = 0; r < rows; r++) {
    const offset = (r % 2) * (cw * 0.5);
    for (let col = -1; col <= cols; col++) {
      const x = col * cw + offset + 3;
      const y = r * ch + 3;
      const shade = 28 + Math.floor(rng() * 26);
      ctx.fillStyle = `rgb(${shade},${shade + 3},${shade + 7})`;
      ctx.fillRect(x, y, cw - 6, ch - 6);
    }
  }
  for (let i = 0; i < 4000; i++) {
    const v = 14 + Math.floor(rng() * 30);
    ctx.fillStyle = `rgba(${v},${v},${v + 4},0.18)`;
    ctx.fillRect(rng() * 512, rng() * 512, 2, 2);
  }
  return wrapTexture(c, { repeatX: 4, repeatY: 4 });
}

export function makeWoodTexture(seed = 303, baseHex = '#3a2417') {
  const rng = mulberry32(seed);
  const c = makeCanvas(512, 512);
  const ctx = c.getContext('2d');
  ctx.fillStyle = baseHex;
  ctx.fillRect(0, 0, 512, 512);

  for (let y = 0; y < 512; y += 2) {
    const tone = Math.floor(rng() * 24) - 12;
    ctx.fillStyle = tone >= 0 ? `rgba(255,215,170,${tone / 180})` : `rgba(0,0,0,${-tone / 120})`;
    ctx.fillRect(0, y, 512, 2);
  }
  ctx.strokeStyle = 'rgba(10,6,3,0.48)';
  ctx.lineWidth = 3;
  for (let p = 1; p < 6; p++) {
    const y = (p * 512) / 6;
    ctx.beginPath();
    ctx.moveTo(0, y);
    ctx.lineTo(512, y);
    ctx.stroke();
  }
  return wrapTexture(c, { repeatX: 2, repeatY: 2 });
}

export function makeBarkTexture(seed = 404) {
  const rng = mulberry32(seed);
  const c = makeCanvas(512, 512);
  const ctx = c.getContext('2d');
  ctx.fillStyle = '#2d241d';
  ctx.fillRect(0, 0, 512, 512);
  for (let i = 0; i < 320; i++) {
    const x = rng() * 512;
    const y = rng() * 512;
    const h = 25 + rng() * 90;
    const w = 3 + rng() * 7;
    const dark = rng() > 0.45;
    ctx.fillStyle = dark ? 'rgba(12,9,7,0.55)' : 'rgba(92,76,61,0.35)';
    ctx.fillRect(x, y, w, h);
  }
  return wrapTexture(c, { repeatX: 2, repeatY: 3 });
}

export function makeSoilCutTexture(seed = 505) {
  const rng = mulberry32(seed);
  const c = makeCanvas(512, 512);
  const ctx = c.getContext('2d');
  const grad = ctx.createLinearGradient(0, 0, 0, 512);
  grad.addColorStop(0, '#3a2c20');
  grad.addColorStop(0.18, '#322419');
  grad.addColorStop(1, '#1e1610');
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, 512, 512);

  for (let i = 0; i < 8500; i++) {
    const x = rng() * 512;
    const y = rng() * 512;
    const r = 1 + rng() * 4;
    const light = rng() > 0.5;
    ctx.fillStyle = light ? 'rgba(125,94,65,0.22)' : 'rgba(10,7,4,0.28)';
    ctx.fillRect(x, y, r, r);
  }
  // Fine horizontal soil strata & pale root threads
  ctx.strokeStyle = 'rgba(130,104,76,0.24)';
  ctx.lineWidth = 1.5;
  for (let k = 0; k < 28; k++) {
    let x = rng() * 460;
    let y = 20 + rng() * 460;
    ctx.beginPath();
    ctx.moveTo(x, y);
    for (let s = 0; s < 5; s++) {
      x += 12 + rng() * 18;
      y += (rng() - 0.4) * 14;
      ctx.lineTo(x, y);
    }
    ctx.stroke();
  }
  return wrapTexture(c, { repeatX: 1, repeatY: 1 });
}

export function makePaperTexture(seed = 606, withInk = true) {
  const rng = mulberry32(seed);
  const c = makeCanvas(512, 512);
  const ctx = c.getContext('2d');
  ctx.fillStyle = '#ddd3bd';
  ctx.fillRect(0, 0, 512, 512);
  for (let i = 0; i < 2400; i++) {
    const v = 185 + Math.floor(rng() * 40);
    ctx.fillStyle = `rgba(${v},${v - 10},${v - 25},0.25)`;
    ctx.fillRect(rng() * 512, rng() * 512, 2, 2);
  }
  if (withInk) {
    ctx.fillStyle = 'rgba(35,30,26,0.65)';
    for (let line = 0; line < 14; line++) {
      const y = 76 + line * 26;
      const w = 180 + rng() * 210;
      ctx.fillRect(62, y, w, 4);
    }
    ctx.strokeStyle = 'rgba(155,34,42,0.72)';
    ctx.lineWidth = 5;
    ctx.beginPath();
    ctx.arc(385, 410, 34, 0, Math.PI * 2);
    ctx.stroke();
  }
  return wrapTexture(c, { repeatX: 1, repeatY: 1 });
}

export function makeGoldTexture(seed = 707) {
  const rng = mulberry32(seed);
  const c = makeCanvas(256, 256);
  const ctx = c.getContext('2d');
  ctx.fillStyle = '#d4a644';
  ctx.fillRect(0, 0, 256, 256);
  for (let i = 0; i < 1200; i++) {
    ctx.fillStyle = rng() > 0.5 ? 'rgba(255,232,160,0.16)' : 'rgba(120,84,22,0.16)';
    ctx.fillRect(rng() * 256, rng() * 256, 4, 2);
  }
  return wrapTexture(c);
}

export function makeTulipPetalTexture(seed = 808) {
  const rng = mulberry32(seed);
  const c = makeCanvas(512, 512);
  const ctx = c.getContext('2d');
  const grad = ctx.createLinearGradient(0, 512, 0, 0);
  grad.addColorStop(0, '#f4ebd9');
  grad.addColorStop(0.55, '#fbf7ef');
  grad.addColorStop(1, '#ffffff');
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, 512, 512);

  // Flame streaks of Semper Augustus (broken tulip virus)
  for (let i = 0; i < 24; i++) {
    const cx = 18 + i * 21 + (rng() - 0.5) * 8;
    const width = 4 + rng() * 11;
    const streakGrad = ctx.createLinearGradient(cx, 512, cx, 40);
    streakGrad.addColorStop(0, 'rgba(145, 16, 38, 0.25)');
    streakGrad.addColorStop(0.45, 'rgba(182, 18, 46, 0.92)');
    streakGrad.addColorStop(1, 'rgba(195, 23, 60, 0.85)');
    ctx.fillStyle = streakGrad;
    ctx.beginPath();
    ctx.moveTo(cx - width * 0.3, 490);
    ctx.quadraticCurveTo(cx + (rng() - 0.5) * 28, 250, cx - width, 24);
    ctx.lineTo(cx + width, 24);
    ctx.quadraticCurveTo(cx + (rng() - 0.5) * 28, 250, cx + width * 0.3, 490);
    ctx.closePath();
    ctx.fill();
  }
  return wrapTexture(c);
}

export function makeAmazonMapTexture(seed = 909) {
  const rng = mulberry32(seed);
  const c = makeCanvas(1024, 1024);
  const ctx = c.getContext('2d');
  // Deep ocean navy background
  ctx.fillStyle = '#040d16';
  ctx.fillRect(0, 0, 1024, 1024);

  // Subtle latitude/longitude grid
  ctx.strokeStyle = 'rgba(88, 207, 228, 0.08)';
  ctx.lineWidth = 1.5;
  for (let p = 64; p < 1024; p += 64) {
    ctx.beginPath();
    ctx.moveTo(p, 0);
    ctx.lineTo(p, 1024);
    ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(0, p);
    ctx.lineTo(1024, p);
    ctx.stroke();
  }

  // Stylized South America / Brazil + neighbors silhouette
  ctx.fillStyle = '#0c2236';
  ctx.strokeStyle = 'rgba(88, 207, 228, 0.42)';
  ctx.lineWidth = 3;
  ctx.beginPath();
  ctx.moveTo(150, 175); // Colombia/Venezuela NW
  ctx.lineTo(395, 130); // Guianas
  ctx.lineTo(665, 225); // Para / Amapa coast
  ctx.lineTo(875, 365); // Nordeste tip
  ctx.lineTo(840, 560); // Bahia / SE coast
  ctx.lineTo(695, 760); // Sul coast
  ctx.lineTo(545, 920); // Uruguay/Rio Grande
  ctx.lineTo(360, 865); // Argentina/Paraguay border
  ctx.lineTo(190, 670); // Bolivia/Chile Andes
  ctx.lineTo(125, 420); // Peru Pacific coast
  ctx.closePath();
  ctx.fill();
  ctx.stroke();

  // Bolivia silhouette inside continent
  ctx.fillStyle = '#081827';
  ctx.beginPath();
  ctx.moveTo(235, 515);
  ctx.lineTo(365, 520);
  ctx.lineTo(435, 650);
  ctx.lineTo(335, 735);
  ctx.lineTo(220, 680);
  ctx.closePath();
  ctx.fill();
  ctx.strokeStyle = 'rgba(255, 162, 74, 0.35)';
  ctx.lineWidth = 2.5;
  ctx.stroke();

  // Acre wedge (highlighted region on Brazil-Bolivia-Peru tri-border)
  ctx.fillStyle = 'rgba(88, 207, 228, 0.24)';
  ctx.beginPath();
  ctx.moveTo(215, 468);
  ctx.lineTo(345, 452);
  ctx.lineTo(365, 512);
  ctx.lineTo(265, 525);
  ctx.lineTo(215, 498);
  ctx.closePath();
  ctx.fill();

  ctx.save();
  ctx.setLineDash([10, 8]);
  ctx.strokeStyle = '#58cfe4';
  ctx.lineWidth = 4;
  ctx.stroke();
  ctx.restore();

  // Amazon & Madeira river system reaching Atlantic coast
  ctx.strokeStyle = 'rgba(88, 207, 228, 0.52)';
  ctx.lineWidth = 4;
  const rivers = [
    [[210, 340], [340, 345], [500, 315], [645, 245]], // Amazonas -> Atlantico
    [[275, 488], [375, 430], [470, 355], [530, 310]], // Madeira -> Amazonas
    [[245, 460], [330, 395], [405, 338]], // Purus
  ];
  for (const pts of rivers) {
    ctx.beginPath();
    ctx.moveTo(pts[0][0], pts[0][1]);
    for (let i = 1; i < pts.length; i++) {
      ctx.lineTo(pts[i][0], pts[i][1]);
    }
    ctx.stroke();
  }

  for (let i = 0; i < 1400; i++) {
    ctx.fillStyle = `rgba(255,255,255,${0.012 + rng() * 0.02})`;
    ctx.fillRect(rng() * 1024, rng() * 1024, 2, 2);
  }
  return wrapTexture(c);
}

export function makePoundBundleTexture(seed = 918) {
  const rng = mulberry32(seed);
  const c = makeCanvas(256, 256);
  const ctx = c.getContext('2d');
  ctx.fillStyle = '#384e3c';
  ctx.fillRect(0, 0, 256, 256);
  for (let y = 0; y < 256; y += 8) {
    ctx.fillStyle = y % 16 === 0 ? 'rgba(20,30,22,0.45)' : 'rgba(130,165,135,0.16)';
    ctx.fillRect(0, y, 256, 3);
  }
  ctx.strokeStyle = 'rgba(222, 208, 170, 0.65)';
  ctx.lineWidth = 5;
  ctx.strokeRect(14, 14, 228, 228);
  // Currency strap band
  ctx.fillStyle = '#d6c396';
  ctx.fillRect(92, 0, 72, 256);
  for (let i = 0; i < 400; i++) {
    ctx.fillStyle = `rgba(0,0,0,${rng() * 0.12})`;
    ctx.fillRect(rng() * 256, rng() * 256, 3, 2);
  }
  return wrapTexture(c);
}

export function makeCanalMapTexture(seed = 955) {
  const rng = mulberry32(seed);
  const c = makeCanvas(512, 512);
  const ctx = c.getContext('2d');
  ctx.fillStyle = '#07141f';
  ctx.fillRect(0, 0, 512, 512);
  ctx.strokeStyle = 'rgba(88,207,228,0.22)';
  ctx.lineWidth = 3;
  for (let i = 0; i < 18; i++) {
    const x = rng() * 512;
    ctx.beginPath();
    ctx.moveTo(x, 0);
    ctx.lineTo(x + (rng() - 0.5) * 60, 512);
    ctx.stroke();
  }
  return wrapTexture(c);
}
