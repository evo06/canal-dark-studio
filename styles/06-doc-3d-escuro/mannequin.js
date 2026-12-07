/**
 * Faceless matte-grey mannequin builder + exact 2-bone analytical IK + geometric validator.
 * Follows Guia 06 Section 4 and Section 13.4 strictly.
 */
import * as THREE from '../../vendor/three.js/build/three.module.js';

export const MANNEQUIN_DIMS = {
  totalHeight: 1.76,
  hipHeight: 0.96,
  thighLen: 0.42,
  shinLen: 0.41,
  soleOffset: 0.075,
  upperArmLen: 0.28,
  forearmLen: 0.25,
  handReach: 0.06,
  shoulderHalfW: 0.205, // 0.41 total shoulder width
  hipHalfW: 0.102,
};

const _vA = new THREE.Vector3();
const _vB = new THREE.Vector3();
const _vC = new THREE.Vector3();
const _vD = new THREE.Vector3();
const _vE = new THREE.Vector3();
const _upY = new THREE.Vector3(0, 1, 0);
const _downY = new THREE.Vector3(0, -1, 0);
const _qTmp = new THREE.Quaternion();
const _mTmp = new THREE.Matrix4();

function setShadow(mesh) {
  mesh.castShadow = true;
  mesh.receiveShadow = true;
  return mesh;
}

/**
 * Create a segment oriented along -Y from pivot at (0,0,0) down to (0,-length,0).
 */
function makeLimbSegment(length, radiusTop, radiusBot, mat) {
  const group = new THREE.Group();
  const capH = Math.max(0.02, length - radiusTop * 0.65 - radiusBot * 0.65);
  const geo = new THREE.CylinderGeometry(radiusTop, radiusBot, capH, 22);
  const mesh = setShadow(new THREE.Mesh(geo, mat));
  mesh.position.y = -length * 0.5;
  group.add(mesh);

  const jointTop = setShadow(new THREE.Mesh(new THREE.SphereGeometry(radiusTop * 1.04, 20, 16), mat));
  group.add(jointTop);

  const jointBot = setShadow(new THREE.Mesh(new THREE.SphereGeometry(radiusBot * 1.04, 20, 16), mat));
  jointBot.position.y = -length;
  group.add(jointBot);
  return group;
}

export function createMannequin(name = 'mannequin') {
  const mat = new THREE.MeshStandardMaterial({
    color: 0xc9ccd0,
    roughness: 0.55,
    metalness: 0.04,
  });

  const root = new THREE.Group();
  root.name = name;

  // Pelvis / Hips pivot at hipHeight (0.96m)
  const hips = new THREE.Group();
  hips.position.set(0, MANNEQUIN_DIMS.hipHeight, 0);
  root.add(hips);

  // Smooth overlapping torso volumes (22 segments so waist & chest never look faceted)
  const pelvisGeo = new THREE.CapsuleGeometry(0.122, 0.12, 12, 22);
  const pelvisMesh = setShadow(new THREE.Mesh(pelvisGeo, mat));
  pelvisMesh.rotation.z = Math.PI * 0.5;
  pelvisMesh.scale.set(1.04, 1.12, 0.90);
  pelvisMesh.position.set(0, 0.01, 0);
  hips.add(pelvisMesh);

  // Spine + Abdomen (overlaps pelvis & chest generously so no black gap forms)
  const spine = new THREE.Group();
  spine.position.set(0, 0.07, 0);
  hips.add(spine);

  const abdomenGeo = new THREE.CapsuleGeometry(0.118, 0.18, 12, 22);
  const abdomenMesh = setShadow(new THREE.Mesh(abdomenGeo, mat));
  abdomenMesh.scale.set(1.06, 1.0, 0.84);
  abdomenMesh.position.set(0, 0.11, 0);
  spine.add(abdomenMesh);

  // Chest
  const chest = new THREE.Group();
  chest.position.set(0, 0.21, 0);
  spine.add(chest);

  const chestGeo = new THREE.CapsuleGeometry(0.145, 0.18, 12, 24);
  const chestMesh = setShadow(new THREE.Mesh(chestGeo, mat));
  chestMesh.scale.set(1.22, 1.0, 0.82);
  chestMesh.position.set(0, 0.12, 0);
  chest.add(chestMesh);

  // Upper shoulder bridge for clean silhouette
  const shoulderBar = setShadow(new THREE.Mesh(new THREE.CapsuleGeometry(0.078, 0.27, 8, 16), mat));
  shoulderBar.rotation.z = Math.PI * 0.5;
  shoulderBar.position.set(0, 0.22, 0);
  chest.add(shoulderBar);

  // Neck + Faceless oval head
  const neck = new THREE.Group();
  neck.position.set(0, 0.25, 0);
  chest.add(neck);

  const neckMesh = setShadow(new THREE.Mesh(new THREE.CylinderGeometry(0.052, 0.058, 0.11, 14), mat));
  neckMesh.position.set(0, 0.045, 0);
  neck.add(neckMesh);

  const head = new THREE.Group();
  head.position.set(0, 0.10, 0);
  neck.add(head);

  const headMesh = setShadow(new THREE.Mesh(new THREE.SphereGeometry(0.105, 18, 16), mat));
  headMesh.scale.set(0.86, 1.16, 0.95);
  headMesh.position.set(0, 0.11, 0.01);
  head.add(headMesh);

  // Head top local marker (~0.23m above head pivot)
  const headTop = new THREE.Object3D();
  headTop.position.set(0, 0.232, 0);
  head.add(headTop);

  // Torso centerline markers for arm-vs-torso clearance validation
  const torsoBot = new THREE.Object3D();
  torsoBot.position.set(0, -0.02, 0);
  hips.add(torsoBot);
  const torsoTop = new THREE.Object3D();
  torsoTop.position.set(0, 0.23, 0);
  chest.add(torsoTop);

  function buildArm(sideSign) {
    const shoulder = new THREE.Group();
    shoulder.position.set(sideSign * MANNEQUIN_DIMS.shoulderHalfW, 0.215, 0);
    chest.add(shoulder);

    const upperArm = makeLimbSegment(MANNEQUIN_DIMS.upperArmLen, 0.055, 0.046, mat);
    shoulder.add(upperArm);

    const elbow = new THREE.Group();
    elbow.position.set(0, -MANNEQUIN_DIMS.upperArmLen, 0);
    upperArm.add(elbow);

    const forearm = makeLimbSegment(MANNEQUIN_DIMS.forearmLen, 0.045, 0.036, mat);
    elbow.add(forearm);

    const wrist = new THREE.Group();
    wrist.position.set(0, -MANNEQUIN_DIMS.forearmLen, 0);
    forearm.add(wrist);

    // Rounded mitten hand firmly anchored at wrist joint (0,0,0) with zero gap
    const wristBall = setShadow(new THREE.Mesh(new THREE.SphereGeometry(0.039, 12, 10), mat));
    wrist.add(wristBall);

    const handGeo = new THREE.SphereGeometry(0.048, 14, 12);
    const handMesh = setShadow(new THREE.Mesh(handGeo, mat));
    handMesh.scale.set(0.70, 1.18, 0.92);
    handMesh.position.set(0, -0.036, 0.006);
    wrist.add(handMesh);

    const palmGrip = new THREE.Object3D();
    palmGrip.position.set(0, -MANNEQUIN_DIMS.handReach, 0.012);
    wrist.add(palmGrip);

    return { shoulder, upperArm, elbow, forearm, wrist, palmGrip };
  }

  function buildLeg(sideSign) {
    const hip = new THREE.Group();
    hip.position.set(sideSign * MANNEQUIN_DIMS.hipHalfW, -0.02, 0);
    hips.add(hip);

    const thigh = makeLimbSegment(MANNEQUIN_DIMS.thighLen, 0.074, 0.057, mat);
    hip.add(thigh);

    const knee = new THREE.Group();
    knee.position.set(0, -MANNEQUIN_DIMS.thighLen, 0);
    thigh.add(knee);

    const shin = makeLimbSegment(MANNEQUIN_DIMS.shinLen, 0.055, 0.041, mat);
    knee.add(shin);

    const ankle = new THREE.Group();
    ankle.position.set(0, -MANNEQUIN_DIMS.shinLen, 0);
    shin.add(ankle);

    // Smooth single-capsule boot foot with flat sole at y = -soleOffset (no protruding spheres)
    const footCap = setShadow(new THREE.Mesh(new THREE.CapsuleGeometry(0.042, 0.135, 8, 14), mat));
    footCap.rotation.x = Math.PI * 0.5;
    footCap.scale.set(1.04, 1.0, 0.78);
    footCap.position.set(0, -0.042, 0.052);
    ankle.add(footCap);

    const soleMarker = new THREE.Object3D();
    soleMarker.position.set(0, -MANNEQUIN_DIMS.soleOffset, 0.04);
    ankle.add(soleMarker);

    return { hip, thigh, knee, shin, ankle, soleMarker };
  }

  const armL = buildArm(-1);
  const armR = buildArm(1);
  const legL = buildLeg(-1);
  const legR = buildLeg(1);

  return {
    name,
    root,
    hips,
    spine,
    chest,
    neck,
    head,
    headTop,
    torsoBot,
    torsoTop,
    armL,
    armR,
    legL,
    legR,
    gripTargets: { L: null, R: null },
    plantedFeet: { L: false, R: false },
  };
}

/**
 * Analytical 2-bone IK solver using Law of Cosines.
 * Returns exact midJointPos (world) and clamped endPos (world).
 */
export function solveTwoBoneIK(rootWorld, targetWorld, poleWorld, L1, L2) {
  const dir = _vA.subVectors(targetWorld, rootWorld);
  let dist = dir.length();
  const minD = Math.abs(L1 - L2) + 0.004;
  const maxD = L1 + L2 - 0.002;
  if (dist < 1e-5) {
    dir.set(0, -1, 0.01).normalize();
    dist = minD;
  } else {
    dir.divideScalar(dist);
  }
  const clampedDist = THREE.MathUtils.clamp(dist, minD, maxD);
  const clampedEnd = rootWorld.clone().addScaledVector(dir, clampedDist);

  // Law of cosines for angle at root between target vector and first bone
  const cosAngle = THREE.MathUtils.clamp(
    (L1 * L1 + clampedDist * clampedDist - L2 * L2) / (2 * L1 * clampedDist),
    -1,
    1
  );
  const sinAngle = Math.sqrt(Math.max(0, 1 - cosAngle * cosAngle));

  // Build orthonormal bend plane using poleWorld
  const toPole = _vB.subVectors(poleWorld, rootWorld);
  const proj = toPole.dot(dir);
  const bendDir = _vC.copy(toPole).addScaledVector(dir, -proj);
  if (bendDir.lengthSq() < 1e-6) {
    bendDir.set(0, 0, 1);
  } else {
    bendDir.normalize();
  }

  const midJoint = rootWorld
    .clone()
    .addScaledVector(dir, cosAngle * L1)
    .addScaledVector(bendDir, sinAngle * L1);

  return { midJoint, endPos: clampedEnd };
}

/**
 * Aim a downward-pointing limb segment (-Y local) along a world direction.
 */
function orientChildAlongWorldDir(parentObj, childObj, worldDir) {
  parentObj.updateMatrixWorld(true);
  const parentQuat = new THREE.Quaternion();
  parentObj.getWorldQuaternion(parentQuat);
  const targetWorldQuat = new THREE.Quaternion().setFromUnitVectors(_downY, worldDir.clone().normalize());
  childObj.quaternion.copy(parentQuat.invert()).multiply(targetWorldQuat);
  childObj.updateMatrixWorld(true);
}

/**
 * Pose left or right arm via 2-bone IK so palmGrip lands precisely on gripWorld.
 */
export function poseArmIK(mannequin, side, gripWorld, poleWorldOffset = null) {
  const arm = side === 'L' ? mannequin.armL : mannequin.armR;
  const sideSign = side === 'L' ? -1 : 1;
  mannequin.root.updateMatrixWorld(true);

  const shoulderWorld = new THREE.Vector3();
  arm.shoulder.getWorldPosition(shoulderWorld);

  // Account for wrist-to-palmGrip offset (~handReach along forearm dir) by targeting wrist position
  const toGrip = _vD.subVectors(gripWorld, shoulderWorld);
  const distToGrip = toGrip.length();
  const wristTarget = gripWorld.clone();
  if (distToGrip > 0.05) {
    wristTarget.addScaledVector(toGrip.normalize(), -MANNEQUIN_DIMS.handReach * 0.85);
  }

  const chestQuat = new THREE.Quaternion();
  mannequin.chest.getWorldQuaternion(chestQuat);
  const defaultPole = new THREE.Vector3(sideSign * 0.25, -0.18, -0.35).applyQuaternion(chestQuat).add(shoulderWorld);
  const poleWorld = poleWorldOffset ? shoulderWorld.clone().add(poleWorldOffset) : defaultPole;

  const { midJoint, endPos } = solveTwoBoneIK(
    shoulderWorld,
    wristTarget,
    poleWorld,
    MANNEQUIN_DIMS.upperArmLen,
    MANNEQUIN_DIMS.forearmLen
  );

  const upperDir = midJoint.clone().sub(shoulderWorld).normalize();
  orientChildAlongWorldDir(arm.shoulder, arm.upperArm, upperDir);

  const lowerDir = endPos.clone().sub(midJoint).normalize();
  orientChildAlongWorldDir(arm.elbow, arm.forearm, lowerDir);

  // Align palm slightly toward gripWorld
  const handDir = gripWorld.clone().sub(endPos);
  if (handDir.lengthSq() > 1e-6) {
    orientChildAlongWorldDir(arm.forearm, arm.wrist, handDir.normalize());
  }
  mannequin.gripTargets[side] = gripWorld.clone();
}

/**
 * Relax arm naturally at side without intersecting torso.
 */
export function poseArmRelaxed(mannequin, side, pitch = 0.08, rollOut = 0.14, elbowFlex = 0.22) {
  const arm = side === 'L' ? mannequin.armL : mannequin.armR;
  const s = side === 'L' ? -1 : 1;
  arm.upperArm.rotation.set(-pitch, 0, s * rollOut);
  arm.elbow.rotation.set(0, 0, 0);
  arm.forearm.rotation.set(-elbowFlex, 0, -s * 0.04);
  arm.wrist.rotation.set(0, 0, 0);
  mannequin.gripTargets[side] = null;
}

/**
 * Pose left or right leg via 2-bone IK so foot sole sits on groundSoleWorld.
 */
export function poseLegIK(mannequin, side, groundSoleWorld, kneeForwardBias = 0.45, planted = true) {
  const leg = side === 'L' ? mannequin.legL : mannequin.legR;
  mannequin.root.updateMatrixWorld(true);

  const hipWorld = new THREE.Vector3();
  leg.hip.getWorldPosition(hipWorld);

  const ankleTarget = groundSoleWorld.clone();
  ankleTarget.y += MANNEQUIN_DIMS.soleOffset;

  const rootQuat = new THREE.Quaternion();
  mannequin.root.getWorldQuaternion(rootQuat);
  const forwardWorld = new THREE.Vector3(0, 0, 1).applyQuaternion(rootQuat);
  const poleWorld = hipWorld.clone().addScaledVector(forwardWorld, kneeForwardBias).add(new THREE.Vector3(0, -0.25, 0));

  const { midJoint, endPos } = solveTwoBoneIK(
    hipWorld,
    ankleTarget,
    poleWorld,
    MANNEQUIN_DIMS.thighLen,
    MANNEQUIN_DIMS.shinLen
  );

  const thighDir = midJoint.clone().sub(hipWorld).normalize();
  orientChildAlongWorldDir(leg.hip, leg.thigh, thighDir);

  const shinDir = endPos.clone().sub(midJoint).normalize();
  orientChildAlongWorldDir(leg.knee, leg.shin, shinDir);

  // Keep foot parallel to ground & facing root forward
  leg.shin.updateMatrixWorld(true);
  const shinQuat = new THREE.Quaternion();
  leg.shin.getWorldQuaternion(shinQuat);
  leg.ankle.quaternion.copy(shinQuat.invert()).multiply(rootQuat);
  leg.ankle.updateMatrixWorld(true);
  mannequin.plantedFeet[side] = planted;
}

/**
 * Deterministic zero-slip walk cycle: planted foot stays anchored at floor coordinates
 * while the pelvis glides forward over it, then smoothly swaps stance leg.
 */
export function applyWalkCycle(mannequin, t, {
  origin = new THREE.Vector3(0, 0, 0),
  yaw = 0,
  speed = 0.72,
  stepLen = 0.56,
  phaseOffset = 0,
  groundY = 0,
} = {}) {
  const dirZ = new THREE.Vector3(Math.sin(yaw), 0, Math.cos(yaw));
  const rightX = new THREE.Vector3(Math.cos(yaw), 0, -Math.sin(yaw));

  const dist = t * speed + phaseOffset * stepLen;
  const strideIdx = Math.floor(dist / stepLen);
  const u = (dist % stepLen) / stepLen; // 0..1 within one single step

  // L steps on even strides, R steps on odd strides (stance foot never moves during u in [0,1])
  const stanceSide = strideIdx % 2 === 0 ? 'R' : 'L';
  const swingSide = stanceSide === 'L' ? 'R' : 'L';

  const stanceZ = (strideIdx + 0.5) * stepLen;
  const swingZStart = (strideIdx - 0.5) * stepLen;
  const swingZEnd = (strideIdx + 1.5) * stepLen;
  const su = u * u * (3 - 2 * u);
  const swingZ = THREE.MathUtils.lerp(swingZStart, swingZEnd, su);
  const swingLift = Math.sin(Math.PI * u) * 0.09;

  // Pelvis tracks forward smoothly, staying lower than max leg length so IK always reaches ground cleanly
  const hipZ = dist;
  const bob = Math.sin(Math.PI * u) * 0.024;
  mannequin.root.position.copy(origin).addScaledVector(dirZ, hipZ);
  mannequin.root.rotation.set(0, yaw, 0);
  mannequin.hips.position.set(0, 0.87 + bob, 0);
  mannequin.hips.rotation.set(0.03, (stanceSide === 'L' ? 0.04 : -0.04) * Math.sin(Math.PI * u), 0);
  mannequin.spine.rotation.set(0.05, 0, 0);
  mannequin.chest.rotation.set(0.02, 0, 0);

  const lZ = stanceSide === 'L' ? stanceZ : swingZ;
  const lY = groundY + (stanceSide === 'L' ? 0 : swingLift);
  const rZ = stanceSide === 'R' ? stanceZ : swingZ;
  const rY = groundY + (stanceSide === 'R' ? 0 : swingLift);

  const footLWorld = origin.clone().addScaledVector(dirZ, lZ).addScaledVector(rightX, -MANNEQUIN_DIMS.hipHalfW);
  footLWorld.y = lY;
  const footRWorld = origin.clone().addScaledVector(dirZ, rZ).addScaledVector(rightX, MANNEQUIN_DIMS.hipHalfW);
  footRWorld.y = rY;

  poseLegIK(mannequin, 'L', footLWorld, 0.45, stanceSide === 'L');
  poseLegIK(mannequin, 'R', footRWorld, 0.45, stanceSide === 'R');

  // Natural counter-swing arms without intersecting torso
  const swingDir = stanceSide === 'L' ? 1 : -1;
  const armAng = Math.sin((u - 0.5) * Math.PI) * 0.24 * swingDir;
  mannequin.armL.upperArm.rotation.set(armAng, 0, -0.16);
  mannequin.armL.forearm.rotation.set(-0.26, 0, 0.03);
  mannequin.armR.upperArm.rotation.set(-armAng, 0, 0.16);
  mannequin.armR.forearm.rotation.set(-0.26, 0, -0.03);
  mannequin.gripTargets.L = null;
  mannequin.gripTargets.R = null;
}

function pointSegmentDistance(p, a, b) {
  const ab = _vA.subVectors(b, a);
  const ap = _vB.subVectors(p, a);
  const denom = Math.max(1e-6, ab.lengthSq());
  const t = THREE.MathUtils.clamp(ap.dot(ab) / denom, 0, 1);
  const closest = _vC.copy(a).addScaledVector(ab, t);
  return p.distanceTo(closest);
}

function segmentToSegmentDistance(a0, a1, b0, b1) {
  let best = Infinity;
  for (let i = 0; i <= 4; i++) {
    const p = _vD.lerpVectors(a0, a1, i / 4);
    best = Math.min(best, pointSegmentDistance(p, b0, b1));
  }
  return best;
}

/**
 * Programmatic verification required by Guia 06 Section 13.4:
 * measures hand-to-grip error, foot height relative to groundY,
 * head-to-ceiling clearance, and arm-to-torso clearance.
 */
export function validateMannequins(mannequins, { groundY = 0, ceilingY = 99 } = {}) {
  const report = {
    maxHandGripError: 0,
    minFootY: Infinity,
    maxPlantedFootY: -Infinity,
    minHeadCeilingClearance: Infinity,
    minArmTorsoClearance: Infinity,
    issues: [],
  };

  for (const m of mannequins) {
    if (!m.root.visible) continue;
    m.root.updateMatrixWorld(true);

    // 1. Hand grip distance
    for (const side of ['L', 'R']) {
      const target = m.gripTargets[side];
      if (target) {
        const palmWorld = new THREE.Vector3();
        (side === 'L' ? m.armL : m.armR).palmGrip.getWorldPosition(palmWorld);
        const err = palmWorld.distanceTo(target);
        report.maxHandGripError = Math.max(report.maxHandGripError, err);
        if (err > 0.025) {
          report.issues.push(`${m.name}.${side} hand grip error=${err.toFixed(3)}m`);
        }
      }
    }

    // 2. Foot sole heights
    for (const side of ['L', 'R']) {
      const leg = side === 'L' ? m.legL : m.legR;
      const soleWorld = new THREE.Vector3();
      leg.soleMarker.getWorldPosition(soleWorld);
      const relY = soleWorld.y - groundY;
      report.minFootY = Math.min(report.minFootY, relY);
      if (m.plantedFeet[side]) {
        report.maxPlantedFootY = Math.max(report.maxPlantedFootY, relY);
        if (Math.abs(relY) > 0.025) {
          report.issues.push(`${m.name}.${side} planted foot relY=${relY.toFixed(3)}m`);
        }
      }
      if (relY < -0.02) {
        report.issues.push(`${m.name}.${side} foot sinks below floor relY=${relY.toFixed(3)}m`);
      }
    }

    // 3. Head-to-ceiling clearance
    const headTopWorld = new THREE.Vector3();
    m.headTop.getWorldPosition(headTopWorld);
    const clearance = ceilingY - headTopWorld.y;
    report.minHeadCeilingClearance = Math.min(report.minHeadCeilingClearance, clearance);
    if (clearance < 0.05) {
      report.issues.push(`${m.name} head-ceiling clearance=${clearance.toFixed(3)}m`);
    }

    // 4. Arm axis vs torso centerline clearance
    const t0 = new THREE.Vector3();
    const t1 = new THREE.Vector3();
    m.torsoBot.getWorldPosition(t0);
    m.torsoTop.getWorldPosition(t1);
    for (const side of ['L', 'R']) {
      const arm = side === 'L' ? m.armL : m.armR;
      const shW = new THREE.Vector3();
      const elW = new THREE.Vector3();
      const wrW = new THREE.Vector3();
      arm.shoulder.getWorldPosition(shW);
      arm.elbow.getWorldPosition(elW);
      arm.wrist.getWorldPosition(wrW);
      const dUpper = segmentToSegmentDistance(shW, elW, t0, t1) - (0.145 + 0.048);
      const dLower = segmentToSegmentDistance(elW, wrW, t0, t1) - (0.13 + 0.038);
      const c = Math.min(dUpper, dLower);
      report.minArmTorsoClearance = Math.min(report.minArmTorsoClearance, c);
      if (c < -0.025) {
        report.issues.push(`${m.name}.${side} arm enters torso clearance=${c.toFixed(3)}m`);
      }
    }
  }

  if (report.minFootY === Infinity) report.minFootY = 0;
  if (report.maxPlantedFootY === -Infinity) report.maxPlantedFootY = 0;
  if (report.minHeadCeilingClearance === Infinity) report.minHeadCeilingClearance = 99;
  if (report.minArmTorsoClearance === Infinity) report.minArmTorsoClearance = 0.1;
  return report;
}
