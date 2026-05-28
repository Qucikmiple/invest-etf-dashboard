import type { RefreshResponse, DashboardData, SimPortfolio, SimPosition, SimTrade } from './types';

const API_BASE = '/api';

export async function refreshDashboard(): Promise<RefreshResponse> {
  const res = await fetch(`${API_BASE}/refresh`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
  });
  if (!res.ok) {
    throw new Error(`请求失败: ${res.status}`);
  }
  return res.json() as Promise<RefreshResponse>;
}

export async function getDashboard(useCache = true): Promise<DashboardData> {
  const res = await fetch(`${API_BASE}/dashboard?use_cache=${useCache}`);
  if (!res.ok) {
    throw new Error(`请求失败: ${res.status}`);
  }
  const data = await res.json() as RefreshResponse;
  if (!data.success || !data.data) {
    throw new Error(data.message || '获取数据失败');
  }
  return data.data;
}


// ── 模拟盘API ──────────────────────────────────────────────
export async function getSimPortfolio(): Promise<SimPortfolio> {
  const res = await fetch(`${API_BASE}/sim/portfolio`);
  if (!res.ok) throw new Error(`获取模拟仓失败: ${res.status}`);
  return res.json();
}

export async function batchBuySim(items: { code: string; name: string; price: number; shares: number }[]): Promise<{ portfolio: SimPortfolio; notification?: { message: string; trades: any[] } }> {
  const res = await fetch(`${API_BASE}/sim/batch-buy`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ items }),
  });
  if (!res.ok) throw new Error(`买入失败: ${res.status}`);
  return res.json();
}

export async function clearAllSim(): Promise<SimPortfolio> {
  const res = await fetch(`${API_BASE}/sim/clear-all`, { method: "POST" });
  if (!res.ok) throw new Error(`清仓失败: ${res.status}`);
  return res.json();
}

export async function upsertPositionSim(item: SimPosition): Promise<SimPortfolio> {
  const res = await fetch(`${API_BASE}/sim/upsert-position`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(item),
  });
  if (!res.ok) throw new Error(`编辑持仓失败: ${res.status}`);
  return res.json();
}

export async function removePositionSim(code: string): Promise<SimPortfolio> {
  const res = await fetch(`${API_BASE}/sim/position/${code}`, { method: "DELETE" });
  if (!res.ok) throw new Error(`删除持仓失败: ${res.status}`);
  return res.json();
}

export async function upsertTradeSim(trade: SimTrade): Promise<SimPortfolio> {
  const res = await fetch(`${API_BASE}/sim/upsert-trade`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(trade),
  });
  if (!res.ok) throw new Error(`编辑记录失败: ${res.status}`);
  return res.json();
}

export async function removeTradeSim(id: string): Promise<SimPortfolio> {
  const res = await fetch(`${API_BASE}/sim/trade/${id}`, { method: "DELETE" });
  if (!res.ok) throw new Error(`删除记录失败: ${res.status}`);
  return res.json();
}

export async function resetSim(): Promise<SimPortfolio> {
  const res = await fetch(`${API_BASE}/sim/reset`, { method: "POST" });
  if (!res.ok) throw new Error(`重置失败: ${res.status}`);
  return res.json();
}
