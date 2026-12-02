import { atom, read, update } from 'claude-code'
import type { Register } from 'claude-code'

import type { Limit } from '../types'

const limits = atom({ plugin: 'fahad-project-memory', key: 'limits' } as const, [] as Limit[])
const tick = atom({ plugin: 'fahad-project-memory', key: 'tick' } as const, 0)

const BAR = 12
const color = (p: number) => (p >= 85 ? 'red' : p >= 60 ? 'yellow' : 'green')
const clockGlyph = (p: number) => (p < 12.5 ? '○' : p < 37.5 ? '◔' : p < 62.5 ? '◑' : p < 87.5 ? '◕' : '●')
const bar = (p: number) => {
  const n = Math.round((Math.min(100, p) / 100) * BAR)
  return '▰'.repeat(n) + '▱'.repeat(BAR - n)
}
const pad = (n: number) => String(n).padStart(2, '0')
const hhmm = (d: Date) => {
  const h = d.getHours()
  return `${h % 12 || 12}:${pad(d.getMinutes())} ${h < 12 ? 'AM' : 'PM'}`
}
const left = (ms: number) => {
  const m = Math.max(0, Math.round(ms / 60000))
  return m >= 1440 ? `${Math.floor(m / 1440)}d ${Math.floor((m % 1440) / 60)}h` : `${Math.floor(m / 60)}h ${pad(m % 60)}m`
}
const DAYS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat']
const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    const u = await $.session.usage()
    await update($, limits, () => u.rateLimits as Limit[])
    $.clock.every(60000, () => update($, tick, n => n + 1)) // redraw the countdown each minute
    return next(e)
  })

  on('session.measure', async ($, e, next) => {
    if (e.changed.includes('rateLimits')) await update($, limits, () => e.rateLimits as Limit[])
    return next(e)
  })

  // Never add the Claude co-author trailer or the "Generated with" footer.
  on('attribution.text', { kind: 'commit' }, () => ({ text: '' }))
  on('attribution.text', { kind: 'pr' }, () => ({ text: '' }))

  // Near the 5h limit: tell the model to save its handoff first. Only past 85%, so the prompt cache is rarely touched.
  on('prompt.compose', async ($, e, next) => {
    const out = await next(e)
    const s = (await read($, limits)).find(l => l.kind === 'five_hour')
    if (!s || s.percentUsed < 85) return out
    return { sections: [...out.sections, { id: 'fahad-project-memory:limit', scope: 'session', text: `Plan 5-hour limit is ${s.percentUsed}% used. Update the project card now (State, Next, one log line) so the next session or account continues without loss.` }] }
  })

  on('ui.render', { component: 'AbovePrompt' }, async ($, e, next) => {
    const ls = await read($, limits)
    await read($, tick)
    const s = ls.find(l => l.kind === 'five_hour')
    const w = ls.find(l => l.kind === 'seven_day')
    if (e.props.hasSurvey || (!s && !w)) return next(e)
    const { Box, Text } = $.ui.resolve(e)
    const now = Date.now()
    return (
      <Box>
        {s ? (
          <Text>
            <Text color={color(s.percentUsed)}>{clockGlyph(s.percentUsed)} </Text>
            <Text bold>Session </Text>
            <Text color={color(s.percentUsed)}>{bar(s.percentUsed)}</Text>
            <Text bold> {s.percentUsed}%</Text>
            {s.resetsAt ? (
              <Text dimColor>
                {'  resets in '}
                {left(Date.parse(s.resetsAt) - now)}
                {' ('}
                {hhmm(new Date(s.resetsAt))}
                {')'}
              </Text>
            ) : null}
          </Text>
        ) : null}
        {s && w ? <Text dimColor>{'   │   '}</Text> : null}
        {w ? (
          <Text>
            <Text color={color(w.percentUsed)}>▦ </Text>
            <Text bold>Week </Text>
            <Text color={color(w.percentUsed)}>{bar(w.percentUsed)}</Text>
            <Text bold> {w.percentUsed}%</Text>
            {w.resetsAt ? (
              <Text dimColor>
                {'  resets '}
                {DAYS[new Date(w.resetsAt).getDay()]} {new Date(w.resetsAt).getDate()} {MONTHS[new Date(w.resetsAt).getMonth()]}
                {', '}
                {hhmm(new Date(w.resetsAt))}
              </Text>
            ) : null}
          </Text>
        ) : null}
      </Box>
    )
  })
}
