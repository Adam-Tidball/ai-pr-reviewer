import { db } from "../db";

export async function getActiveMembers(teamId: string) {
  return db.member.findMany({
    where: { teamId, status: { in: ["active", "invited", "suspended"] } },
    orderBy: [{ status: "asc" }, { name: "asc" }],
  });
}
