---
name: threejs
description: >-
  Use this skill whenever creating 3D scenes, globes, animated maps, geographic zooms,
  3D timelines, data visualizations, or WebGL/WebGPU motion graphics for vertical (1080x1920)
  or horizontal (1920x1080) YouTube curiosity videos using the local Three.js repository
  in vendor/three.js.
---

# Three.js (Produção 3D para Vídeos de Curiosidades)

Este projeto inclui o código-fonte, exemplos, fontes e documentação oficial do Three.js (`v0.187.0`) em `vendor/three.js/`.
Use esta skill para construir **cenas 3D determinísticas** (globos terrestres, mapas em relevo, rotas geográficas, comparações de escala territorial, objetos históricos e infográficos 3D) integráveis com `still-to-film` (HyperFrames) ou renderização frame-a-frame para `ffmpeg`.

## Referências Locais no Repositório

- Guia oficial para LLMs: `vendor/three.js/docs/llms.txt` e `vendor/three.js/docs/llms-full.txt`
- Core da biblioteca: `vendor/three.js/build/three.module.js`, `vendor/three.js/build/three.webgpu.js`, `vendor/three.js/build/three.tsl.js`
- Addons (`OrbitControls`, `GLTFLoader`, `EffectComposer`, `TextGeometry`, `Line2`, etc.): `vendor/three.js/examples/jsm/`
- Exemplos de referência: `vendor/three.js/examples/`

## Regras Obrigatórias de Código (Three.js v0.187+)

1. **Use Import Maps modernos (nunca CDN antiga r128):**
   Para páginas locais servidas na raiz do projeto ou via servidor local:
   ```html
   <script type="importmap">
   {
     "imports": {
       "three": "/vendor/three.js/build/three.module.js",
       "three/addons/": "/vendor/three.js/examples/jsm/"
     }
   }
   </script>
   <script type="module">
   import * as THREE from 'three';
   </script>
   ```
   *(Se usar WebGPU/TSL, adicione `"three/webgpu": "/vendor/three.js/build/three.webgpu.js"` e `"three/tsl": "/vendor/three.js/build/three.tsl.js"`).*
2. **Prefira `WebGLRenderer`** para máxima compatibilidade com Playwright / Puppeteer / HyperFrames headless; use `WebGPURenderer` + TSL apenas quando precisar de compute shaders ou node materials avançados.
3. **Frame-a-frame determinístico (sem `requestAnimationFrame` livre):**
   Para renderizar vídeos em 30fps ou 60fps sem engasgos, toda animação deve ser função pura do tempo `t` (em segundos) ou do número do frame `frameIndex`:
   ```js
   window.renderAtTime = (t) => {
     // Atualiza câmera, rotações, rotas e shaders em função exclusiva de t
     renderer.render(scene, camera);
   };
   ```

## Padrões para Vídeos Verticais de Curiosidades (9:16 — 1080×1920)

- **Aspect ratio e Safe Zones:** Configure `camera.aspect = 1080 / 1920` (`0.5625`). Mantenha o objeto 3D principal nos **55% centrais** da tela:
  - Topo (0–15%): livre para título / gancho visual.
  - Base (75–100%): livre para legendas dinâmicas e UI do YouTube Shorts.
- **Casos de uso ideais no canal:**
  1. **Globo 3D & Zoom Geográfico:** Esfera texturizada + marcadores 3D + arcos de voo (`CatmullRomCurve3` + `TubeGeometry`) para explicar fronteiras, distâncias e rotas.
  2. **Mapas Extrudados & Comparação Territorial:** Converter GeoJSON em `THREE.Shape` + `THREE.ExtrudeGeometry` para levantar estados/países (ex.: Pernambuco colonial vs. atual, comparação de territórios).
  3. **Linhas do Tempo & Camadas Históricas:** Câmera viajando em eixo Z através de placas e objetos 3D iluminados.
- **Integração com `shot-director` e `still-to-film`:**
  - Defina antes o movimento exato da câmera (início, fim, duração, easing, elemento fixo) usando `shot-director`.
  - Exporte com fundo transparente (`alpha: true`, `setClearColor(0x000000, 0)`) quando for compor sobre o cenário/professor no `ffmpeg`, ou com iluminação de estúdio completa (`PMREMGenerator` + `DirectionalLight` + sombras) quando for cena full-screen.
