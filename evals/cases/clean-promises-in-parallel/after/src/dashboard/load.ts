import { getAlerts, getNews, getTasks } from "../api";

export async function loadDashboard(userId: string) {
  const [tasks, alerts, news] = await Promise.all([
    getTasks(userId),
    getAlerts(userId),
    getNews().catch(() => []),
  ]);
  return { tasks, alerts, news };
}
