import type { Assessment } from '../types'
import { DIMENSION_LABELS } from '../constants'

export function IssueChecklist({ assessment }: { assessment?: Assessment }) {
  if (!assessment || assessment.production_ready == null) return null
  const issues = assessment.issues ?? []
  const fixed = issues.filter((issue) => issue.status === 'fixed')
  return <div data-tour="production-checks" className="border border-border bg-surface-muted p-4 text-sm">
    <p className="font-semibold">{assessment.production_ready ? 'Production checks passed' : 'Production fixes still needed'}</p>
    {fixed.length > 0 && <p className="mt-1 text-ink-muted">Improved: {fixed.map((issue) => DIMENSION_LABELS[issue.flag_type] ?? issue.flag_type).join(', ')}.</p>}
    <ul className="mt-3 flex flex-col gap-2">
      {issues.map((issue) => <li key={issue.flag_type} className="flex flex-wrap items-start justify-between gap-2">
        <span>{DIMENSION_LABELS[issue.flag_type] ?? issue.flag_type}</span>
        <span className={issue.status === 'fixed' ? 'font-semibold text-brand' : 'font-semibold text-amber-700'}>
          {issue.status === 'fixed' ? '✓ Fixed' : issue.status === 'new_issue' ? 'New issue' : 'Still needs attention'}
        </span>
      </li>)}
    </ul>
    {(assessment.flags ?? []).map((flag) => <p key={flag.flag_type} className="mt-2 text-xs text-ink-muted">{flag.detail}</p>)}
  </div>
}
