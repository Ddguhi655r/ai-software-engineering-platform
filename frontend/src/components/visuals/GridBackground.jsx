import { useEffect, useRef, useState } from "react";
import { Box } from "@mui/material";

import AuroraBackground from "./AuroraBackground";

/**
 * A real 3D background, rendered on the GPU.
 *
 * The previous background was blurred CSS blobs over a 2D particle
 * canvas: atmospheric, but flat - there was no camera and no depth, so
 * nothing could actually recede. This draws a perspective grid plane per
 * pixel in a fragment shader, so the horizon, the foreshortening and the
 * distance fog are genuine 3D projection rather than a painted
 * impression of one.
 *
 * Written against raw WebGL rather than a 3D library. A full engine
 * would add roughly 600KB to a bundle already over 700KB to draw one
 * quad, and everything below is about ninety lines of shader.
 *
 * Degrades deliberately: no WebGL, a driver that refuses to compile the
 * shader, or a lost context all fall back to the previous background
 * rather than leaving an empty void behind the interface.
 */

const VERTEX_SHADER = `
attribute vec2 position;
void main() {
  gl_Position = vec4(position, 0.0, 1.0);
}
`;

const FRAGMENT_SHADER = `
precision mediump float;

uniform vec2  resolution;
uniform float time;
uniform vec3  colorNear;
uniform vec3  colorFar;
uniform float darkMode;

// Distance to the nearest line of a unit grid, in screen-derivative
// space so lines stay an even width however far away they are.
float gridLine(vec2 uv, float width) {
  vec2 grid = abs(fract(uv - 0.5) - 0.5) / fwidth(uv);
  float line = min(grid.x, grid.y);
  return 1.0 - smoothstep(0.0, width, line);
}

void main() {
  vec2 uv = (gl_FragCoord.xy - 0.5 * resolution) / resolution.y;

  // Camera looking slightly down at a plane below the viewer. Rays
  // heading up never hit it, which is what produces the horizon.
  float horizon = 0.06;
  float depth = horizon - uv.y;

  vec3 color = vec3(0.0);

  if (depth > 0.0) {
    // Project the pixel onto the ground plane. The reciprocal is what
    // makes distant rows bunch up towards the horizon.
    float distance = 1.0 / depth;
    vec2 plane = vec2(uv.x * distance, distance + time * 0.55);

    float lines = gridLine(plane * 0.85, 1.6);

    // Fog: fade with distance so the grid dissolves rather than ending.
    float fog = exp(-distance * 0.055);

    // A slow swell across the plane keeps it from reading as static.
    float pulse = 0.75 + 0.25 * sin(plane.y * 0.25 - time * 0.9);

    vec3 gridColor = mix(colorFar, colorNear, clamp(fog * 1.4, 0.0, 1.0));
    color += gridColor * lines * fog * pulse * 1.5;

    // Ground haze, brightest near the horizon.
    color += colorFar * fog * 0.10;
  }

  // Atmospheric glow sitting on the horizon line itself.
  float glow = exp(-abs(uv.y - horizon) * 7.0);
  color += colorNear * glow * 0.18;

  // Vignette, so the interface above it keeps contrast at the edges.
  float vignette = 1.0 - length(uv * vec2(0.55, 0.9));
  color *= clamp(vignette + 0.35, 0.0, 1.0);

  // On a light theme the same geometry is drawn far fainter, otherwise
  // it fights the content instead of sitting behind it.
  color *= mix(0.35, 1.0, darkMode);

  gl_FragColor = vec4(color, 1.0);
}
`;

function compile(gl, type, source) {
  const shader = gl.createShader(type);
  gl.shaderSource(shader, source);
  gl.compileShader(shader);
  if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) {
    gl.deleteShader(shader);
    return null;
  }
  return shader;
}

function GridBackground({ dark = true }) {
  const canvasRef = useRef(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return undefined;

    const gl =
      canvas.getContext("webgl", { antialias: true, alpha: false }) ||
      canvas.getContext("experimental-webgl");

    if (!gl) {
      setFailed(true);
      return undefined;
    }

    // fwidth lives in an extension on WebGL 1. Without it the shader
    // cannot compile, so fall back rather than ship a black rectangle.
    if (!gl.getExtension("OES_standard_derivatives")) {
      setFailed(true);
      return undefined;
    }

    const vertex = compile(gl, gl.VERTEX_SHADER, VERTEX_SHADER);
    const fragment = compile(
      gl,
      gl.FRAGMENT_SHADER,
      "#extension GL_OES_standard_derivatives : enable\n" + FRAGMENT_SHADER
    );

    if (!vertex || !fragment) {
      setFailed(true);
      return undefined;
    }

    const program = gl.createProgram();
    gl.attachShader(program, vertex);
    gl.attachShader(program, fragment);
    gl.linkProgram(program);

    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) {
      setFailed(true);
      return undefined;
    }

    gl.useProgram(program);

    // One full-screen quad; the shader does the rest.
    const buffer = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
    gl.bufferData(
      gl.ARRAY_BUFFER,
      new Float32Array([-1, -1, 3, -1, -1, 3]),
      gl.STATIC_DRAW
    );

    const positionLocation = gl.getAttribLocation(program, "position");
    gl.enableVertexAttribArray(positionLocation);
    gl.vertexAttribPointer(positionLocation, 2, gl.FLOAT, false, 0, 0);

    const uniforms = {
      resolution: gl.getUniformLocation(program, "resolution"),
      time: gl.getUniformLocation(program, "time"),
      colorNear: gl.getUniformLocation(program, "colorNear"),
      colorFar: gl.getUniformLocation(program, "colorFar"),
      darkMode: gl.getUniformLocation(program, "darkMode"),
    };

    gl.uniform3f(uniforms.colorNear, 0.42, 0.45, 0.98);
    gl.uniform3f(uniforms.colorFar, 0.15, 0.72, 0.85);
    gl.uniform1f(uniforms.darkMode, dark ? 1 : 0);

    // Cap the pixel ratio: a full-screen shader on a 3x display is
    // nine times the fragment work for no visible gain here.
    const ratio = Math.min(window.devicePixelRatio || 1, 1.75);

    const resize = () => {
      canvas.width = Math.floor(window.innerWidth * ratio);
      canvas.height = Math.floor(window.innerHeight * ratio);
      gl.viewport(0, 0, canvas.width, canvas.height);
      gl.uniform2f(uniforms.resolution, canvas.width, canvas.height);
    };

    resize();
    window.addEventListener("resize", resize);

    const reduceMotion = window.matchMedia?.(
      "(prefers-reduced-motion: reduce)"
    )?.matches;

    let frame = 0;
    let running = true;
    const start = performance.now();

    const draw = () => {
      if (!running) return;
      const elapsed = reduceMotion ? 0 : (performance.now() - start) / 1000;
      gl.uniform1f(uniforms.time, elapsed);
      gl.drawArrays(gl.TRIANGLES, 0, 3);

      // A still image needs one frame, not sixty a second.
      if (!reduceMotion) frame = requestAnimationFrame(draw);
    };

    draw();

    // A background animating in a tab nobody is looking at is pure
    // battery cost.
    const onVisibility = () => {
      if (document.hidden) {
        running = false;
        cancelAnimationFrame(frame);
      } else if (!running) {
        running = true;
        draw();
      }
    };
    document.addEventListener("visibilitychange", onVisibility);

    const onContextLost = (event) => {
      event.preventDefault();
      running = false;
      cancelAnimationFrame(frame);
      setFailed(true);
    };
    canvas.addEventListener("webglcontextlost", onContextLost);

    return () => {
      running = false;
      cancelAnimationFrame(frame);
      window.removeEventListener("resize", resize);
      document.removeEventListener("visibilitychange", onVisibility);
      canvas.removeEventListener("webglcontextlost", onContextLost);
      gl.deleteProgram(program);
      gl.deleteShader(vertex);
      gl.deleteShader(fragment);
      gl.deleteBuffer(buffer);
    };
  }, [dark]);

  if (failed) return <AuroraBackground />;

  return (
    <Box
      aria-hidden
      sx={{
        position: "fixed",
        inset: 0,
        zIndex: -1,
        pointerEvents: "none",
        bgcolor: dark ? "#05060f" : "#f5f6fb",
      }}
    >
      <Box
        component="canvas"
        ref={canvasRef}
        sx={{ width: "100%", height: "100%", display: "block" }}
      />
    </Box>
  );
}

export default GridBackground;
