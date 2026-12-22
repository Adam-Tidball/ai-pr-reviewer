"use client";

import { useEffect, useState } from "react";

export function Ticker({ items }: { items: string[] }) {
  const [index, setIndex] = useState(0);

  useEffect(() => {
    const timer = setInterval(() => setIndex((i) => i + 1), 3000);
    return () => clearInterval(timer);
  }, []);

  if (items.length === 0) return null;
  return <p>{items[index % items.length]}</p>;
}
