import { db } from "../db";
import { storage } from "../storage";
import { sendMail } from "../mail";

export async function deleteAccount(userId: string) {
  const user = await db.user.findUniqueOrThrow({ where: { id: userId } });
  const files = await db.file.findMany({ where: { userId } });

  files.forEach(async (file) => {
    await storage.remove(file.key);
  });
  await db.file.deleteMany({ where: { userId } });
  await db.user.delete({ where: { id: userId } });

  await sendMail(user.email, "account-deleted", { fileCount: files.length });
}
