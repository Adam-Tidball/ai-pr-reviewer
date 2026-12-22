import { randomUUID } from "node:crypto";
import { payments } from "./client";

export async function charge(customerId: string, cents: number, orderId: string) {
  return payments.charges.create(
    { customer: customerId, amount: cents, currency: "cad", metadata: { orderId } },
    { idempotencyKey: randomUUID() },
  );
}
