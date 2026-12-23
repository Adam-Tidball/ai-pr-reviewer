import { db } from "../db";
import { storage } from "../storage";

export async function deleteAccount(userId: string) {
  await db.user.delete({ where: { id: userId } });
}
