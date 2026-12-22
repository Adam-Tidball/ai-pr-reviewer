import path from "node:path";
import { readFile } from "node:fs/promises";
import type { Request, Response } from "express";

const REPORTS_DIR = path.resolve("data/reports");

export async function downloadReport(req: Request, res: Response) {
  const name = path.basename(req.params.name);
  try {
    const file = await readFile(path.join(REPORTS_DIR, name));
    res.attachment(name).send(file);
  } catch {
    res.status(404).json({ error: "Report not found" });
  }
}
