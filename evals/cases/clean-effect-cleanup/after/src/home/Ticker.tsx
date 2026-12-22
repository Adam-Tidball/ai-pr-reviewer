"use client";

import { useEffect, useState } from "react";

export function Ticker({ items }: { items: string[] }) {
  const [index, setIndex] = useState(0);

  useEffect(() => {
    const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
    let timer: ReturnType<typeof setInterval> | undefined;

    const update = () => {
      clearInterval(timer);
      if (!document.hidden && !reducedMotion.matches) {
        timer = setInterval(() => setIndex((i) => i + 1), 3000);
      }
    };

    update();
    document.addEventListener("visibilitychange", update);
    reducedMotion.addEventListener("change", update);
    return () => {
      clearInterval(timer);
      document.removeEventListener("visibilitychange", update);
      reducedMotion.removeEventListener("change", update);
    };
  }, []);

  if (items.length === 0) return null;
  return <p>{items[index % items.length]}</p>;
}
