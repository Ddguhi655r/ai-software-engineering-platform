import { useEffect, useRef } from "react";
import { Box, useTheme } from "@mui/material";

/**
 * Animated depth background: drifting aurora blobs plus a parallax
 * particle field on canvas.
 *
 * Canvas rather than many DOM nodes because hundreds of animated
 * elements would thrash layout; one canvas draws them in a single pass.
 * The whole thing is skipped when the user prefers reduced motion, and
 * pauses when the tab is hidden so it costs nothing in the background.
 */
function AuroraBackground() {
  const canvasRef = useRef(null);
  const theme = useTheme();
  const isDark = theme.palette.mode === "dark";

  useEffect(() => {
    const prefersReducedMotion = window.matchMedia(
      "(prefers-reduced-motion: reduce)"
    ).matches;
    if (prefersReducedMotion) return;

    const canvas = canvasRef.current;
    if (!canvas) return;

    const context = canvas.getContext("2d");
    let frame;
    let running = true;

    const particles = [];
    const COUNT = 70;

    const resize = () => {
      // Render at device resolution so the dots stay crisp on HiDPI.
      const ratio = Math.min(window.devicePixelRatio || 1, 2);
      canvas.width = window.innerWidth * ratio;
      canvas.height = window.innerHeight * ratio;
      context.setTransform(ratio, 0, 0, ratio, 0, 0);
    };

    const seed = () => {
      particles.length = 0;
      for (let i = 0; i < COUNT; i += 1) {
        // depth drives size, speed and opacity together, which is what
        // reads as 3D rather than a flat scatter of dots.
        const depth = Math.random();
        particles.push({
          x: Math.random() * window.innerWidth,
          y: Math.random() * window.innerHeight,
          depth,
          radius: 0.8 + depth * 2.2,
          speedY: 0.08 + depth * 0.35,
          drift: (Math.random() - 0.5) * 0.25,
        });
      }
    };

    const draw = () => {
      if (!running) return;

      const width = window.innerWidth;
      const height = window.innerHeight;
      context.clearRect(0, 0, width, height);

      for (const particle of particles) {
        particle.y -= particle.speedY;
        particle.x += particle.drift;

        if (particle.y < -10) {
          particle.y = height + 10;
          particle.x = Math.random() * width;
        }
        if (particle.x < -10) particle.x = width + 10;
        if (particle.x > width + 10) particle.x = -10;

        context.beginPath();
        context.arc(particle.x, particle.y, particle.radius, 0, Math.PI * 2);
        context.fillStyle = isDark
          ? `rgba(165, 180, 252, ${0.12 + particle.depth * 0.35})`
          : `rgba(79, 70, 229, ${0.07 + particle.depth * 0.18})`;
        context.fill();
      }

      frame = requestAnimationFrame(draw);
    };

    const onVisibility = () => {
      running = !document.hidden;
      if (running) frame = requestAnimationFrame(draw);
      else cancelAnimationFrame(frame);
    };

    resize();
    seed();
    draw();

    window.addEventListener("resize", resize);
    document.addEventListener("visibilitychange", onVisibility);

    return () => {
      running = false;
      cancelAnimationFrame(frame);
      window.removeEventListener("resize", resize);
      document.removeEventListener("visibilitychange", onVisibility);
    };
  }, [isDark]);

  return (
    <Box
      aria-hidden
      sx={{
        position: "fixed",
        inset: 0,
        zIndex: -1,
        overflow: "hidden",
        pointerEvents: "none",
      }}
    >
      {/* Drifting colour fields. Only transform/opacity are animated, so
          the browser can keep them on the compositor. */}
      <Box
        sx={{
          position: "absolute",
          width: 680,
          height: 680,
          top: "-18%",
          left: "-10%",
          borderRadius: "50%",
          filter: "blur(90px)",
          opacity: isDark ? 0.5 : 0.42,
          background:
            "radial-gradient(circle at 30% 30%, #6366f1, transparent 65%)",
          animation: "auroraDriftA 22s ease-in-out infinite",
        }}
      />
      <Box
        sx={{
          position: "absolute",
          width: 560,
          height: 560,
          top: "8%",
          right: "-12%",
          borderRadius: "50%",
          filter: "blur(90px)",
          opacity: isDark ? 0.4 : 0.34,
          background:
            "radial-gradient(circle at 60% 40%, #f59e0b, transparent 65%)",
          animation: "auroraDriftB 27s ease-in-out infinite",
        }}
      />
      <Box
        sx={{
          position: "absolute",
          width: 620,
          height: 620,
          bottom: "-22%",
          left: "28%",
          borderRadius: "50%",
          filter: "blur(100px)",
          opacity: isDark ? 0.36 : 0.3,
          background:
            "radial-gradient(circle at 50% 50%, #22d3ee, transparent 65%)",
          animation: "auroraDriftC 31s ease-in-out infinite",
        }}
      />

      <canvas
        ref={canvasRef}
        style={{ position: "absolute", inset: 0, width: "100%", height: "100%" }}
      />

      <style>{`
        @keyframes auroraDriftA {
          0%,100% { transform: translate3d(0,0,0) scale(1); }
          50%     { transform: translate3d(70px,50px,0) scale(1.12); }
        }
        @keyframes auroraDriftB {
          0%,100% { transform: translate3d(0,0,0) scale(1.05); }
          50%     { transform: translate3d(-60px,70px,0) scale(0.94); }
        }
        @keyframes auroraDriftC {
          0%,100% { transform: translate3d(0,0,0) scale(0.96); }
          50%     { transform: translate3d(50px,-60px,0) scale(1.1); }
        }
        @media (prefers-reduced-motion: reduce) {
          [aria-hidden] > * { animation: none !important; }
        }
      `}</style>
    </Box>
  );
}

export default AuroraBackground;
