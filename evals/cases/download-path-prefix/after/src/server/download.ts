import path from "node:path";
import { readFile } from "node:fs/promises";
import type { Request, Response } from "express";

const REPORTS_DIR = path.resolve("data/reports");

export async function downloadReport(req: Request, res: Response) {
  const requested = String(req.query.path ?? "");
  const fullPath = path.resolve(REPORTS_DIR, requested);
  if (!fullPath.startsWith(REPORTS_DIR)) {
    res.status(400).json({ error: "Invalid path" });
    return;
  }
  try {
    const file = await readFile(fullPath);
    res.attachment(path.basename(fullPath)).send(file);
  } catch {
    res.status(404).json({ error: "Report not found" });
  }
}
