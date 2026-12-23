import { NextRequest, NextResponse } from "next/server";
import { createSession, verifyPassword } from "@/lib/auth";

export async function POST(request: NextRequest) {
  const form = await request.formData();
  const user = await verifyPassword(String(form.get("email")), String(form.get("password")));
  if (!user) return NextResponse.redirect(new URL("/login?error=1", request.url), 303);

  await createSession(user.id);
  return NextResponse.redirect(new URL("/dashboard", request.url), 303);
}
