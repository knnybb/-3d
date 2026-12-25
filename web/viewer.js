// Unified Office 3DGS Interactive WebGL2 Viewer (based on antimatter15/splat)
// World Z-up (X:0..7.2 East, Y:0..17.8 North, Z:0..3.6 Up) mapped to OpenCV:
//   x_cv = X - 3.6, y_cv = -(Z - 1.5), z_cv = Y - 9.0

function worldToCv(p) {
    return [p[0] - 3.6, -(p[2] - 1.5), p[1] - 9.0];
}

function norm3(v) {
    const l = Math.hypot(v[0], v[1], v[2]) || 1;
    return [v[0] / l, v[1] / l, v[2] / l];
}
function sub3(a, b) { return [a[0] - b[0], a[1] - b[1], a[2] - b[2]]; }
function dot3(a, b) { return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]; }
function cross3(a, b) {
    return [
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    ];
}

function lookAtViewMatrixWorld(eyeW, targetW) {
    const eye = worldToCv(eyeW);
    const tgt = worldToCv(targetW);
    const fwd = norm3(sub3(tgt, eye));
    const upCv = [0, -1, 0];
    let right = cross3(fwd, upCv);
    if (Math.hypot(right[0], right[1], right[2]) < 1e-5) right = [1, 0, 0];
    else right = norm3(right);
    const down = norm3(cross3(fwd, right));
    return [
        right[0], down[0], fwd[0], 0,
        right[1], down[1], fwd[1], 0,
        right[2], down[2], fwd[2], 0,
        -dot3(right, eye), -dot3(down, eye), -dot3(fwd, eye), 1,
    ];
}

const PRESETS = [
    { id: "roomB",    label: "1 · Room B 主题墙", eye: [1.2, 16.4, 1.55], target: [5.5, 13.0, 1.35] },
    { id: "roomB_tv", label: "2 · Room B 电视门厅", eye: [5.8, 15.8, 1.55], target: [0.8, 13.2, 1.35] },
    { id: "corridor", label: "3 · 走廊贯通视角",   eye: [1.3, 12.2, 1.50], target: [1.2,  4.5, 1.35] },
    { id: "meeting",  label: "4 · 玻璃会议室",     eye: [2.55, 10.2, 1.35], target: [6.5, 10.1, 1.25] },
    { id: "roomA",    label: "5 · Room A 白桌书架", eye: [1.6,  7.6, 1.55], target: [4.5,  2.0, 1.30] },
    { id: "dollhouse",label: "6 · 3/4 全景模型",   eye: [-7.5,  2.5, 9.50], target: [3.6,  9.5, 1.20] },
];

const TOUR_WAYPOINTS = [
    { t: 0.00, eye: [1.20, 16.10, 1.55], target: [6.50, 14.40, 1.35] }, // 00:00 Room B East window + mural
    { t: 0.13, eye: [1.45, 14.20, 1.52], target: [3.20, 11.20, 1.40] }, // 00:02 Pan past mural -> corridor
    { t: 0.25, eye: [1.30, 12.40, 1.50], target: [1.25,  6.50, 1.40] }, // 00:04 Down corridor past AC & counter
    { t: 0.41, eye: [1.35, 10.30, 1.48], target: [1.40,  7.00, 1.38] }, // 00:06 Approach glass doors
    { t: 0.53, eye: [2.10, 10.20, 1.42], target: [6.50, 10.15, 1.28] }, // 00:08 Push into Glass Meeting Room
    { t: 0.67, eye: [2.65, 10.20, 1.38], target: [6.60, 10.15, 1.25] }, // 00:11 Inside Meeting Room
    { t: 0.79, eye: [1.45,  9.40, 1.50], target: [1.35,  4.20, 1.38] }, // 00:13 Turn South -> Room A archway
    { t: 0.90, eye: [1.55,  7.40, 1.55], target: [2.20,  2.20, 1.35] }, // 00:14 Enter Room A past brown door
    { t: 1.00, eye: [2.10,  6.50, 1.55], target: [6.40,  4.60, 1.32] }, // 00:16 Pan East -> Screen + Window
];

function sampleTour(u) {
    const t = Math.max(0, Math.min(1, u));
    let i = 0;
    while (i < TOUR_WAYPOINTS.length - 2 && t > TOUR_WAYPOINTS[i + 1].t) i++;
    const a = TOUR_WAYPOINTS[i], b = TOUR_WAYPOINTS[i + 1];
    const s = (t - a.t) / Math.max(1e-5, b.t - a.t);
    const e = s * s * (3 - 2 * s);
    const lerp3 = (p, q) => [p[0] + (q[0] - p[0]) * e, p[1] + (q[1] - p[1]) * e, p[2] + (q[2] - p[2]) * e];
    return lookAtViewMatrixWorld(lerp3(a.eye, b.eye), lerp3(a.target, b.target));
}

function getProjectionMatrix(fx, fy, width, height) {
    const znear = 0.15, zfar = 120;
    return [
        (2 * fx) / width, 0, 0, 0,
        0, -(2 * fy) / height, 0, 0,
        0, 0, zfar / (zfar - znear), 1,
        0, 0, -(zfar * znear) / (zfar - znear), 0,
    ];
}

function multiply4(a, b) {
    return [
        b[0]*a[0]+b[1]*a[4]+b[2]*a[8]+b[3]*a[12], b[0]*a[1]+b[1]*a[5]+b[2]*a[9]+b[3]*a[13],
        b[0]*a[2]+b[1]*a[6]+b[2]*a[10]+b[3]*a[14], b[0]*a[3]+b[1]*a[7]+b[2]*a[11]+b[3]*a[15],
        b[4]*a[0]+b[5]*a[4]+b[6]*a[8]+b[7]*a[12], b[4]*a[1]+b[5]*a[5]+b[6]*a[9]+b[7]*a[13],
        b[4]*a[2]+b[5]*a[6]+b[6]*a[10]+b[7]*a[14], b[4]*a[3]+b[5]*a[7]+b[6]*a[11]+b[7]*a[15],
        b[8]*a[0]+b[9]*a[4]+b[10]*a[8]+b[11]*a[12], b[8]*a[1]+b[9]*a[5]+b[10]*a[9]+b[11]*a[13],
        b[8]*a[2]+b[9]*a[6]+b[10]*a[10]+b[11]*a[14], b[8]*a[3]+b[9]*a[7]+b[10]*a[11]+b[11]*a[15],
        b[12]*a[0]+b[13]*a[4]+b[14]*a[8]+b[15]*a[12], b[12]*a[1]+b[13]*a[5]+b[14]*a[9]+b[15]*a[13],
        b[12]*a[2]+b[13]*a[6]+b[14]*a[10]+b[15]*a[14], b[12]*a[3]+b[13]*a[7]+b[14]*a[11]+b[15]*a[15],
    ];
}

function invert4(a) {
    let b00=a[0]*a[5]-a[1]*a[4], b01=a[0]*a[6]-a[2]*a[4], b02=a[0]*a[7]-a[3]*a[4],
        b03=a[1]*a[6]-a[2]*a[5], b04=a[1]*a[7]-a[3]*a[5], b05=a[2]*a[7]-a[3]*a[6],
        b06=a[8]*a[13]-a[9]*a[12], b07=a[8]*a[14]-a[10]*a[12], b08=a[8]*a[15]-a[11]*a[12],
        b09=a[9]*a[14]-a[10]*a[13], b10=a[9]*a[15]-a[11]*a[13], b11=a[10]*a[15]-a[11]*a[14];
    let det = b00*b11 - b01*b10 + b02*b09 + b03*b08 - b04*b07 + b05*b06;
    if (!det) return null;
    return [
        (a[5]*b11-a[6]*b10+a[7]*b09)/det, (a[2]*b10-a[1]*b11-a[3]*b09)/det,
        (a[13]*b05-a[14]*b04+a[15]*b03)/det, (a[10]*b04-a[9]*b05-a[11]*b03)/det,
        (a[6]*b08-a[4]*b11-a[7]*b07)/det, (a[0]*b11-a[2]*b08+a[3]*b07)/det,
        (a[14]*b02-a[12]*b05-a[15]*b01)/det, (a[8]*b05-a[10]*b02+a[11]*b01)/det,
        (a[4]*b10-a[5]*b08+a[7]*b06)/det, (a[1]*b08-a[0]*b10-a[3]*b06)/det,
        (a[12]*b04-a[13]*b02+a[15]*b00)/det, (a[9]*b02-a[8]*b04-a[11]*b00)/det,
        (a[5]*b07-a[4]*b09-a[6]*b06)/det, (a[0]*b09-a[1]*b07+a[2]*b06)/det,
        (a[13]*b01-a[12]*b03-a[14]*b00)/det, (a[8]*b03-a[9]*b01+a[10]*b00)/det,
    ];
}

function rotate4(a, rad, x, y, z) {
    let len = Math.hypot(x, y, z); x/=len; y/=len; z/=len;
    let s=Math.sin(rad), c=Math.cos(rad), t=1-c;
    let b00=x*x*t+c, b01=y*x*t+z*s, b02=z*x*t-y*s,
        b10=x*y*t-z*s, b11=y*y*t+c, b12=z*y*t+x*s,
        b20=x*z*t+y*s, b21=y*z*t-x*s, b22=z*z*t+c;
    return [
        a[0]*b00+a[4]*b01+a[8]*b02, a[1]*b00+a[5]*b01+a[9]*b02, a[2]*b00+a[6]*b01+a[10]*b02, a[3]*b00+a[7]*b01+a[11]*b02,
        a[0]*b10+a[4]*b11+a[8]*b12, a[1]*b10+a[5]*b11+a[9]*b12, a[2]*b10+a[6]*b11+a[10]*b12, a[3]*b10+a[7]*b11+a[11]*b12,
        a[0]*b20+a[4]*b21+a[8]*b22, a[1]*b20+a[5]*b21+a[9]*b22, a[2]*b20+a[6]*b21+a[10]*b22, a[3]*b20+a[7]*b21+a[11]*b22,
        ...a.slice(12, 16),
    ];
}

function translate4(a, x, y, z) {
    return [
        ...a.slice(0, 12),
        a[0]*x+a[4]*y+a[8]*z+a[12], a[1]*x+a[5]*y+a[9]*z+a[13],
        a[2]*x+a[6]*y+a[10]*z+a[14], a[3]*x+a[7]*y+a[11]*z+a[15],
    ];
}

function createWorker(self) {
    let buffer, vertexCount = 0, viewProj, lastProj = [], depthIndex = new Uint32Array(), lastVertexCount = 0;
    const _fv = new Float32Array(1), _iv = new Int32Array(_fv.buffer);
    function floatToHalf(f) {
        _fv[0] = f; const bits = _iv[0];
        const sign = (bits >> 31) & 1, exp = (bits >> 23) & 0xff; let frac = bits & 0x7fffff, ne;
        if (exp === 0) ne = 0;
        else if (exp < 113) { ne = 0; frac |= 0x800000; frac >>= (113 - exp); if (frac & 0x1000000) { ne = 1; frac = 0; } }
        else if (exp < 142) ne = exp - 112;
        else { ne = 31; frac = 0; }
        return (sign << 15) | (ne << 10) | (frac >> 13);
    }
    const packHalf2x16 = (x, y) => (floatToHalf(x) | (floatToHalf(y) << 16)) >>> 0;

    function generateTexture() {
        if (!buffer) return;
        const fb = new Float32Array(buffer), ub = new Uint8Array(buffer);
        const tw = 2048, th = Math.ceil((2 * vertexCount) / tw);
        const td = new Uint32Array(tw * th * 4), tc = new Uint8Array(td.buffer), tf = new Float32Array(td.buffer);
        for (let i = 0; i < vertexCount; i++) {
            tf[8*i] = fb[8*i]; tf[8*i+1] = fb[8*i+1]; tf[8*i+2] = fb[8*i+2];
            tc[4*(8*i+7)] = ub[32*i+24]; tc[4*(8*i+7)+1] = ub[32*i+25];
            tc[4*(8*i+7)+2] = ub[32*i+26]; tc[4*(8*i+7)+3] = ub[32*i+27];
            const s0 = fb[8*i+3], s1 = fb[8*i+4], s2 = fb[8*i+5];
            const r0 = (ub[32*i+28]-128)/128, r1 = (ub[32*i+29]-128)/128, r2 = (ub[32*i+30]-128)/128, r3 = (ub[32*i+31]-128)/128;
            const M0=(1-2*(r2*r2+r3*r3))*s0, M1=(2*(r1*r2+r0*r3))*s0, M2=(2*(r1*r3-r0*r2))*s0;
            const M3=(2*(r1*r2-r0*r3))*s1, M4=(1-2*(r1*r1+r3*r3))*s1, M5=(2*(r2*r3+r0*r1))*s1;
            const M6=(2*(r1*r3+r0*r2))*s2, M7=(2*(r2*r3-r0*r1))*s2, M8=(1-2*(r1*r1+r2*r2))*s2;
            const g0=M0*M0+M3*M3+M6*M6, g1=M0*M1+M3*M4+M6*M7, g2=M0*M2+M3*M5+M6*M8;
            const g3=M1*M1+M4*M4+M7*M7, g4=M1*M2+M4*M5+M7*M8, g5=M2*M2+M5*M5+M8*M8;
            td[8*i+4] = packHalf2x16(4*g0, 4*g1);
            td[8*i+5] = packHalf2x16(4*g2, 4*g3);
            td[8*i+6] = packHalf2x16(4*g4, 4*g5);
        }
        self.postMessage({ texdata: td, texwidth: tw, texheight: th }, [td.buffer]);
    }

    function runSort(vp) {
        if (!buffer || !vp) return;
        const fb = new Float32Array(buffer);
        if (lastVertexCount === vertexCount) {
            const dot = lastProj[2]*vp[2] + lastProj[6]*vp[6] + lastProj[10]*vp[10];
            if (Math.abs(dot - 1) < 0.008) return;
        } else {
            generateTexture();
            lastVertexCount = vertexCount;
        }
        let maxD = -Infinity, minD = Infinity;
        const sz = new Int32Array(vertexCount);
        for (let i = 0; i < vertexCount; i++) {
            const d = ((vp[2]*fb[8*i] + vp[6]*fb[8*i+1] + vp[10]*fb[8*i+2]) * 4096) | 0;
            sz[i] = d;
            if (d > maxD) maxD = d;
            if (d < minD) minD = d;
        }
        const inv = 65535 / Math.max(1, maxD - minD);
        const c0 = new Uint32Array(65536);
        for (let i = 0; i < vertexCount; i++) { sz[i] = ((sz[i] - minD) * inv) | 0; c0[sz[i]]++; }
        const s0 = new Uint32Array(65536);
        for (let i = 1; i < 65536; i++) s0[i] = s0[i-1] + c0[i-1];
        depthIndex = new Uint32Array(vertexCount);
        for (let i = 0; i < vertexCount; i++) depthIndex[s0[sz[i]]++] = i;
        lastProj = vp;
        self.postMessage({ depthIndex, viewProj: vp, vertexCount }, [depthIndex.buffer]);
    }

    let running = false;
    const throttledSort = () => {
        if (!running) {
            running = true;
            const lv = viewProj;
            runSort(lv);
            setTimeout(() => { running = false; if (lv !== viewProj) throttledSort(); }, 0);
        }
    };
    self.onmessage = (e) => {
        if (e.data.buffer) { buffer = e.data.buffer; vertexCount = e.data.vertexCount; }
        else if (e.data.view) { viewProj = e.data.view; throttledSort(); }
    };
}

const VS = `#version 300 es
precision highp float;
precision highp int;
uniform highp usampler2D u_texture;
uniform mat4 projection, view;
uniform vec2 focal, viewport;
in vec2 position;
in int index;
out vec4 vColor;
out vec2 vPosition;
void main () {
    uvec4 cen = texelFetch(u_texture, ivec2((uint(index) & 0x3ffu) << 1, uint(index) >> 10), 0);
    vec4 cam = view * vec4(uintBitsToFloat(cen.xyz), 1);
    vec4 pos2d = projection * cam;
    float clip = 1.2 * pos2d.w;
    if (pos2d.z < -clip || pos2d.x < -clip || pos2d.x > clip || pos2d.y < -clip || pos2d.y > clip) {
        gl_Position = vec4(0.0, 0.0, 2.0, 1.0); return;
    }
    uvec4 cov = texelFetch(u_texture, ivec2(((uint(index) & 0x3ffu) << 1) | 1u, uint(index) >> 10), 0);
    vec2 u1 = unpackHalf2x16(cov.x), u2 = unpackHalf2x16(cov.y), u3 = unpackHalf2x16(cov.z);
    mat3 Vrk = mat3(u1.x, u1.y, u2.x, u1.y, u2.y, u3.x, u2.x, u3.x, u3.y);
    mat3 J = mat3(focal.x/cam.z, 0., -(focal.x*cam.x)/(cam.z*cam.z), 0., -focal.y/cam.z, (focal.y*cam.y)/(cam.z*cam.z), 0., 0., 0.);
    mat3 T = transpose(mat3(view)) * J;
    mat3 cov2d = transpose(T) * Vrk * T;
    float mid = (cov2d[0][0] + cov2d[1][1]) / 2.0;
    float radius = length(vec2((cov2d[0][0] - cov2d[1][1]) / 2.0, cov2d[0][1]));
    float l1 = mid + radius, l2 = mid - radius;
    if (l2 < 0.0) return;
    vec2 dv = normalize(vec2(cov2d[0][1], l1 - cov2d[0][0]));
    vec2 maj = min(sqrt(2.0 * l1), 1024.0) * dv;
    vec2 minA = min(sqrt(2.0 * l2), 1024.0) * vec2(dv.y, -dv.x);
    vColor = clamp(pos2d.z/pos2d.w+1.0, 0.0, 1.0) * vec4((cov.w)&0xffu, (cov.w>>8)&0xffu, (cov.w>>16)&0xffu, (cov.w>>24)&0xffu) / 255.0;
    vPosition = position;
    vec2 vc = vec2(pos2d) / pos2d.w;
    gl_Position = vec4(vc + position.x * maj / viewport + position.y * minA / viewport, 0.0, 1.0);
}`;

const FS = `#version 300 es
precision highp float;
in vec4 vColor;
in vec2 vPosition;
out vec4 fragColor;
void main () {
    float A = -dot(vPosition, vPosition);
    if (A < -4.0) discard;
    float B = exp(A) * vColor.a;
    fragColor = vec4(B * vColor.rgb, B);
}`;

async function main() {
    let viewMatrix = lookAtViewMatrixWorld(PRESETS[0].eye, PRESETS[0].target);
    let autoTour = false;
    let tourStart = 0;

    const canvas = document.getElementById("canvas");
    const gl = canvas.getContext("webgl2", { antialias: false });
    const compile = (type, src) => {
        const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s);
        if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) console.error(gl.getShaderInfoLog(s));
        return s;
    };
    const prog = gl.createProgram();
    gl.attachShader(prog, compile(gl.VERTEX_SHADER, VS));
    gl.attachShader(prog, compile(gl.FRAGMENT_SHADER, FS));
    gl.linkProgram(prog); gl.useProgram(prog);
    gl.disable(gl.DEPTH_TEST);
    gl.enable(gl.BLEND);
    gl.blendFuncSeparate(gl.ONE_MINUS_DST_ALPHA, gl.ONE, gl.ONE_MINUS_DST_ALPHA, gl.ONE);
    gl.blendEquationSeparate(gl.FUNC_ADD, gl.FUNC_ADD);

    const u_proj = gl.getUniformLocation(prog, "projection");
    const u_vp = gl.getUniformLocation(prog, "viewport");
    const u_focal = gl.getUniformLocation(prog, "focal");
    const u_view = gl.getUniformLocation(prog, "view");

    const vb = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, vb);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-2,-2, 2,-2, 2,2, -2,2]), gl.STATIC_DRAW);
    const a_pos = gl.getAttribLocation(prog, "position");
    gl.enableVertexAttribArray(a_pos);
    gl.vertexAttribPointer(a_pos, 2, gl.FLOAT, false, 0, 0);

    const tex = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, tex);
    gl.uniform1i(gl.getUniformLocation(prog, "u_texture"), 0);

    const ib = gl.createBuffer();
    const a_idx = gl.getAttribLocation(prog, "index");
    gl.enableVertexAttribArray(a_idx);
    gl.bindBuffer(gl.ARRAY_BUFFER, ib);
    gl.vertexAttribIPointer(a_idx, 1, gl.INT, false, 0, 0);
    gl.vertexAttribDivisor(a_idx, 1);

    let projectionMatrix;
    const resize = () => {
        const fovX = 88 * Math.PI / 180;
        const fx = (innerWidth * 0.5) / Math.tan(fovX * 0.5);
        const fy = fx;
        gl.uniform2fv(u_focal, new Float32Array([fx, fy]));
        projectionMatrix = getProjectionMatrix(fx, fy, innerWidth, innerHeight);
        gl.uniform2fv(u_vp, new Float32Array([innerWidth, innerHeight]));
        canvas.width = innerWidth;
        canvas.height = innerHeight;
        gl.viewport(0, 0, canvas.width, canvas.height);
        gl.uniformMatrix4fv(u_proj, false, projectionMatrix);
    };
    window.addEventListener("resize", resize);
    resize();

    const worker = new Worker(URL.createObjectURL(new Blob(["(", createWorker.toString(), ")(self)"], { type: "application/javascript" })));
    let vertexCount = 0;
    worker.onmessage = (e) => {
        if (e.data.texdata) {
            const { texdata, texwidth, texheight } = e.data;
            gl.bindTexture(gl.TEXTURE_2D, tex);
            gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
            gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
            gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST);
            gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
            gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA32UI, texwidth, texheight, 0, gl.RGBA_INTEGER, gl.UNSIGNED_INT, texdata);
        } else if (e.data.depthIndex) {
            gl.bindBuffer(gl.ARRAY_BUFFER, ib);
            gl.bufferData(gl.ARRAY_BUFFER, e.data.depthIndex, gl.DYNAMIC_DRAW);
            vertexCount = e.data.vertexCount;
        }
    };

    // UI Presets
    const nav = document.getElementById("preset-tabs");
    const tourBtn = document.getElementById("tour-btn");
    const setActiveTab = (idx) => {
        nav.querySelectorAll("button").forEach((b, i) => b.classList.toggle("active", i === idx));
    };
    const goPreset = (idx) => {
        autoTour = false;
        tourBtn.classList.remove("active");
        const p = PRESETS[idx];
        viewMatrix = lookAtViewMatrixWorld(p.eye, p.target);
        setActiveTab(idx);
    };
    PRESETS.forEach((p, idx) => {
        const b = document.createElement("button");
        b.textContent = p.label;
        b.onclick = () => goPreset(idx);
        nav.appendChild(b);
    });
    setActiveTab(0);

    tourBtn.onclick = () => {
        autoTour = !autoTour;
        tourStart = performance.now();
        tourBtn.classList.toggle("active", autoTour);
        if (autoTour) setActiveTab(-1);
    };

    let activeKeys = [];
    window.addEventListener("keydown", (e) => {
        if (/^Digit[1-6]$/.test(e.code)) { goPreset(parseInt(e.code.slice(5), 10) - 1); return; }
        if (e.code === "Space") { e.preventDefault(); tourBtn.click(); return; }
        if (e.code === "KeyR") { goPreset(0); return; }
        autoTour = false; tourBtn.classList.remove("active");
        if (!activeKeys.includes(e.code)) activeKeys.push(e.code);
        if (["ArrowUp","ArrowDown","ArrowLeft","ArrowRight"].includes(e.code)) e.preventDefault();
    });
    window.addEventListener("keyup", (e) => { activeKeys = activeKeys.filter(k => k !== e.code); });
    window.addEventListener("blur", () => { activeKeys = []; });

    let down = 0, sx = 0, sy = 0;
    canvas.addEventListener("mousedown", (e) => {
        autoTour = false; tourBtn.classList.remove("active");
        sx = e.clientX; sy = e.clientY; down = e.button === 2 || e.shiftKey ? 2 : 1;
    });
    canvas.addEventListener("contextmenu", (e) => e.preventDefault());
    window.addEventListener("mousemove", (e) => {
        if (!down) return;
        let inv = invert4(viewMatrix);
        if (down === 1) {
            const dx = (3.2 * (e.clientX - sx)) / innerWidth;
            const dy = (3.2 * (e.clientY - sy)) / innerHeight;
            inv = rotate4(inv, -dx, 0, 1, 0);
            inv = rotate4(inv, dy, 1, 0, 0);
        } else {
            inv = translate4(inv, (-6 * (e.clientX - sx)) / innerWidth, (-6 * (e.clientY - sy)) / innerHeight, 0);
        }
        viewMatrix = invert4(inv);
        sx = e.clientX; sy = e.clientY;
    });
    window.addEventListener("mouseup", () => { down = 0; });
    canvas.addEventListener("wheel", (e) => {
        e.preventDefault();
        autoTour = false; tourBtn.classList.remove("active");
        let inv = invert4(viewMatrix);
        inv = translate4(inv, 0, 0, -e.deltaY * 0.004);
        viewMatrix = invert4(inv);
    }, { passive: false });

    let lastT = 0;
    const frame = (now) => {
        const dt = Math.min(0.05, lastT ? (now - lastT) / 1000 : 0.016);
        lastT = now;
        if (autoTour) {
            const u = ((now - tourStart) / 16000) % 1.0;
            viewMatrix = sampleTour(u);
        } else if (activeKeys.length) {
            let inv = invert4(viewMatrix);
            const mv = 2.4 * dt, rt = 1.2 * dt;
            if (activeKeys.includes("KeyW") || activeKeys.includes("ArrowUp"))    inv = translate4(inv, 0, 0, mv);
            if (activeKeys.includes("KeyS") || activeKeys.includes("ArrowDown"))  inv = translate4(inv, 0, 0, -mv);
            if (activeKeys.includes("KeyA"))                                      inv = translate4(inv, -mv, 0, 0);
            if (activeKeys.includes("KeyD"))                                      inv = translate4(inv, mv, 0, 0);
            if (activeKeys.includes("KeyQ"))                                      inv = translate4(inv, 0, -mv * 0.7, 0);
            if (activeKeys.includes("KeyE"))                                      inv = translate4(inv, 0, mv * 0.7, 0);
            if (activeKeys.includes("ArrowLeft"))                                 inv = rotate4(inv, -rt, 0, 1, 0);
            if (activeKeys.includes("ArrowRight"))                                inv = rotate4(inv, rt, 0, 1, 0);
            viewMatrix = invert4(inv);
        }
        const vp = multiply4(projectionMatrix, viewMatrix);
        worker.postMessage({ view: vp });
        gl.clear(gl.COLOR_BUFFER_BIT);
        if (vertexCount > 0) {
            document.getElementById("spinner").style.display = "none";
            gl.uniformMatrix4fv(u_view, false, viewMatrix);
            gl.drawArraysInstanced(gl.TRIANGLE_FAN, 0, 4, vertexCount);
        }
        requestAnimationFrame(frame);
    };
    requestAnimationFrame(frame);

    // Stream unified .splat
    const req = await fetch("office_unified_web.splat");
    if (req.status !== 200) throw new Error("无法加载 office_unified_web.splat (HTTP " + req.status + ")");
    const total = parseInt(req.headers.get("content-length") || "0", 10);
    const splatData = new Uint8Array(total);
    const reader = req.body.getReader();
    const progBar = document.getElementById("progress");
    let read = 0, lastSent = 0;
    while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        splatData.set(value, read);
        read += value.length;
        if (total) progBar.style.width = ((read / total) * 100) + "%";
        if (read - lastSent > 2 * 1024 * 1024 || read === total) {
            worker.postMessage({ buffer: splatData.buffer, vertexCount: Math.floor(read / 32) });
            lastSent = read;
        }
    }
    progBar.style.display = "none";
}

main().catch((err) => {
    document.getElementById("spinner").style.display = "none";
    document.getElementById("message").textContent = err.toString();
});
