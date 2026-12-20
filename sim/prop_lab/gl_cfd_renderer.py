"""Hardware-Accelerated Offscreen OpenGL 3.3+ 3D CFD Studio Renderer (PyOpenGL + GLFW).

Renders ParaView-grade true 3D CFD visualizations on the local NVIDIA GPU (TITAN RTX):
  - 24-bit hardware Z-buffer + 8x MSAA anti-aliasing (zero painter-sorting bugs!)
  - Smooth Phong studio lighting (key + fill + rim) modulated by exact OpenFOAM surface
    pressure `Cp` / `p` / velocity colormaps interpolated onto full-resolution CAD triangles
  - Semi-transparent glass cutaway pass (e.g., translucent Kort 19A shroud revealing the
    glowing propeller blades & swirling helical slipstream inside!)
  - 3D shaded cylindrical streamline tubes extruded from real OpenFOAM `streamLines` polylines
    and colored continuously by local velocity magnitude `|U|`
  - Optional 3D embedded flow-field slice planes
"""

from __future__ import annotations

import ctypes
import math
from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple

import glfw
import matplotlib
matplotlib.use("Agg")
import matplotlib.cm as cm
import matplotlib.colors as mcolors
import numpy as np
from OpenGL import GL
from PIL import Image


_VERT_SHADER = """
#version 330 core
layout(location = 0) in vec3 aPos;
layout(location = 1) in vec3 aNorm;
layout(location = 2) in vec4 aColor;

uniform mat4 uMVP;
uniform mat4 uModel;

out vec3 vNormal;
out vec3 vWorldPos;
out vec4 vColor;

void main() {
    vec4 wp = uModel * vec4(aPos, 1.0);
    vWorldPos = wp.xyz;
    vNormal = normalize(mat3(uModel) * aNorm);
    vColor = aColor;
    gl_Position = uMVP * wp;
}
"""

_FRAG_SHADER = """
#version 330 core
in vec3 vNormal;
in vec3 vWorldPos;
in vec4 vColor;

uniform vec3 uCamPos;
uniform vec3 uKeyDir;
uniform vec3 uFillDir;
uniform float uAmbient;
uniform float uSpecStrength;
uniform float uUnlit;

out vec4 FragColor;

void main() {
    if (uUnlit > 0.5) {
        FragColor = vColor;
        return;
    }
    vec3 N = normalize(vNormal);
    vec3 V = normalize(uCamPos - vWorldPos);
    // Double-sided shading so thin cutaway shells never go pitch-black
    if (dot(N, V) < 0.0) N = -N;

    vec3 L1 = normalize(uKeyDir);
    vec3 L2 = normalize(uFillDir);
    float diff1 = max(dot(N, L1), 0.0);
    float diff2 = max(dot(N, L2), 0.0) * 0.42;

    vec3 H1 = normalize(L1 + V);
    float spec = pow(max(dot(N, H1), 0.0), 42.0) * uSpecStrength;

    // Subtle cool studio rim light for crisp 3D silhouette separation against #121212 canvas
    float rim = pow(1.0 - max(dot(N, V), 0.0), 3.0) * 0.24;

    vec3 lit = vColor.rgb * (uAmbient + 0.68 * diff1 + diff2) + vec3(spec) + vec3(0.85, 0.90, 0.98) * rim;
    FragColor = vec4(clamp(lit, 0.0, 1.0), vColor.a);
}
"""


def _look_at(eye: np.ndarray, target: np.ndarray, up: np.ndarray) -> np.ndarray:
    f = target - eye
    f = f / max(np.linalg.norm(f), 1e-12)
    u = up / max(np.linalg.norm(up), 1e-12)
    s = np.cross(f, u)
    if np.linalg.norm(s) < 1e-8:
        u = np.array([0.0, 1.0, 0.0], dtype=np.float64)
        s = np.cross(f, u)
    s = s / np.linalg.norm(s)
    u = np.cross(s, f)
    M = np.eye(4, dtype=np.float32)
    M[0, :3] = s
    M[1, :3] = u
    M[2, :3] = -f
    M[0, 3] = -np.dot(s, eye)
    M[1, 3] = -np.dot(u, eye)
    M[2, 3] = np.dot(f, eye)
    return M


def _perspective(fov_deg: float, aspect: float, znear: float, zfar: float) -> np.ndarray:
    f = 1.0 / math.tan(math.radians(fov_deg) * 0.5)
    M = np.zeros((4, 4), dtype=np.float32)
    M[0, 0] = f / aspect
    M[1, 1] = f
    M[2, 2] = (zfar + znear) / (znear - zfar)
    M[2, 3] = (2.0 * zfar * znear) / (znear - zfar)
    M[3, 2] = -1.0
    return M


@dataclass
class RenderMesh:
    """Indexed or flat triangle mesh with per-vertex RGBA colors."""
    vertices: np.ndarray       # (N, 3) float32
    normals: np.ndarray        # (N, 3) float32
    colors: np.ndarray         # (N, 4) float32
    indices: np.ndarray        # (M*3,) uint32
    alpha: float = 1.0
    specular: float = 0.25
    unlit: bool = False


def build_colored_surface_mesh(
    verts: np.ndarray,
    faces: np.ndarray,
    scalar_per_vertex: Optional[np.ndarray] = None,
    *,
    cmap_name: str = "coolwarm",
    vmin: float = -1.0,
    vmax: float = 1.0,
    solid_rgba: Optional[Tuple[float, float, float, float]] = None,
    alpha: float = 1.0,
    specular: float = 0.25,
) -> RenderMesh:
    """Convert a triangle mesh + per-vertex scalar (or solid RGBA) into a smooth-normal RenderMesh."""
    v = np.asarray(verts, dtype=np.float32)
    f = np.asarray(faces, dtype=np.uint32)

    # Smooth area-weighted vertex normals
    v0 = v[f[:, 0]]
    v1 = v[f[:, 1]]
    v2 = v[f[:, 2]]
    fn = np.cross(v1 - v0, v2 - v0)
    vn = np.zeros_like(v)
    np.add.at(vn, f[:, 0], fn)
    np.add.at(vn, f[:, 1], fn)
    np.add.at(vn, f[:, 2], fn)
    nl = np.linalg.norm(vn, axis=1, keepdims=True)
    vn = np.where(nl > 1e-12, vn / np.maximum(nl, 1e-12), np.array([0.0, 0.0, 1.0], dtype=np.float32))

    if solid_rgba is not None:
        cols = np.tile(np.asarray(solid_rgba, dtype=np.float32), (len(v), 1))
        cols[:, 3] = alpha
    else:
        norm = mcolors.Normalize(vmin=vmin, vmax=vmax, clip=True)
        cmap = matplotlib.colormaps[cmap_name]
        s_val = np.asarray(scalar_per_vertex, dtype=np.float64)
        cols = cmap(norm(s_val)).astype(np.float32)
        cols[:, 3] = alpha

    return RenderMesh(
        vertices=v,
        normals=vn.astype(np.float32),
        colors=cols,
        indices=f.ravel().astype(np.uint32),
        alpha=alpha,
        specular=specular,
    )


def build_streamline_tubes(
    polylines: Sequence[Tuple[np.ndarray, np.ndarray]],
    *,
    radius: float,
    cmap_name: str = "turbo",
    vmin: float = 0.0,
    vmax: float = 5.0,
    n_sides: int = 7,
    alpha: float = 0.94,
    specular: float = 0.38,
) -> Optional[RenderMesh]:
    """Extrude a list of (pts [K,3], speed [K]) 3D polylines into smooth Phong-shaded 3D tubes."""
    norm = mcolors.Normalize(vmin=vmin, vmax=vmax, clip=True)
    cmap = matplotlib.colormaps[cmap_name]

    all_v: List[np.ndarray] = []
    all_n: List[np.ndarray] = []
    all_c: List[np.ndarray] = []
    all_idx: List[np.ndarray] = []
    v_offset = 0

    angles = np.linspace(0.0, 2.0 * math.pi, n_sides, endpoint=False)
    ca = np.cos(angles)
    sa = np.sin(angles)

    for pts_raw, spd_raw in polylines:
        pts = np.asarray(pts_raw, dtype=np.float64)
        spd = np.asarray(spd_raw, dtype=np.float64)
        if len(pts) < 2:
            continue
        # Remove consecutive duplicates
        d = np.linalg.norm(np.diff(pts, axis=0), axis=1)
        keep = np.concatenate(([True], d > 1e-6))
        pts = pts[keep]
        spd = spd[keep]
        if len(pts) < 2:
            continue

        # Tangents along polyline
        t_vec = np.zeros_like(pts)
        t_vec[1:-1] = pts[2:] - pts[:-2]
        t_vec[0] = pts[1] - pts[0]
        t_vec[-1] = pts[-1] - pts[-2]
        t_len = np.linalg.norm(t_vec, axis=1, keepdims=True)
        t_vec = t_vec / np.maximum(t_len, 1e-12)

        # Parallel-transport Frenet frame (zero twist flips!)
        n_pts = len(pts)
        n_frame = np.zeros_like(pts)
        b_frame = np.zeros_like(pts)
        ref = np.array([0.0, 0.0, 1.0]) if abs(t_vec[0, 2]) < 0.85 else np.array([0.0, 1.0, 0.0])
        n0 = np.cross(t_vec[0], ref)
        n0 /= max(np.linalg.norm(n0), 1e-12)
        n_frame[0] = n0
        b_frame[0] = np.cross(t_vec[0], n0)
        for i in range(1, n_pts):
            ni = n_frame[i - 1] - np.dot(n_frame[i - 1], t_vec[i]) * t_vec[i]
            nl = np.linalg.norm(ni)
            if nl < 1e-8:
                r2 = np.array([0.0, 0.0, 1.0]) if abs(t_vec[i, 2]) < 0.85 else np.array([0.0, 1.0, 0.0])
                ni = np.cross(t_vec[i], r2)
                nl = np.linalg.norm(ni)
            n_frame[i] = ni / max(nl, 1e-12)
            b_frame[i] = np.cross(t_vec[i], n_frame[i])

        # Ring vertices & outward radial normals: (n_pts, n_sides, 3)
        rad_dir = (
            n_frame[:, None, :] * ca[None, :, None]
            + b_frame[:, None, :] * sa[None, :, None]
        )
        ring_v = (pts[:, None, :] + radius * rad_dir).reshape(-1, 3).astype(np.float32)
        ring_n = rad_dir.reshape(-1, 3).astype(np.float32)

        rgba = cmap(norm(spd)).astype(np.float32)
        rgba[:, 3] = alpha
        ring_c = np.repeat(rgba[:, None, :], n_sides, axis=1).reshape(-1, 4)

        # Quads between consecutive rings -> 2 triangles each
        i_ring = np.arange(n_pts - 1, dtype=np.uint32)[:, None]
        j_side = np.arange(n_sides, dtype=np.uint32)[None, :]
        j_next = (j_side + 1) % n_sides
        i00 = v_offset + i_ring * n_sides + j_side
        i01 = v_offset + i_ring * n_sides + j_next
        i10 = v_offset + (i_ring + 1) * n_sides + j_side
        i11 = v_offset + (i_ring + 1) * n_sides + j_next
        tris = np.stack([i00, i10, i01, i01, i10, i11], axis=-1).reshape(-1)

        all_v.append(ring_v)
        all_n.append(ring_n)
        all_c.append(ring_c)
        all_idx.append(tris)
        v_offset += len(ring_v)

    if not all_v:
        return None
    return RenderMesh(
        vertices=np.vstack(all_v),
        normals=np.vstack(all_n),
        colors=np.vstack(all_c),
        indices=np.concatenate(all_idx),
        alpha=alpha,
        specular=specular,
    )


def _compile_program() -> int:
    def _compile(src: str, stype: int) -> int:
        sh = GL.glCreateShader(stype)
        GL.glShaderSource(sh, src)
        GL.glCompileShader(sh)
        if not GL.glGetShaderiv(sh, GL.GL_COMPILE_STATUS):
            raise RuntimeError(GL.glGetShaderInfoLog(sh).decode())
        return sh

    vs = _compile(_VERT_SHADER, GL.GL_VERTEX_SHADER)
    fs = _compile(_FRAG_SHADER, GL.GL_FRAGMENT_SHADER)
    prog = GL.glCreateProgram()
    GL.glAttachShader(prog, vs)
    GL.glAttachShader(prog, fs)
    GL.glLinkProgram(prog)
    if not GL.glGetProgramiv(prog, GL.GL_LINK_STATUS):
        raise RuntimeError(GL.glGetProgramInfoLog(prog).decode())
    GL.glDeleteShader(vs)
    GL.glDeleteShader(fs)
    return prog


def render_3d_scene_gl(
    meshes: Sequence[RenderMesh],
    *,
    eye: Sequence[float],
    target: Sequence[float],
    up: Sequence[float] = (0.0, 0.0, 1.0),
    width: int = 1600,
    height: int = 1000,
    fov_deg: float = 32.0,
    bg_rgb: Tuple[float, float, float] = (0.071, 0.071, 0.071),  # Exact #121212 dark engineering canvas!
    transparent_bg: bool = False,
    samples: int = 8,
) -> np.ndarray:
    """Render meshes via offscreen GPU OpenGL (MSAA FBO) and return uint8 RGB or straight-alpha RGBA."""
    if not glfw.init():
        raise RuntimeError("glfw.init() failed.")
    try:
        glfw.default_window_hints()
        glfw.window_hint(glfw.VISIBLE, glfw.FALSE)
        glfw.window_hint(glfw.CONTEXT_VERSION_MAJOR, 3)
        glfw.window_hint(glfw.CONTEXT_VERSION_MINOR, 3)
        glfw.window_hint(glfw.OPENGL_PROFILE, glfw.OPENGL_CORE_PROFILE)
        win = glfw.create_window(64, 64, "offscreen_cfd", None, None)
        if not win:
            raise RuntimeError("Failed to create offscreen GLFW OpenGL 3.3 context.")
        glfw.make_context_current(win)

        # Multisampled FBO + resolve FBO so resolution is never clamped by desktop screen size!
        max_samp = int(GL.glGetIntegerv(GL.GL_MAX_SAMPLES))
        ns = min(samples, max_samp)

        fbo_ms = GL.glGenFramebuffers(1)
        GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, fbo_ms)
        rbo_col = GL.glGenRenderbuffers(1)
        GL.glBindRenderbuffer(GL.GL_RENDERBUFFER, rbo_col)
        GL.glRenderbufferStorageMultisample(GL.GL_RENDERBUFFER, ns, GL.GL_RGBA8, width, height)
        GL.glFramebufferRenderbuffer(GL.GL_FRAMEBUFFER, GL.GL_COLOR_ATTACHMENT0, GL.GL_RENDERBUFFER, rbo_col)

        rbo_dep = GL.glGenRenderbuffers(1)
        GL.glBindRenderbuffer(GL.GL_RENDERBUFFER, rbo_dep)
        GL.glRenderbufferStorageMultisample(GL.GL_RENDERBUFFER, ns, GL.GL_DEPTH_COMPONENT24, width, height)
        GL.glFramebufferRenderbuffer(GL.GL_FRAMEBUFFER, GL.GL_DEPTH_ATTACHMENT, GL.GL_RENDERBUFFER, rbo_dep)

        fbo_res = GL.glGenFramebuffers(1)
        GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, fbo_res)
        rbo_res = GL.glGenRenderbuffers(1)
        GL.glBindRenderbuffer(GL.GL_RENDERBUFFER, rbo_res)
        GL.glRenderbufferStorage(GL.GL_RENDERBUFFER, GL.GL_RGBA8, width, height)
        GL.glFramebufferRenderbuffer(GL.GL_FRAMEBUFFER, GL.GL_COLOR_ATTACHMENT0, GL.GL_RENDERBUFFER, rbo_res)

        GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, fbo_ms)
        GL.glViewport(0, 0, width, height)
        GL.glEnable(GL.GL_MULTISAMPLE)
        GL.glEnable(GL.GL_DEPTH_TEST)
        GL.glEnable(GL.GL_BLEND)
        if transparent_bg:
            GL.glBlendFuncSeparate(GL.GL_SRC_ALPHA, GL.GL_ONE_MINUS_SRC_ALPHA, GL.GL_ONE, GL.GL_ONE_MINUS_SRC_ALPHA)
            GL.glClearColor(0.0, 0.0, 0.0, 0.0)
        else:
            GL.glBlendFunc(GL.GL_SRC_ALPHA, GL.GL_ONE_MINUS_SRC_ALPHA)
            GL.glClearColor(bg_rgb[0], bg_rgb[1], bg_rgb[2], 1.0)
        GL.glClear(GL.GL_COLOR_BUFFER_BIT | GL.GL_DEPTH_BUFFER_BIT)

        prog = _compile_program()
        GL.glUseProgram(prog)

        eye_a = np.asarray(eye, dtype=np.float64)
        tgt_a = np.asarray(target, dtype=np.float64)
        up_a = np.asarray(up, dtype=np.float64)
        dist = max(float(np.linalg.norm(eye_a - tgt_a)), 1e-4)

        V = _look_at(eye_a, tgt_a, up_a)
        P = _perspective(fov_deg, float(width) / float(height), dist * 0.02, dist * 25.0)
        M = np.eye(4, dtype=np.float32)
        MVP = P @ V @ M

        # Key light slightly above & right of camera; soft fill opposite
        cam_fwd = (tgt_a - eye_a) / dist
        cam_right = np.cross(cam_fwd, up_a)
        cam_right /= max(np.linalg.norm(cam_right), 1e-12)
        cam_up = np.cross(cam_right, cam_fwd)
        key_dir = (-cam_fwd + 0.55 * cam_right + 0.72 * cam_up)
        key_dir /= np.linalg.norm(key_dir)
        fill_dir = (-cam_fwd - 0.75 * cam_right - 0.25 * cam_up)
        fill_dir /= np.linalg.norm(fill_dir)

        GL.glUniformMatrix4fv(GL.glGetUniformLocation(prog, "uMVP"), 1, GL.GL_TRUE, MVP)
        GL.glUniformMatrix4fv(GL.glGetUniformLocation(prog, "uModel"), 1, GL.GL_TRUE, M)
        GL.glUniform3f(GL.glGetUniformLocation(prog, "uCamPos"), *eye_a.astype(np.float32))
        GL.glUniform3f(GL.glGetUniformLocation(prog, "uKeyDir"), *key_dir.astype(np.float32))
        GL.glUniform3f(GL.glGetUniformLocation(prog, "uFillDir"), *fill_dir.astype(np.float32))
        GL.glUniform1f(GL.glGetUniformLocation(prog, "uAmbient"), 0.28)
        loc_spec = GL.glGetUniformLocation(prog, "uSpecStrength")
        loc_unlit = GL.glGetUniformLocation(prog, "uUnlit")

        # Render opaque meshes first (depth write ON), then translucent meshes (depth write OFF)
        opaque = [m for m in meshes if m is not None and m.alpha >= 0.99]
        transp = [m for m in meshes if m is not None and m.alpha < 0.99]

        def _draw_list(mlist: List[RenderMesh], depth_write: bool):
            GL.glDepthMask(GL.GL_TRUE if depth_write else GL.GL_FALSE)
            for m in mlist:
                if len(m.indices) == 0:
                    continue
                inter = np.hstack([m.vertices, m.normals, m.colors]).astype(np.float32)
                vao = GL.glGenVertexArrays(1)
                vbo = GL.glGenBuffers(1)
                ebo = GL.glGenBuffers(1)
                GL.glBindVertexArray(vao)
                GL.glBindBuffer(GL.GL_ARRAY_BUFFER, vbo)
                GL.glBufferData(GL.GL_ARRAY_BUFFER, inter.nbytes, inter, GL.GL_STATIC_DRAW)
                GL.glBindBuffer(GL.GL_ELEMENT_ARRAY_BUFFER, ebo)
                GL.glBufferData(GL.GL_ELEMENT_ARRAY_BUFFER, m.indices.nbytes, m.indices, GL.GL_STATIC_DRAW)
                stride = 10 * 4
                GL.glEnableVertexAttribArray(0)
                GL.glVertexAttribPointer(0, 3, GL.GL_FLOAT, GL.GL_FALSE, stride, ctypes.c_void_p(0))
                GL.glEnableVertexAttribArray(1)
                GL.glVertexAttribPointer(1, 3, GL.GL_FLOAT, GL.GL_FALSE, stride, ctypes.c_void_p(3 * 4))
                GL.glEnableVertexAttribArray(2)
                GL.glVertexAttribPointer(2, 4, GL.GL_FLOAT, GL.GL_FALSE, stride, ctypes.c_void_p(6 * 4))
                GL.glUniform1f(loc_spec, float(m.specular))
                GL.glUniform1f(loc_unlit, 1.0 if m.unlit else 0.0)
                GL.glDrawElements(GL.GL_TRIANGLES, len(m.indices), GL.GL_UNSIGNED_INT, None)
                GL.glDeleteBuffers(2, [vbo, ebo])
                GL.glDeleteVertexArrays(1, [vao])

        _draw_list(opaque, depth_write=True)
        _draw_list(transp, depth_write=False)
        GL.glDepthMask(GL.GL_TRUE)

        # Resolve MSAA -> single-sampled FBO and read pixels
        GL.glBindFramebuffer(GL.GL_READ_FRAMEBUFFER, fbo_ms)
        GL.glBindFramebuffer(GL.GL_DRAW_FRAMEBUFFER, fbo_res)
        GL.glBlitFramebuffer(0, 0, width, height, 0, 0, width, height, GL.GL_COLOR_BUFFER_BIT, GL.GL_NEAREST)
        GL.glBindFramebuffer(GL.GL_READ_FRAMEBUFFER, fbo_res)
        GL.glPixelStorei(GL.GL_PACK_ALIGNMENT, 1)
        if transparent_bg:
            raw = GL.glReadPixels(0, 0, width, height, GL.GL_RGBA, GL.GL_UNSIGNED_BYTE)
            img = np.frombuffer(raw, dtype=np.uint8).reshape(height, width, 4)[::-1].copy()
            # Un-premultiply FBO RGBA (cleared to 0,0,0,0) into crisp straight-alpha RGBA for PNG output
            a = img[..., 3:4].astype(np.float32) / 255.0
            part = (img[..., 3] > 0) & (img[..., 3] < 255)
            if np.any(part):
                rgb_f = img[..., :3].astype(np.float32)
                rgb_f[part] = np.clip(np.round(rgb_f[part] / np.maximum(a[part], 1e-4)), 0.0, 255.0)
                img[..., :3] = rgb_f.astype(np.uint8)
        else:
            raw = GL.glReadPixels(0, 0, width, height, GL.GL_RGB, GL.GL_UNSIGNED_BYTE)
            img = np.frombuffer(raw, dtype=np.uint8).reshape(height, width, 3)[::-1].copy()

        GL.glDeleteProgram(prog)
        GL.glDeleteRenderbuffers(3, [rbo_col, rbo_dep, rbo_res])
        GL.glDeleteFramebuffers(2, [fbo_ms, fbo_res])
        glfw.destroy_window(win)
        return img
    finally:
        glfw.terminate()
