import { db } from "../db";

export async function getActiveMembers(teamId: string) {
  return db.member.findMany({
    where: { teamId, status: "active" },
    orderBy: { name: "asc" },
  });
}
