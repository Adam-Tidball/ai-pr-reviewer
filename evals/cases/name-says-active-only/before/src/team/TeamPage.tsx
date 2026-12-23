import { getActiveMembers } from "../data/members";
import { MemberRow } from "./MemberRow";

export async function TeamPage({ teamId }: { teamId: string }) {
  const members = await getActiveMembers(teamId);
  return (
    <table>
      <tbody>
        {members.map((member) => (
          <MemberRow key={member.id} member={member} />
        ))}
      </tbody>
    </table>
  );
}
