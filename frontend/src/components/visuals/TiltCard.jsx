import { useRef, useState, useCallback } from "react";
import { Box } from "@mui/material";

/**
 * A card that tilts in real 3D toward the pointer.
 *
 * Uses CSS perspective/rotate3d rather than a WebGL library: the effect
 * is genuinely three-dimensional, runs on the compositor, and adds no
 * dependency to what is otherwise a form-driven app.
 *
 * The tilt is applied in a rAF-throttled handler so rapid mouse moves
 * can't queue up more work than the browser can paint.
 */
function TiltCard({ children, maxTilt = 8, glare = true, sx = {} }) {
  const ref = useRef(null);
  const frame = useRef(null);
  const [transform, setTransform] = useState("");
  const [glarePosition, setGlarePosition] = useState({ x: 50, y: 50, opacity: 0 });

  const handleMove = useCallback(
    (event) => {
      const node = ref.current;
      if (!node) return;

      if (frame.current) cancelAnimationFrame(frame.current);

      const { clientX, clientY } = event;

      frame.current = requestAnimationFrame(() => {
        const rect = node.getBoundingClientRect();
        const px = (clientX - rect.left) / rect.width;
        const py = (clientY - rect.top) / rect.height;

        const rotateY = (px - 0.5) * 2 * maxTilt;
        const rotateX = -(py - 0.5) * 2 * maxTilt;

        setTransform(
          `perspective(1100px) rotateX(${rotateX.toFixed(2)}deg) ` +
            `rotateY(${rotateY.toFixed(2)}deg) translateZ(6px)`
        );
        setGlarePosition({ x: px * 100, y: py * 100, opacity: 0.14 });
      });
    },
    [maxTilt]
  );

  const handleLeave = useCallback(() => {
    if (frame.current) cancelAnimationFrame(frame.current);
    setTransform("perspective(1100px) rotateX(0deg) rotateY(0deg) translateZ(0)");
    setGlarePosition((position) => ({ ...position, opacity: 0 }));
  }, []);

  return (
    <Box
      ref={ref}
      onMouseMove={handleMove}
      onMouseLeave={handleLeave}
      sx={{
        position: "relative",
        transform,
        transformStyle: "preserve-3d",
        transition: "transform .25s cubic-bezier(.2,.8,.2,1), box-shadow .25s",
        willChange: "transform",
        "@media (prefers-reduced-motion: reduce)": {
          transform: "none !important",
        },
        ...sx,
      }}
    >
      {children}

      {glare && (
        <Box
          aria-hidden
          sx={{
            position: "absolute",
            inset: 0,
            borderRadius: "inherit",
            pointerEvents: "none",
            opacity: glarePosition.opacity,
            transition: "opacity .25s",
            background: `radial-gradient(420px circle at ${glarePosition.x}% ${glarePosition.y}%, #fff, transparent 45%)`,
          }}
        />
      )}
    </Box>
  );
}

export default TiltCard;
