// A cable is a bendy tube through eight points. The bending happens on the graphics card,
// so cables can move on every frame without rebuilding their shape.
import * as T from 'three';

export const POINTS = 8;

const HEAD = `#define CB_TURN 6.2831853
uniform vec3 uP[${POINTS}]; uniform float uR; uniform vec3 uRef; varying float vAlong;
vec3 cbSpline(float t, out vec3 d) {
  float s = clamp(t, 0.0, 1.0) * float(${POINTS - 1}); int i = int(min(floor(s), float(${POINTS - 2})));
  float u = s - float(i);
  vec3 b = uP[i], c = uP[i + 1];
  vec3 a = i > 0 ? uP[i - 1] : 2.0 * b - c;
  vec3 e = i < ${POINTS - 2} ? uP[i + 2] : 2.0 * c - b;
  d = 0.5 * ((c - a) + 2.0 * u * (2.0 * a - 5.0 * b + 4.0 * c - e) + 3.0 * u * u * (3.0 * b - a - 3.0 * c + e));
  return 0.5 * (2.0 * b + u * (c - a) + u * u * (2.0 * a - 5.0 * b + 4.0 * c - e) + u * u * u * (3.0 * b - a - 3.0 * c + e));
}
void cbFrame(out vec3 centre, out vec3 side) {
  vec3 d; centre = cbSpline(position.y, d); d = normalize(d + 1e-6);
  vec3 n = normalize(cross(d, uRef)), m = cross(n, d);
  float a = position.x * CB_TURN; side = cos(a) * n + sin(a) * m;
}`;

function bend(material, uniforms, pulse) {
  material.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, uniforms);
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', `#include <common>\n${HEAD}`)
      .replace('#include <beginnormal_vertex>', 'vec3 cbC, cbS; cbFrame(cbC, cbS); vec3 objectNormal = cbS;')
      .replace('#include <begin_vertex>', `${pulse ? '' : 'vec3 cbC, cbS; cbFrame(cbC, cbS);'} vAlong = position.y; vec3 transformed = cbC + cbS * uR;`);
    if (pulse) {
      sh.fragmentShader = sh.fragmentShader
        .replace('#include <common>', '#include <common>\nvarying float vAlong; uniform vec3 uGlow; uniform float uPulse, uPulseWidth, uBase;')
        .replace('#include <emissivemap_fragment>', `float far = abs(vAlong - uPulse) / uPulseWidth;
          totalEmissiveRadiance += uGlow * (exp(-far * far) * 3.0 + uBase);`);
    }
  };
  material.customProgramCacheKey = () => (pulse ? 'cable' : 'cable-shadow');
  return material;
}

/** The same curve as in the shader, for the camera and the plugs. */
export function along(p, t, out = new T.Vector3()) {
  const s = Math.min(1, Math.max(0, t)) * (POINTS - 1), i = Math.min(POINTS - 2, Math.floor(s)), u = s - i;
  const b = p[i], c = p[i + 1];
  const get = (k) => {
    const a = i > 0 ? p[i - 1][k] : 2 * b[k] - c[k], e = i < POINTS - 2 ? p[i + 2][k] : 2 * c[k] - b[k];
    return 0.5 * (2 * b[k] + u * (c[k] - a) + u * u * (2 * a - 5 * b[k] + 4 * c[k] - e) + u * u * u * (3 * b[k] - a - 3 * c[k] + e));
  };
  return out.set(get('x'), get('y'), get('z'));
}

export function createCable({ color, radius = 0.1, glow = new T.Color(1, 1, 1), ref = [1, 0, 0], segments = 96, shadow = true }) {
  // x: how far round the tube, y: how far along it.
  const g = new T.PlaneGeometry(1, 1, 16, segments).translate(0.5, 0.5, 0);
  const points = Array.from({ length: POINTS }, () => new T.Vector3());
  const uniforms = {
    uP: { value: points }, uR: { value: radius }, uRef: { value: new T.Vector3(...ref) },
    uGlow: { value: glow.clone() }, uPulse: { value: -1 }, uPulseWidth: { value: 0.05 }, uBase: { value: 0 },
  };
  const material = bend(new T.MeshPhysicalMaterial({ color, roughness: 0.42, clearcoat: 0.25, clearcoatRoughness: 0.5, side: T.DoubleSide }), uniforms, true);
  const mesh = new T.Mesh(g, material);
  mesh.frustumCulled = false;
  if (shadow) {
    mesh.castShadow = mesh.receiveShadow = true;
    mesh.customDepthMaterial = bend(new T.MeshDepthMaterial({ depthPacking: T.RGBADepthPacking, side: T.DoubleSide }), uniforms, false);
  }
  return { mesh, points, uniforms };
}

/** Hang a patch cable between two sockets that both face the viewer. */
export function drape(points, a, b, { out = 1.3, sag = 0.5, lean = 0 } = {}) {
  const midY = (a.y + b.y) / 2 - sag, z = Math.max(a.z, b.z) + out, midX = (a.x + b.x) / 2 + lean;
  points[0].copy(a);
  points[1].set(a.x, a.y - 0.02, a.z + 0.62);
  points[2].set(a.x + (midX - a.x) * 0.18, a.y - 0.26, a.z + out * 0.86);
  points[3].set(a.x + (midX - a.x) * 0.72, (a.y + midY) / 2 - 0.12, z + 0.08);
  points[4].set(b.x + (midX - b.x) * 0.72, (b.y + midY) / 2 - 0.12, z + 0.08);
  points[5].set(b.x + (midX - b.x) * 0.18, b.y - 0.26, b.z + out * 0.86);
  points[6].set(b.x, b.y - 0.02, b.z + 0.62);
  points[7].copy(b);
}
