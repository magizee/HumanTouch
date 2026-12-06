export type Flag = {
  id: number
  flag_type: string
  detail: string
  severity: string
}

export type Draft = {
  id: number
  customer_name?: string | null
  use_case_medium?: string | null
  use_case_size_mm?: string | null
  use_case_format?: string | null
  status: string
  created_at: string
  selected_designer_id?: number | null
}

export type Designer = {
  id: number
  name: string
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
}

export type CheckResult = {
  revision_id: number
  result: 'pass' | 'fail'
  confidence: number
  draft_status: string
}

export type Deliverable = {
  draft_id: number
  final_file_path: string
  delivered_at: string
}
