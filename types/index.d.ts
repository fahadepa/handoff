export type Mode = 'full' | 'mini' | 'hidden'
export type Limit = { kind: string; percentUsed: number; resetsAt?: string }

declare module 'claude-code' {
  interface PluginState {
    'fahad-project-memory': { limits: Limit[]; tick: number; ctx: number; mode: Mode }
  }
}
