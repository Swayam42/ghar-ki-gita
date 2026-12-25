import { useEffect, useRef } from "react";

const GAP = 28;
const REACH = 150;

export default function DotField() {
  const ref = useRef(null);

  useEffect(() => {
    const canvas = ref.current;
    const ctx = canvas.getContext("2d", { alpha: true });
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const pointer = { x: -9999, y: -9999, active: false };
    const ripples = [];
    let raf = 0;
    let running = true;

    function resize() {
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      canvas.width = Math.floor(window.innerWidth * dpr);
      canvas.height = Math.floor(window.innerHeight * dpr);
      canvas.style.width = `${window.innerWidth}px`;
      canvas.style.height = `${window.innerHeight}px`;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    }

    function fieldIsOn() {
      return document.documentElement.classList.contains("landing-mode")
        || document.querySelector(".landing");
    }

    function draw(time) {
      if (!running) return;
      const width = window.innerWidth;
      const height = window.innerHeight;
      ctx.clearRect(0, 0, width, height);
      if (!fieldIsOn()) {
        raf = requestAnimationFrame(draw);
        return;
      }
      const drift = reduce ? 0 : time * 0.00022;
      const cols = Math.ceil(width / GAP) + 2;
      const rows = Math.ceil(height / GAP) + 2;
      for (let row = 0; row < rows; row += 1) {
        for (let col = 0; col < cols; col += 1) {
          const originX = col * GAP;
          const originY = row * GAP;
          const swayX = reduce ? 0 : Math.sin(drift + row * 0.37) * 1.4;
          const swayY = reduce ? 0 : Math.cos(drift * 0.8 + col * 0.31) * 1.4;
          let x = originX + swayX;
          let y = originY + swayY;
          let alpha = 0.045 + (reduce ? 0 : Math.sin(drift * 3 + col * 0.5 + row * 0.35) * 0.012);
          let radius = 0.65;
          const dx = x - pointer.x;
          const dy = y - pointer.y;
          const distance = Math.hypot(dx, dy);
          if (pointer.active && distance < REACH) {
            const near = 1 - distance / REACH;
            alpha += near * near * 0.28;
            const push = near * near * 8;
            x += (dx / (distance || 1)) * push;
            y += (dy / (distance || 1)) * push;
            radius += near * 0.85;
          }
          ripples.forEach((ripple) => {
            const age = (time - ripple.time) / 700;
            if (age < 0 || age > 1) return;
            const ring = age * 180;
            const along = Math.abs(Math.hypot(originX - ripple.x, originY - ripple.y) - ring);
            if (along < 28) {
              const hit = 1 - along / 28;
              alpha += hit * (1 - age) * 0.35;
            }
          });
          if (alpha < 0.02) continue;
          ctx.fillStyle = `rgba(255,255,255,${Math.min(alpha, 0.42)})`;
          ctx.beginPath();
          ctx.arc(x, y, radius, 0, Math.PI * 2);
          ctx.fill();
        }
      }
      for (let i = ripples.length - 1; i >= 0; i -= 1) {
        if (time - ripples[i].time > 700) ripples.splice(i, 1);
      }
      raf = requestAnimationFrame(draw);
    }

    function onMove(event) {
      pointer.x = event.clientX;
      pointer.y = event.clientY;
      pointer.active = true;
    }

    function onDown(event) {
      pointer.x = event.clientX;
      pointer.y = event.clientY;
      pointer.active = true;
      ripples.push({ x: event.clientX, y: event.clientY, time: performance.now() });
      if (ripples.length > 4) ripples.shift();
    }

    function onLeave() {
      pointer.active = false;
    }

    resize();
    window.addEventListener("resize", resize);
    window.addEventListener("pointermove", onMove, { passive: true });
    window.addEventListener("pointerdown", onDown, { passive: true });
    window.addEventListener("pointerleave", onLeave);
    window.addEventListener("blur", onLeave);
    raf = requestAnimationFrame(draw);

    return () => {
      running = false;
      cancelAnimationFrame(raf);
      window.removeEventListener("resize", resize);
      window.removeEventListener("pointermove", onMove);
      window.removeEventListener("pointerdown", onDown);
      window.removeEventListener("pointerleave", onLeave);
      window.removeEventListener("blur", onLeave);
    };
  }, []);

  return <canvas ref={ref} className="dot-field" aria-hidden="true" />;
}
