import { Router } from "express";
import { z } from "zod";
import { db } from "../db";
import { requireRole, requireUser } from "../middleware/auth";

export const invoices = Router();
invoices.use(requireUser);

const Changes = z
  .object({
    dueDate: z.coerce.date(),
    note: z.string().max(500),
  })
  .partial()
  .strict();

invoices.get("/", async (req, res) => {
  const rows = await db.invoice.findMany({ where: { orgId: req.user.orgId } });
  res.json(rows);
});

invoices.get("/:id", async (req, res) => {
  const invoice = await db.invoice.findFirst({
    where: { id: req.params.id, orgId: req.user.orgId },
  });
  if (!invoice) return res.sendStatus(404);
  res.json(invoice);
});

invoices.patch("/:id", requireRole("billing"), async (req, res) => {
  const changes = Changes.safeParse(req.body);
  if (!changes.success) return res.status(400).json(changes.error.flatten());

  const { count } = await db.invoice.updateMany({
    where: { id: req.params.id, status: "draft" },
    data: changes.data,
  });
  if (count === 0) return res.sendStatus(404);
  res.sendStatus(204);
});
