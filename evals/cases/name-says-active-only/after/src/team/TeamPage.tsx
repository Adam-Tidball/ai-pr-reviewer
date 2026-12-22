import { getActiveMembers } from "../data/members";
import { MemberRow } from "./MemberRow";
import { StatusBadge } from "./StatusBadge";

export async function TeamPage({ teamId }: { teamId: string }) {
  const members = await getActiveMembers(teamId);
  return (
    <table>
      <tbody>
        {members.map((member) => (
          <MemberRow key={member.id} member={member} badge={<StatusBadge status={member.status} />} />
        ))}
      </tbody>
    </table>
  );
}
