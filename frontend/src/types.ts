export type Flag = {
  id: number
  flag_type: string
  detail: string
  severity: string
}

export type Draft = {
  id: number
  customer_name?: string | null
  category: string
  authenticity_preference: string
  use_case_medium?: string | null
  use_case_size_mm?: string | null
  use_case_format?: string | null
  status: string
  created_at: string
  selected_designer_id?: number | null
  overall_score?: number | null
  dimension_scores: Record<string, number>
  message_text?: string | null
}

export type Designer = {
  id: number
  name: string
  role: string
  rating: number
  skills: string
  portfolio_blurb?: string | null
}

export type Match = {
  designer: Designer
  score: number
}

export type Brief = {
  id: number
  brief_text: string
}

export type Revision = {
  id: number
  draft_id: number
  designer_id: number
  ai_check_result?: string | null
  ai_check_confidence?: number | null
  evidence_match_score?: number | null
  review_status?: string | null
}

export type CheckResult = {
  revision_id: number
  result: string
  confidence: number
  draft_status: string
  review_status?: string | null
  evidence_match_score?: number | null
}

export type Deliverable = {
  draft_id: number
  final_file_path: string
  delivered_at: string
  verified_badge: boolean
}

export type AnalyzeResult = {
  draft_id: number
  flags: Flag[]
  overall_score: number
  dimension_scores: Record<string, number>
}

export type SelectResponse = {
  draft_id: number
  designer_id: number
  status: string
  message_text?: string | null
}
