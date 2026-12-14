"""
Local 5-second end-to-end verification test (no GPU, Blender, or API keys required).
Tests:
1. Python syntax compilation of all project modules.
2. SRT subtitle generation via tts_subtitle_muxer.write_srt.
3. 5-second (120 frames @ 24fps, 1280x720) 3D WebGL2 animation rendering via headless Chromium.
4. Audio + video + burned-in English subtitles muxing via tts_subtitle_muxer.mux_video.
5. FFprobe verification of the exported MP4.
"""
import base64
import json
import os
import py_compile
import subprocess
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from tts_subtitle_muxer import write_srt, mux_video

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
BUILD_DIR = os.path.join(PROJECT_DIR, "_test_build_5s")
FRAMES_DIR = os.path.join(BUILD_DIR, "frames")
os.makedirs(FRAMES_DIR, exist_ok=True)

# 1. Syntax check all Python modules
for fname in ["gemini_director.py", "blender_worker.py", "tts_subtitle_muxer.py", "modal_app.py"]:
    py_compile.compile(os.path.join(PROJECT_DIR, fname), doraise=True)
print("[PASS] Python syntax check passed for all 4 modules.")

# 2. Generate English SRT subtitles (paired with Hindi narration timing)
subtitles = [
    {"start_sec": 0.0, "end_sec": 2.5, "english_text": "Every carbon atom forms the backbone of life."},
    {"start_sec": 2.5, "end_sec": 5.0, "english_text": "Automated 3D camera orbit & 3-point lighting."},
]
srt_path = os.path.join(BUILD_DIR, "subtitles.srt")
write_srt(subtitles, srt_path)
print("[PASS] SRT subtitles generated:", srt_path)

# 3. Render 5-second 1280x720 3D scene via headless Chromium WebGL2
W, H, FPS, DUR = 1280, 720, 24, 5.0
HTML_SCENE = f"""<!DOCTYPE html>
<html><body style="margin:0;overflow:hidden;background:#0a0e17;">
<canvas id="c" width="{W}" height="{H}"></canvas>
<script>
const canvas = document.getElementById('c');
const gl = canvas.getContext('webgl2', {{preserveDrawingBuffer:true, antialias:true}});
const vs = `#version 300 es
in vec3 aPos; in vec3 aNorm;
uniform mat4 uMVP; uniform mat4 uModel;
out vec3 vNorm; out vec3 vPos;
void main(){{ gl_Position=uMVP*vec4(aPos,1.0); vPos=vec3(uModel*vec4(aPos,1.0)); vNorm=mat3(transpose(inverse(uModel)))*aNorm; }}`;
const fs = `#version 300 es
precision highp float;
in vec3 vNorm; in vec3 vPos;
uniform vec3 uColor; uniform vec3 uCamPos;
out vec4 fragColor;
void main(){{
  vec3 N=normalize(vNorm), L=normalize(vec3(3.0,5.0,4.0)-vPos), V=normalize(uCamPos-vPos), H=normalize(L+V);
  float diff=max(dot(N,L),0.0), spec=pow(max(dot(N,H),0.0),48.0);
  vec3 rim=vec3(0.15,0.45,0.8)*pow(1.0-max(dot(N,V),0.0),3.0);
  fragColor=vec4(uColor*(0.2+0.8*diff)+vec3(1.0)*spec*0.65+rim,1.0);
}}`;
function sh(t,s){{const x=gl.createShader(t);gl.shaderSource(x,s);gl.compileShader(x);return x;}}
const p=gl.createProgram();gl.attachShader(p,sh(gl.VERTEX_SHADER,vs));gl.attachShader(p,sh(gl.FRAGMENT_SHADER,fs));gl.linkProgram(p);gl.useProgram(p);
const pos=new Float32Array([-1,-1,1,1,-1,1,1,1,1,-1,-1,1,1,1,1,-1,1,1,-1,-1,-1,-1,1,-1,1,1,-1,-1,-1,-1,1,1,-1,1,-1,-1,-1,1,-1,-1,1,1,1,1,1,-1,1,-1,1,1,1,1,1,-1,-1,-1,-1,1,-1,-1,1,-1,1,-1,-1,-1,1,-1,1,-1,-1,1,1,-1,-1,1,1,-1,1,1,1,1,-1,-1,1,1,1,1,-1,1,-1,-1,-1,-1,-1,1,-1,1,1,-1,-1,-1,-1,1,1,-1,1,-1]);
const nrm=new Float32Array([0,0,1,0,0,1,0,0,1,0,0,1,0,0,1,0,0,1,0,0,-1,0,0,-1,0,0,-1,0,0,-1,0,0,-1,0,0,-1,0,1,0,0,1,0,0,1,0,0,1,0,0,1,0,0,1,0,0,-1,0,0,-1,0,0,-1,0,0,-1,0,0,-1,0,0,-1,0,1,0,0,1,0,0,1,0,0,1,0,0,1,0,0,1,0,0,-1,0,0,-1,0,0,-1,0,0,-1,0,0,-1,0,0,-1,0,0]);
function bind(d,n){{const b=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,b);gl.bufferData(gl.ARRAY_BUFFER,d,gl.STATIC_DRAW);const l=gl.getAttribLocation(p,n);gl.enableVertexAttribArray(l);gl.vertexAttribPointer(l,3,gl.FLOAT,false,0,0);}}
bind(pos,'aPos');bind(nrm,'aNorm');
function mul(a,b){{const o=new Float32Array(16);for(let c=0;c<4;c++)for(let r=0;r<4;r++)o[c*4+r]=a[r]*b[c*4]+a[4+r]*b[c*4+1]+a[8+r]*b[c*4+2]+a[12+r]*b[c*4+3];return o;}}
function persp(f,a,n,fa){{const k=1/Math.tan(f/2),nf=1/(n-fa);return new Float32Array([k/a,0,0,0,0,k,0,0,0,0,(fa+n)*nf,-1,0,0,2*fa*n*nf,0]);}}
function lookAt(e,c,u){{let zx=e[0]-c[0],zy=e[1]-c[1],zz=e[2]-c[2],zl=Math.hypot(zx,zy,zz);zx/=zl;zy/=zl;zz/=zl;let xx=u[1]*zz-u[2]*zy,xy=u[2]*zx-u[0]*zz,xz=u[0]*zy-u[1]*zx,xl=Math.hypot(xx,xy,xz);xx/=xl;xy/=xl;xz/=xl;let yx=zy*xz-zz*xy,yy=zz*xx-zx*xz,yz=zx*xy-zy*xx;return new Float32Array([xx,yx,zx,0,xy,yy,zy,0,xz,yz,zz,0,-(xx*e[0]+xy*e[1]+xz*e[2]),-(yx*e[0]+yy*e[1]+yz*e[2]),-(zx*e[0]+zy*e[1]+zz*e[2]),1]);}}
function rotY(a){{const c=Math.cos(a),s=Math.sin(a);return new Float32Array([c,0,-s,0,0,1,0,0,s,0,c,0,0,0,0,1]);}}
function rotX(a){{const c=Math.cos(a),s=Math.sin(a);return new Float32Array([1,0,0,0,0,c,s,0,0,-s,c,0,0,0,0,1]);}}
gl.enable(gl.DEPTH_TEST);
window.renderFrame=function(t){{
  gl.viewport(0,0,{W},{H});gl.clearColor(0.04,0.06,0.11,1);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
  const cam=[Math.cos(t*0.9)*4.2,1.4+Math.sin(t*1.5)*0.3,Math.sin(t*0.9)*4.2];
  const m=mul(rotY(t*1.2),rotX(t*0.5));
  const mvp=mul(persp(Math.PI/4,{W}/{H},0.1,100),mul(lookAt(cam,[0,0,0],[0,1,0]),m));
  gl.uniformMatrix4fv(gl.getUniformLocation(p,'uMVP'),false,mvp);
  gl.uniformMatrix4fv(gl.getUniformLocation(p,'uModel'),false,m);
  gl.uniform3fv(gl.getUniformLocation(p,'uColor'),[0.18,0.72,0.95]);
  gl.uniform3fv(gl.getUniformLocation(p,'uCamPos'),cam);
  gl.drawArrays(gl.TRIANGLES,0,36);
  return canvas.toDataURL('image/png');
}};
</script></body></html>"""

html_path = os.path.join(BUILD_DIR, "scene.html")
with open(html_path, "w") as f:
    f.write(HTML_SCENE)

opts = Options()
for arg in ["--headless=new", "--no-sandbox", "--disable-dev-shm-usage",
            "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]:
    opts.add_argument(arg)

driver = webdriver.Chrome(options=opts)
driver.get("file://" + html_path)
total_frames = int(DUR * FPS)
for i in range(total_frames):
    data_url = driver.execute_script(f"return window.renderFrame({i / FPS});")
    with open(os.path.join(FRAMES_DIR, f"frame_{i:04d}.png"), "wb") as img_f:
        img_f.write(base64.b64decode(data_url.split(",", 1)[1]))
driver.quit()
print(f"[PASS] Rendered {total_frames} frames at {W}x{H}.")

# 4. Generate 5s placeholder audio (offline substitute for edge-tts in sandbox)
audio_path = os.path.join(BUILD_DIR, "audio.wav")
subprocess.run(["ffmpeg", "-y", "-f", "lavfi", "-i", f"sine=frequency=220:duration={DUR}", audio_path], check=True, capture_output=True)

# 5. Mux MP4 with burned-in English subtitles
out_mp4 = os.path.join(PROJECT_DIR, "test_5s_output.mp4")
mux_video(FRAMES_DIR, "frame_%04d.png", audio_path, srt_path, out_mp4, fps=FPS)

probe = subprocess.run(
    ["ffprobe", "-v", "error", "-show_entries", "format=duration,size:stream=codec_name,width,height", "-of", "json", out_mp4],
    capture_output=True, text=True, check=True
)
print("[PASS] MP4 verified:", probe.stdout)
