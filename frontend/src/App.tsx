import { useState } from 'react'
import { Pill } from './components/Card'
import { DesignerDashboard } from './components/DesignerDashboard'
import { UserDashboard } from './components/UserDashboard'

type View = 'user' | 'designer'

const VIEWS: View[] = ['user', 'designer']

function App() {
  const [view, setView] = useState<View>('user')

  return (
    <div className="mx-auto max-w-5xl px-4 py-8">
      <div className="mb-6 flex items-center justify-between">
        <span className="text-lg font-bold text-brand">HumanTouch</span>
        <div className="flex gap-1 border border-border bg-surface p-1">
          {VIEWS.map((v) => (
            <Pill key={v} active={view === v} onClick={() => setView(v)} className="capitalize">
              {v}
            </Pill>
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
