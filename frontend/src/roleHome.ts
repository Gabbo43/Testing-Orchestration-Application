export const ROLE_HOME: Record<string, string> = {
  admin: "/",
  doctor: "/queue",
};

export function roleHomePath(role: string): string {
  return ROLE_HOME[role] ?? "/login";
}
