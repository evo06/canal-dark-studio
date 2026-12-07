/**
 * Deterministic HTML documentary overlays (Fern style — Guia 06 Section 8 & 9).
 * NO speech-following subtitles! Only place/date tags, projected 3D callouts,
 * measure labels, and exact spoken numbers.
 */
import * as THREE from '../../vendor/three.js/build/three.module.js';

export function injectOverlayStyles() {
  if (document.getElementById('doc3d-overlay-styles')) return;
  const style = document.createElement('style');
  style.id = 'doc3d-overlay-styles';
  style.textContent = `
    #overlay-layer {
      position: absolute;
      inset: 0;
      width: 1080px;
      height: 1920px;
      pointer-events: none;
      overflow: hidden;
      z-index: 10;
    }
    #watermark {
      position: absolute;
      top: 46px;
      right: 44px;
      font-family: "Bahnschrift", "Segoe UI", Arial, sans-serif;
      font-size: 20px;
      font-weight: 600;
      letter-spacing: 0.6px;
      color: rgba(235, 240, 246, 0.46);
    }
    /* Bottom-left place/date label: 5-7% X (64px), ~78% Y (1498px safe above Shorts UI) */
    #place-tag {
      position: absolute;
      left: 64px;
      top: 1495px;
      display: none;
      max-width: 820px;
    }
    #place-top-wrap {
      position: relative;
      display: inline-block;
      padding: 6px 14px 10px 0px;
    }
    #place-top-text {
      position: relative;
      z-index: 2;
      font-family: "Bahnschrift", "Montserrat", "Segoe UI", Arial, sans-serif;
      font-style: italic;
      font-weight: 700;
      font-size: 56px;
      line-height: 1.04;
      letter-spacing: 1.2px;
      text-transform: uppercase;
      color: #f6f8fb;
      text-shadow: 0 2px 12px rgba(0,0,0,0.65);
    }
    #place-red-bar {
      position: absolute;
      left: 0;
      bottom: 0;
      width: 100%;
      background: #C3173C;
      z-index: 1;
    }
    #place-sub {
      margin-top: 10px;
      font-family: "Bahnschrift", "Segoe UI", Arial, sans-serif;
      font-weight: 400;
      font-size: 32px;
      line-height: 1.2;
      letter-spacing: 0.4px;
      color: rgba(236, 240, 246, 0.90);
      text-shadow: 0 2px 10px rgba(0,0,0,0.75);
    }
    /* Variant: monospace typed blue/dark visor box */
    #visor-tag {
      position: absolute;
      left: 64px;
      top: 1510px;
      display: none;
      padding: 12px 18px;
      background: rgba(8, 22, 38, 0.84);
      border-left: 5px solid #58CFE4;
      font-family: "Consolas", "Courier New", monospace;
      font-size: 28px;
      font-weight: 700;
      letter-spacing: 1.5px;
      text-transform: uppercase;
      color: #e6f6ff;
      box-shadow: 0 6px 24px rgba(0,0,0,0.55);
    }
    /* Big centered/lower spoken number cue */
    #number-callout {
      position: absolute;
      left: 64px;
      right: 64px;
      top: 1470px;
      display: none;
      text-align: left;
    }
    #number-callout .num-main {
      display: inline-block;
      padding: 10px 22px;
      background: rgba(6, 10, 16, 0.90);
      border-left: 6px solid #FFA24A;
      font-family: "Bahnschrift", "Segoe UI", Arial, sans-serif;
      font-weight: 700;
      font-size: 62px;
      letter-spacing: 1px;
      color: #ffffff;
      text-shadow: 0 3px 16px rgba(0,0,0,0.85);
    }
    #number-callout .num-sub {
      margin-top: 6px;
      display: inline-block;
      padding: 6px 18px;
      background: rgba(6, 10, 16, 0.86);
      border-left: 6px solid rgba(255, 162, 74, 0.45);
      font-family: "Bahnschrift", "Segoe UI", Arial, sans-serif;
      font-weight: 400;
      font-size: 27px;
      color: rgba(240, 244, 250, 0.96);
    }
    /* Projected 3D labels + SVG leader lines */
    #callout-svg {
      position: absolute;
      inset: 0;
      width: 1080px;
      height: 1920px;
    }
    .world-tag {
      position: absolute;
      padding: 6px 12px;
      background: rgba(6, 10, 16, 0.82);
      border: 1px solid rgba(236, 242, 248, 0.28);
      font-family: "Bahnschrift", "Segoe UI", Arial, sans-serif;
      font-size: 27px;
      font-weight: 600;
      color: #f4f7fb;
      white-space: nowrap;
      text-shadow: 0 1px 6px rgba(0,0,0,0.8);
      transform: translateY(-50%);
    }
    .world-tag.accent-amber {
      border-color: rgba(255, 162, 74, 0.72);
    }
    .world-tag.accent-red {
      border-color: rgba(255, 42, 34, 0.72);
    }
    .world-tag.accent-cyan {
      border-color: rgba(88, 207, 228, 0.72);
    }
    .measure-tag {
      position: absolute;
      font-family: "Consolas", "Segoe UI", monospace;
      font-size: 24px;
      font-weight: 600;
      color: rgba(238, 242, 247, 0.92);
      text-shadow: 0 2px 6px rgba(0,0,0,0.9);
      transform: translateX(-50%);
      white-space: nowrap;
    }
  `;
  document.head.appendChild(style);
}

export function createOverlayDOM(watermarkHandle = '') {
  injectOverlayStyles();
  const stage = document.getElementById('stage');
  const layer = document.createElement('div');
  layer.id = 'overlay-layer';
  layer.innerHTML = `
    <svg id="callout-svg" viewBox="0 0 1080 1920"></svg>
    <div id="watermark">${watermarkHandle}</div>
    <div id="place-tag">
      <div id="place-top-wrap">
        <div id="place-top-text"></div>
        <div id="place-red-bar"></div>
      </div>
      <div id="place-sub"></div>
    </div>
    <div id="visor-tag"></div>
    <div id="number-callout">
      <div class="num-main"></div>
      <div class="num-sub"></div>
    </div>
    <div id="world-tags"></div>
  `;
  stage.appendChild(layer);
  return {
    layer,
    svg: document.getElementById('callout-svg'),
    placeTag: document.getElementById('place-tag'),
    placeTopText: document.getElementById('place-top-text'),
    placeRedBar: document.getElementById('place-red-bar'),
    placeSub: document.getElementById('place-sub'),
    visorTag: document.getElementById('visor-tag'),
    numberCallout: document.getElementById('number-callout'),
    worldTags: document.getElementById('world-tags'),
  };
}

export function projectToScreen(worldPos, camera, width = 1080, height = 1920) {
  const p = worldPos.clone().project(camera);
  return {
    x: (p.x * 0.5 + 0.5) * width,
    y: (-p.y * 0.5 + 0.5) * height,
    inFront: p.z >= -1 && p.z <= 1,
  };
}

/**
 * Render Fern-style place/date label:
 * Top line enters behind solid #C3173C block for 10 frames (0.40s), then shrinks to 7px underline;
 * Bottom line arrives word by word every 3-4 frames (0.14s); holds 4-6s, dry cut exit.
 */
export function renderPlaceTag(dom, t, config) {
  if (!config || t < config.start || t >= config.end) {
    dom.placeTag.style.display = 'none';
    return;
  }
  dom.placeTag.style.display = 'block';
  dom.placeTopText.textContent = config.top;

  const localT = t - config.start;
  const frames = localT * 25;
  // Block covers word for 10 frames (0-10), shrinks over frames 10-16 to ~7px underline
  let barPct = 100;
  let barPx = null;
  if (frames >= 10 && frames < 16) {
    const u = (frames - 10) / 6;
    const smooth = u * u * (3 - 2 * u);
    barPct = 100 * (1 - smooth);
    barPx = Math.max(7, Math.round(78 * (1 - smooth) + 7 * smooth));
  } else if (frames >= 16) {
    barPx = 7;
  }
  if (barPx !== null) {
    dom.placeRedBar.style.height = `${barPx}px`;
  } else {
    dom.placeRedBar.style.height = `${barPct}%`;
  }

  // Bottom line arrives 1 word every 3.5 frames starting at frame 6
  const words = config.bottom.split(/\s+/).filter(Boolean);
  const visCount = Math.max(0, Math.min(words.length, Math.floor((frames - 5) / 3.5) + 1));
  dom.placeSub.textContent = words.slice(0, visCount).join(' ');
}

export function renderVisorTag(dom, t, config) {
  if (!config || t < config.start || t >= config.end) {
    dom.visorTag.style.display = 'none';
    return;
  }
  dom.visorTag.style.display = 'block';
  const frames = (t - config.start) * 25;
  const nChars = Math.min(config.text.length, Math.max(1, Math.floor(frames * 2.4)));
  dom.visorTag.textContent = config.text.slice(0, nChars);
}

export function renderNumberCallout(dom, t, config) {
  if (!config || t < config.start || t >= config.end) {
    dom.numberCallout.style.display = 'none';
    return;
  }
  dom.numberCallout.style.display = 'block';
  dom.numberCallout.querySelector('.num-main').textContent = config.value;
  const subEl = dom.numberCallout.querySelector('.num-sub');
  if (config.sub) {
    subEl.style.display = 'table';
    subEl.textContent = config.sub;
  } else {
    subEl.style.display = 'none';
  }
}

/**
 * Render projected 3D callouts & optional crisp HTML measure line (text always below measure line).
 */
export function renderProjectedTags(dom, camera, tags = [], measureLine = null) {
  let svgHtml = '';
  let tagsHtml = '';

  for (const tag of tags) {
    const pt = projectToScreen(tag.worldPos, camera);
    if (!pt.inFront) continue;
    const dx = tag.dx ?? 95;
    const dy = tag.dy ?? -55;
    const lx = THREE.MathUtils.clamp(pt.x + dx, 64, 920);
    const ly = THREE.MathUtils.clamp(pt.y + dy, 120, 1420);
    const color = tag.lineColor || 'rgba(236, 242, 248, 0.78)';
    const cls = tag.accent ? `world-tag ${tag.accent}` : 'world-tag';

    svgHtml += `<circle cx="${pt.x.toFixed(1)}" cy="${pt.y.toFixed(1)}" r="6" fill="${color}" />`;
    svgHtml += `<polyline points="${pt.x.toFixed(1)},${pt.y.toFixed(1)} ${lx.toFixed(1)},${ly.toFixed(1)}" fill="none" stroke="${color}" stroke-width="2.5" />`;

    const alignRight = dx < 0;
    const style = alignRight
      ? `right:${(1080 - lx).toFixed(1)}px;top:${ly.toFixed(1)}px;`
      : `left:${lx.toFixed(1)}px;top:${ly.toFixed(1)}px;`;
    tagsHtml += `<div class="${cls}" style="${style}">${tag.label}</div>`;
  }

  if (measureLine) {
    const pA = projectToScreen(measureLine.a, camera);
    const pB = projectToScreen(measureLine.b, camera);
    if (pA.inFront && pB.inFront) {
      svgHtml += `<line x1="${pA.x.toFixed(1)}" y1="${pA.y.toFixed(1)}" x2="${pB.x.toFixed(1)}" y2="${pB.y.toFixed(1)}" stroke="#e4ebf2" stroke-width="2.5" stroke-dasharray="7 5" />`;
      svgHtml += `<circle cx="${pA.x.toFixed(1)}" cy="${pA.y.toFixed(1)}" r="4.5" fill="#e4ebf2" />`;
      svgHtml += `<circle cx="${pB.x.toFixed(1)}" cy="${pB.y.toFixed(1)}" r="4.5" fill="#e4ebf2" />`;
      const mx = (pA.x + pB.x) * 0.5;
      const my = Math.max(pA.y, pB.y) + 14; // strictly below measure line
      tagsHtml += `<div class="measure-tag" style="left:${mx.toFixed(1)}px;top:${my.toFixed(1)}px;">${measureLine.label}</div>`;
    }
  }

  dom.svg.innerHTML = svgHtml;
  dom.worldTags.innerHTML = tagsHtml;
}
