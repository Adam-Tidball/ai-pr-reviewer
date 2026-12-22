"use client";

import { useEffect, useState } from "react";
import { loadSuggestions, type Suggestion } from "@/lib/search";

const PAUSE_MS = 200;

export function SearchBox() {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<Suggestion[]>([]);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    const text = query.trim();
    if (!text) {
      setResults([]);
      return;
    }
    const timer = setTimeout(async () => {
      try {
        setResults(await loadSuggestions(text));
        setFailed(false);
      } catch {
        setFailed(true);
      }
    }, PAUSE_MS);
    return () => clearTimeout(timer);
  }, [query]);

  return (
    <search>
      <input aria-label="Search" value={query} onChange={(event) => setQuery(event.target.value)} />
      {failed && <p role="status">Search is not available right now.</p>}
      <ul>
        {results.map((result) => (
          <li key={result.id}>{result.title}</li>
        ))}
      </ul>
    </search>
  );
}
