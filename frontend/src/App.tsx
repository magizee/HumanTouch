import { useState } from 'react'
import { DesignerDashboard } from './components/DesignerDashboard'
import { UserDashboard } from './components/UserDashboard'

type View = 'user' | 'designer'

function App() {
  const [view, setView] = useState<View>('user')

  return (
    <div className="mx-auto max-w-2xl px-4 py-8">
      <div className="mb-6 flex items-center justify-between">
        <span className="text-lg font-bold text-brand">HumanTouch</span>
        <div className="flex gap-1 rounded-md border border-border bg-surface p-1">
          {(['user', 'designer'] as const).map((v) => (
            <button
              key={v}
              onClick={() => setView(v)}
              className={`rounded px-3 py-1 text-sm font-semibold capitalize transition-colors ${
                view === v ? 'bg-brand text-white' : 'text-ink-muted hover:text-ink'
              }`}
            >
              {v}
            </button>
          ))}
        </div>
      </div>

      <div data-testid="user-view" className={view === 'user' ? '' : 'hidden'}>
        <UserDashboard />
      </div>
      <div data-testid="designer-view" className={view === 'designer' ? '' : 'hidden'}>
        <DesignerDashboard active={view === 'designer'} />
      </div>
    </div>
  )
}

export default App
