/**
 * Dark 3D Documentary post-processing pipeline in exact Guia 06 Section 3 order:
 * Render -> GTAO (AO) -> Bokeh (DOF) -> UnrealBloom -> OutputPass (ACES) -> Vignette + light Film Grain.
 */
import * as THREE from '../../vendor/three.js/build/three.module.js';
import { EffectComposer } from '../../vendor/three.js/examples/jsm/postprocessing/EffectComposer.js';
import { RenderPass } from '../../vendor/three.js/examples/jsm/postprocessing/RenderPass.js';
import { GTAOPass } from '../../vendor/three.js/examples/jsm/postprocessing/GTAOPass.js';
import { BokehPass } from '../../vendor/three.js/examples/jsm/postprocessing/BokehPass.js';
import { UnrealBloomPass } from '../../vendor/three.js/examples/jsm/postprocessing/UnrealBloomPass.js';
import { OutputPass } from '../../vendor/three.js/examples/jsm/postprocessing/OutputPass.js';
import { ShaderPass } from '../../vendor/three.js/examples/jsm/postprocessing/ShaderPass.js';

const VignetteGrainShader = {
  uniforms: {
    tDiffuse: { value: null },
    uFrame: { value: 0.0 },
    uVignette: { value: 0.44 },
    uGrain: { value: 0.016 },
  },
  vertexShader: /* glsl */ `
    varying vec2 vUv;
    void main() {
      vUv = uv;
      gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
    }
  `,
  fragmentShader: /* glsl */ `
    uniform sampler2D tDiffuse;
    uniform float uFrame;
    uniform float uVignette;
    uniform float uGrain;
    varying vec2 vUv;

    float hash12(vec2 p) {
      vec3 p3 = fract(vec3(p.xyx) * 0.1031);
      p3 += dot(p3, p3.yzx + 33.33);
      return fract((p3.x + p3.y) * p3.z);
    }

    void main() {
      vec4 col = texture2D(tDiffuse, vUv);
      vec2 centered = vUv - 0.5;
      centered.y *= 1.15;
      float r2 = dot(centered, centered);
      float vig = 1.0 - smoothstep(0.18, 0.78, r2) * uVignette;
      col.rgb *= vig;

      float noise = hash12(vUv * vec2(1080.0, 1920.0) + vec2(uFrame * 17.31, uFrame * 9.17)) - 0.5;
      col.rgb += noise * uGrain;
      gl_FragColor = vec4(clamp(col.rgb, 0.0, 1.0), col.a);
    }
  `,
};

export function createDocPostPipeline(renderer, scene, camera, width = 1080, height = 1920) {
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.05;
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;

  const rt = new THREE.WebGLRenderTarget(width, height, {
    type: THREE.HalfFloatType,
    samples: 0,
  });

  const composer = new EffectComposer(renderer, rt);
  composer.setPixelRatio(1);
  composer.setSize(width, height);

  // 1. Base render
  const renderPass = new RenderPass(scene, camera);
  composer.addPass(renderPass);

  // 2. Ambient Occlusion (GTAO)
  const gtaoPass = new GTAOPass(scene, camera, width, height);
  gtaoPass.output = GTAOPass.OUTPUT.Default;
  gtaoPass.blendIntensity = 0.65;
  gtaoPass.updateGtaoMaterial({
    radius: 0.42,
    distanceExponent: 1.5,
    thickness: 1.0,
    samples: 16,
  });
  composer.addPass(gtaoPass);

  // 3. Depth of Field
  const bokehPass = new BokehPass(scene, camera, {
    focus: 5.0,
    aperture: 0.00028,
    maxblur: 0.010,
  });
  composer.addPass(bokehPass);

  // 4. Bloom
  const bloomPass = new UnrealBloomPass(
    new THREE.Vector2(width, height),
    0.34,
    0.45,
    0.84
  );
  composer.addPass(bloomPass);

  // 5. ACES Filmic ToneMapping + sRGB OutputPass
  const outputPass = new OutputPass();
  composer.addPass(outputPass);

  // 6. Subtle Vignette + Light Film Grain
  const vigGrainPass = new ShaderPass(VignetteGrainShader);
  composer.addPass(vigGrainPass);

  function setShotPost({
    focus = 5.0,
    aperture = 0.00026,
    maxblur = 0.009,
    bloomStrength = 0.34,
    bloomThreshold = 0.84,
    gtaoEnabled = true,
    gtaoIntensity = 0.65,
    exposure = 1.08,
    vignette = 0.40,
    grain = 0.014,
    frame = 0,
  } = {}) {
    camera.updateProjectionMatrix();

    gtaoPass.enabled = gtaoEnabled;
    gtaoPass.blendIntensity = gtaoIntensity;
    gtaoPass.gtaoMaterial.uniforms.cameraNear.value = camera.near;
    gtaoPass.gtaoMaterial.uniforms.cameraFar.value = camera.far;
    gtaoPass.gtaoMaterial.uniforms.cameraProjectionMatrix.value.copy(camera.projectionMatrix);
    gtaoPass.gtaoMaterial.uniforms.cameraProjectionMatrixInverse.value.copy(camera.projectionMatrixInverse);
    gtaoPass.pdMaterial.uniforms.cameraProjectionMatrixInverse.value.copy(camera.projectionMatrixInverse);

    bokehPass.enabled = aperture > 0 && maxblur > 0;
    bokehPass.uniforms.focus.value = focus;
    bokehPass.uniforms.aperture.value = aperture;
    bokehPass.uniforms.maxblur.value = maxblur;

    bloomPass.strength = bloomStrength;
    bloomPass.threshold = bloomThreshold;

    renderer.toneMappingExposure = exposure;

    vigGrainPass.uniforms.uFrame.value = frame;
    vigGrainPass.uniforms.uVignette.value = vignette;
    vigGrainPass.uniforms.uGrain.value = grain;
  }

  return {
    composer,
    gtaoPass,
    bokehPass,
    bloomPass,
    outputPass,
    vigGrainPass,
    setShotPost,
  };
}
