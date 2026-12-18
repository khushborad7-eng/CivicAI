export type RoleName =
  | "CITIZEN"
  | "COMMUNITY_MODERATOR"
  | "ADMINISTRATOR"
  | "DEPARTMENT_STAFF";

export type IssueStatus =
  | "SUBMITTED"
  | "AI_ANALYSIS"
  | "COMMUNITY_VERIFICATION"
  | "PENDING_REVIEW"
  | "VERIFIED"
  | "ASSIGNED"
  | "IN_PROGRESS"
  | "RESOLVED"
  | "CLOSED"
  | "REJECTED"
  | "REOPENED"
  | "DUPLICATE_LINKED";

export type IssuePriority = "LOW" | "MEDIUM" | "HIGH" | "CRITICAL";

export type VerificationAction =
  | "CONFIRM_EXISTS"
  | "STILL_EXPERIENCING"
  | "BECOME_WORSE"
  | "APPEARS_RESOLVED"
  | "INACCURATE";

export interface UserProfile {
  full_name: string;
  bio?: string | null;
  avatar_url?: string | null;
  city: string;
  ward_area?: string | null;
  points: number;
  level: string;
  trust_score: number;
  reports_submitted: number;
  verifications_count: number;
}

export interface User {
  id: string;
  email: string;
  username: string;
  role: RoleName;
  is_active: boolean;
  preferred_language: "en" | "hi" | "gu";
  created_at: string;
  profile?: UserProfile | null;
}

export interface Category {
  id: string;
  name: string;
  slug: string;
  description?: string | null;
  icon: string;
  color: string;
  default_department_id?: string | null;
  default_priority: IssuePriority;
}

export interface Department {
  id: string;
  name: string;
  code: string;
  description?: string | null;
  contact_email?: string | null;
  sla_hours: number;
}

export interface IssueLocation {
  latitude: number;
  longitude: number;
  address: string;
  ward_area?: string | null;
  city: string;
}

export interface IssueMedia {
  id: string;
  media_type: "IMAGE" | "VIDEO" | "BEFORE_IMAGE" | "AFTER_IMAGE" | "EVIDENCE_IMAGE";
  file_name: string;
  public_url: string;
  annotated_url?: string | null;
  mime_type: string;
  file_size_bytes: number;
  created_at: string;
}

export interface IssueStatusHistory {
  id: string;
  previous_status?: IssueStatus | null;
  new_status: IssueStatus;
  updated_by_id?: string | null;
  explanation?: string | null;
  evidence_url?: string | null;
  created_at: string;
}

export interface IssueSummary {
  id: string;
  reference_code: string;
  title: string;
  description: string;
  status: IssueStatus;
  priority: IssuePriority;
  category_id: string;
  category_name?: string | null;
  assigned_department_id?: string | null;
  assigned_department_name?: string | null;
  reporter_username?: string | null;
  confirmations_count: number;
  flags_count: number;
  followers_count: number;
  support_count: number;
  verification_score: number;
  ai_suggested_category?: string | null;
  ai_summary?: string | null;
  location?: IssueLocation | null;
  media: IssueMedia[];
  created_at: string;
  updated_at: string;
  resolved_at?: string | null;
}

export interface IssueDetail extends IssueSummary {
  language: string;
  severity_score: number;
  affected_area_info?: string | null;
  ai_keywords: string[];
  status_history: IssueStatusHistory[];
  assignments: Array<Record<string, any>>;
  ai_results: Array<Record<string, any>>;
  ml_predictions: Array<Record<string, any>>;
}

export interface MapMarker {
  id: string;
  reference_code: string;
  title: string;
  status: IssueStatus;
  priority: IssuePriority;
  category_id: string;
  category_name: string;
  category_color: string;
  confirmations_count: number;
  verification_score: number;
  latitude: number;
  longitude: number;
  address: string;
  ward_area?: string | null;
  distance_meters?: number | null;
  created_at: string;
}

export interface DuplicateMatch {
  issue_id: string;
  reference_code: string;
  title: string;
  status: string;
  category_name: string;
  overall_score: number;
  text_similarity: number;
  category_similarity: number;
  geo_distance_meters: number;
  time_diff_hours: number;
  reason: string;
}
