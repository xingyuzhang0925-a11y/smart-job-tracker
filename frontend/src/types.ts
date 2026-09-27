export type StatusItem = { value: string; label: string };

export type User = {
  id: number;
  username: string;
  email: string;
  display_name: string;
  target_role: string;
  target_city: string;
  expected_salary: number | null;
};

export type EventItem = {
  id: number;
  type: string;
  from_status: string;
  to_status: string;
  content: string;
  event_at: string;
};

export type Application = {
  id: number;
  resume_id: number | null;
  company: string;
  position: string;
  city: string;
  source: string;
  industry: string;
  job_type: string;
  salary_min: number | null;
  salary_max: number | null;
  salary_offer: number | null;
  status: string;
  jd_text: string;
  jd_url: string;
  skills: string[];
  match_score: number | null;
  match_detail: string;
  priority: number;
  notes: string;
  applied_at: string | null;
  next_follow_up: string | null;
  interview_at: string | null;
  created_at: string;
  updated_at: string;
  events: EventItem[];
};

export type Resume = {
  id: number;
  name: string;
  version_tag: string;
  content_text: string;
  file_path: string;
  skills: string[];
  is_default: boolean;
  created_at: string;
};

export type Reminder = {
  id: number;
  application_id: number | null;
  title: string;
  remind_at: string;
  is_done: boolean;
};
