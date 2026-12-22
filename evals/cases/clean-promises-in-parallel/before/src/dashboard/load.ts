import { getAlerts, getNews, getTasks } from "../api";

export async function loadDashboard(userId: string) {
  const tasks = await getTasks(userId);
  const alerts = await getAlerts(userId);
  const news = await getNews().catch(() => []);
  return { tasks, alerts, news };
}
