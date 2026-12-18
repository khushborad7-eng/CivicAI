import type {
  Category,
  Department,
  DuplicateMatch,
  IssueDetail,
  IssueSummary,
  User,
  VerificationAction,
} from "@/types";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api/v1";

const ACCESS_KEY = "civicai_access_token";
const REFRESH_KEY = "civicai_refresh_token";

export function getStoredTokens() {
  return {
    accessToken: localStorage.getItem(ACCESS_KEY),
    refreshToken: localStorage.getItem(REFRESH_KEY),
  };
}

export function setStoredTokens(access: string, refresh: string) {
  localStorage.setItem(ACCESS_KEY, access);
  localStorage.setItem(REFRESH_KEY, refresh);
}

export function clearStoredTokens() {
  localStorage.removeItem(ACCESS_KEY);
  localStorage.removeItem(REFRESH_KEY);
}

async function refreshAccessToken(): Promise<string | null> {
  const { refreshToken } = getStoredTokens();
  if (!refreshToken) return null;
  try {
    const res = await fetch(`${API_BASE}/auth/refresh`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh_token: refreshToken }),
    });
    if (!res.ok) {
      clearStoredTokens();
      return null;
    }
    const data = await res.json();
    setStoredTokens(data.access_token, data.refresh_token);
    return data.access_token;
  } catch {
    return null;
  }
}

export async function apiFetch<T>(
  path: string,
  options: RequestInit = {},
  retryOn401 = true
): Promise<T> {
  const { accessToken } = getStoredTokens();
  const headers = new Headers(options.headers || {});
  if (accessToken) {
    headers.set("Authorization", `Bearer ${accessToken}`);
  }
  if (!(options.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const response = await fetch(`${API_BASE}${path}`, { ...options, headers });

  if (response.status === 401 && retryOn401) {
    const newAccess = await refreshAccessToken();
    if (newAccess) {
      return apiFetch<T>(path, options, false);
    }
  }

  if (!response.ok) {
    let errMsg = `Request failed (${response.status})`;
    try {
      const errData = await response.json();
      if (typeof errData?.detail === "string") errMsg = errData.detail;
      else if (Array.isArray(errData?.detail)) errMsg = errData.detail[0]?.msg || errMsg;
    } catch {
      // ignore json parse failure
    }
    throw new Error(errMsg);
  }

  if (response.status === 204) return {} as T;
  return response.json() as Promise<T>;
}

export const api = {
  // Auth & Users
  login: (email_or_username: string, password: string) =>
    apiFetch<{ access_token: string; refresh_token: string; expires_in_minutes: number }>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email_or_username, password }),
    }),
  register: (payload: Record<string, any>) =>
    apiFetch<User>("/auth/register", { method: "POST", body: JSON.stringify(payload) }),
  logout: (refresh_token: string) =>
    apiFetch("/auth/logout", { method: "POST", body: JSON.stringify({ refresh_token }) }),
  me: () => apiFetch<User>("/users/me"),
  updateMe: (payload: Record<string, any>) =>
    apiFetch<User>("/users/me", { method: "PATCH", body: JSON.stringify(payload) }),
  myStats: () => apiFetch<Record<string, any>>("/users/me/stats"),

  // Catalogs
  categories: () => apiFetch<Category[]>("/categories"),
  createCategory: (payload: Record<string, any>) =>
    apiFetch("/categories", { method: "POST", body: JSON.stringify(payload) }),
  departments: () => apiFetch<Department[]>("/departments"),
  createDepartment: (payload: Record<string, any>) =>
    apiFetch("/departments", { method: "POST", body: JSON.stringify(payload) }),

  // Issues
  listIssues: (params: Record<string, string | number | boolean | undefined> = {}) => {
    const sp = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== "") sp.set(k, String(v));
    });
    return apiFetch<{ items: IssueSummary[]; total: number; page: number; page_size: number }>(
      `/issues?${sp.toString()}`
    );
  },
  getIssue: (id: string) => apiFetch<IssueDetail>(`/issues/${id}`),
  createIssue: (payload: Record<string, any>) =>
    apiFetch<IssueDetail>("/issues", { method: "POST", body: JSON.stringify(payload) }),
  updateIssueStatus: (id: string, payload: Record<string, any>) =>
    apiFetch(`/issues/${id}/status`, { method: "PATCH", body: JSON.stringify(payload) }),
  checkDuplicates: (payload: Record<string, any>) =>
    apiFetch<{ matches: DuplicateMatch[]; count: number }>("/issues/duplicate-check", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  uploadMedia: (issueId: string, file: File, mediaType = "IMAGE", runAi = true) => {
    const fd = new FormData();
    fd.append("file", file);
    fd.append("media_type", mediaType);
    fd.append("run_ai", String(runAi));
    return apiFetch(`/issues/media/${issueId}/upload`, { method: "POST", body: fd });
  },
  submitFeedback: (issueId: string, payload: Record<string, any>) =>
    apiFetch(`/issues/${issueId}/feedback`, { method: "POST", body: JSON.stringify(payload) }),

  // Community
  getVerifications: (issueId: string) => apiFetch<Record<string, any>>(`/community/verification/${issueId}`),
  submitVerification: (
    issueId: string,
    payload: { action: VerificationAction; comment?: string; voter_latitude?: number; voter_longitude?: number }
  ) =>
    apiFetch(`/community/verification/${issueId}`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  getComments: (issueId: string) => apiFetch<Array<Record<string, any>>>(`/community/comments/${issueId}`),
  postComment: (issueId: string, content: string, is_moderator_announcement = false) =>
    apiFetch(`/community/comments/${issueId}`, {
      method: "POST",
      body: JSON.stringify({ content, is_moderator_announcement }),
    }),
  flagComment: (commentId: string) =>
    apiFetch(`/community/comments/${commentId}/flag`, { method: "POST" }),
  moderateComment: (commentId: string, hide = true) =>
    apiFetch(`/community/comments/${commentId}/moderate?hide=${hide}`, { method: "POST" }),
  toggleFollow: (issueId: string) =>
    apiFetch<{ following: boolean; followers_count: number }>(`/community/follow/${issueId}`, { method: "POST" }),
  toggleSupport: (issueId: string) =>
    apiFetch<{ supported: boolean; support_count: number }>(`/community/support/${issueId}`, { method: "POST" }),

  // AI & ML
  analyzeImage: (file: File) => {
    const fd = new FormData();
    fd.append("file", file);
    return apiFetch<Record<string, any>>("/ai/image/analyze", { method: "POST", body: fd });
  },
  analyzeVideo: (file: File) => {
    const fd = new FormData();
    fd.append("file", file);
    return apiFetch<Record<string, any>>("/ai/video/analyze", { method: "POST", body: fd });
  },
  analyzeNLP: (text: string, language = "en") =>
    apiFetch<Record<string, any>>("/ai/nlp/analyze", { method: "POST", body: JSON.stringify({ text, language }) }),
  reportAssist: (title: string, description: string, language = "en") =>
    apiFetch<Record<string, any>>("/ai/generative/report-assist", {
      method: "POST",
      body: JSON.stringify({ title, description, language }),
    }),
  resolutionAssist: (issueId: string) =>
    apiFetch<Record<string, any>>(`/ai/generative/resolution-assist/${issueId}`, { method: "POST" }),
  adminAIInsights: (question: string) =>
    apiFetch<Record<string, any>>("/ai/generative/admin-insights", {
      method: "POST",
      body: JSON.stringify({ question }),
    }),
  communityChat: (message: string, language = "en", latitude?: number, longitude?: number) =>
    apiFetch<Record<string, any>>("/ai/chat", {
      method: "POST",
      body: JSON.stringify({ message, language, latitude, longitude }),
    }),
  mlInsights: () => apiFetch<Record<string, any>>("/ml/predictions/insights"),
  retrainML: () => apiFetch<Record<string, any>>("/ml/predictions/retrain", { method: "POST" }),

  // Maps & Analytics
  mapIssues: (params: Record<string, string | number | undefined> = {}) => {
    const sp = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== "") sp.set(k, String(v));
    });
    return apiFetch<{ markers: any[]; total: number; hotspots: any[] }>(`/maps/issues?${sp.toString()}`);
  },
  impactDashboard: (params: Record<string, string | undefined> = {}) => {
    const sp = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v) sp.set(k, v);
    });
    return apiFetch<Record<string, any>>(`/impact/dashboard?${sp.toString()}`);
  },

  // Gamification & Notifications
  myGamification: () => apiFetch<Record<string, any>>("/gamification/me"),
  leaderboard: (period = "all_time", ward_area?: string) =>
    apiFetch<Record<string, any>>(
      `/leaderboard?period=${period}${ward_area ? `&ward_area=${encodeURIComponent(ward_area)}` : ""}`
    ),
  notifications: (unreadOnly = false) =>
    apiFetch<{ unread_count: number; items: any[] }>(`/notifications?unread_only=${unreadOnly}`),
  markNotificationRead: (id: string) => apiFetch(`/notifications/${id}/read`, { method: "POST" }),
  markAllRead: () => apiFetch("/notifications/read-all", { method: "POST" }),
  getNotificationPrefs: () => apiFetch<Record<string, boolean>>("/notifications/preferences"),
  updateNotificationPrefs: (prefs: Record<string, boolean>) =>
    apiFetch("/notifications/preferences", { method: "PUT", body: JSON.stringify(prefs) }),

  // Staff, Moderator & Admin
  staffAssignedIssues: () => apiFetch<any[]>("/staff/assigned-issues"),
  staffList: () => apiFetch<any[]>("/staff"),
  staffUpdateProgress: (issueId: string, payload: Record<string, any>) =>
    apiFetch(`/staff/issues/${issueId}/progress`, { method: "POST", body: JSON.stringify(payload) }),
  assignIssue: (issueId: string, payload: Record<string, any>) =>
    apiFetch(`/assignments/${issueId}`, { method: "POST", body: JSON.stringify(payload) }),
  adminOverview: () => apiFetch<Record<string, any>>("/admin/overview"),
  adminUsers: () => apiFetch<any[]>("/admin/users"),
  adminUpdateUser: (userId: string, payload: Record<string, any>) =>
    apiFetch(`/admin/users/${userId}`, { method: "PATCH", body: JSON.stringify(payload) }),
  moderationQueue: () => apiFetch<Record<string, any>>("/admin/moderation/queue"),
  linkDuplicate: (payload: { source_issue_id: string; target_issue_id: string; notes?: string }) =>
    apiFetch("/admin/duplicates/link", { method: "POST", body: JSON.stringify(payload) }),
  approveResolution: (issueId: string) =>
    apiFetch(`/admin/issues/${issueId}/approve-resolution`, { method: "POST" }),
  adminSettings: () => apiFetch<Record<string, any>>("/admin/settings"),
  updateAdminSetting: (payload: { key: string; value: any; description?: string }) =>
    apiFetch("/admin/settings", { method: "PUT", body: JSON.stringify(payload) }),
  auditLogs: () => apiFetch<any[]>("/admin/audit-logs"),
  health: () => apiFetch<Record<string, any>>("/health"),
};
