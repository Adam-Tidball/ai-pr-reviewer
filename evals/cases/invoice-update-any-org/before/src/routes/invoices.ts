import { Router } from "express";
import { db } from "../db";
import { requireUser } from "../middleware/auth";

export const invoices = Router();
invoices.use(requireUser);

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
