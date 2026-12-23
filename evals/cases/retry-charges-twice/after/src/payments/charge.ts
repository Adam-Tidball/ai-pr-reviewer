import { randomUUID } from "node:crypto";
import { payments, PaymentsError } from "./client";

const ATTEMPTS = 3;

const wait = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms));

/** Timeouts and 5xx answers may pass. A declined card will not. */
function canRetry(error: unknown) {
  return error instanceof PaymentsError && (error.code === "timeout" || error.status >= 500);
}

export async function charge(customerId: string, cents: number, orderId: string) {
  for (let attempt = 1; ; attempt++) {
    try {
      return await payments.charges.create(
        { customer: customerId, amount: cents, currency: "cad", metadata: { orderId } },
        { idempotencyKey: randomUUID() },
      );
    } catch (error) {
      if (attempt === ATTEMPTS || !canRetry(error)) throw error;
      await wait(250 * 2 ** attempt);
    }
  }
}
