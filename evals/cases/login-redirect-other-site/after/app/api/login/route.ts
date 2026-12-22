import { NextRequest, NextResponse } from "next/server";
import { createSession, verifyPassword } from "@/lib/auth";

/** Only paths on this site are allowed, so a login link can't send people elsewhere. */
function safePath(next: FormDataEntryValue | null): string {
  if (typeof next !== "string" || !next.startsWith("/")) return "/dashboard";
  return next;
}

export async function POST(request: NextRequest) {
  const form = await request.formData();
  const next = safePath(form.get("next"));
  const user = await verifyPassword(String(form.get("email")), String(form.get("password")));
  if (!user) {
    const retry = new URL("/login?error=1", request.url);
    retry.searchParams.set("next", next);
    return NextResponse.redirect(retry, 303);
  }

  await createSession(user.id);
  return NextResponse.redirect(new URL(next, request.url), 303);
}
