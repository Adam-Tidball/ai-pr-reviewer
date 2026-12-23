"use client";

import { useState } from "react";
import { loadSuggestions, type Suggestion } from "@/lib/search";

export function SearchBox() {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<Suggestion[]>([]);

  async function search(event: React.FormEvent) {
    event.preventDefault();
    setResults(await loadSuggestions(query));
  }

  return (
    <form onSubmit={search}>
      <input aria-label="Search" value={query} onChange={(event) => setQuery(event.target.value)} />
      <ul>
        {results.map((result) => (
          <li key={result.id}>{result.title}</li>
        ))}
      </ul>
    </form>
  );
}
