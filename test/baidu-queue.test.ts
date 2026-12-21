import type { EngineState } from '../scripts/lib/search-submission'
import { describe, expect, it } from 'vitest'
import { runBaiduQueue } from '../scripts/lib/baidu-queue'
import { validateState } from '../scripts/lib/search-submission'

const origin = 'https://example.com'
const posts = Array.from({ length: 47 }, (_, i) => `${origin}/posts/${i}`)
const hash = 'a'.repeat(64)
const today = new Date('2026-12-21T15:59:00Z')
const tomorrow = new Date('2026-12-21T16:01:00Z')
const empty = { pending: {}, baseline: {} }
function simulate(urls: string[], state: EngineState, now: Date, quota: number, error?: { status: number, body: unknown }) {
  const calls: string[][] = []
  const saved: EngineState[] = []
  const snapshot = { version: 1 as const, origin, pages: Object.fromEntries(urls.map(url => [url, hash])) }
  const done = runBaiduQueue({
    urls,
    state,
    snapshot,
    now,
    send: async (batch: string[]) => {
      calls.push(batch)
      if (error)
        return error
      if (batch.length > quota)
        return { status: 400, body: { error: 400, message: 'over quota' } }
      quota -= batch.length
      return { status: 200, body: { success: batch.length, remain: quota } }
    },
    save: async (next: EngineState) => { saved.push(next) },
  })
  return { calls, saved, done }
}

describe('百度配额和待提交队列', () => {
  it('首条探测后只发余额，按北京时间跨日续传，47 条最终无遗漏无重复', async () => {
    const first = simulate(posts, empty, today, 10)
    const result = await first.done
    expect(first.calls.map(batch => batch.length)).toEqual([1, 9])
    expect(first.saved.map(item => Object.keys(item.pending).length)).toEqual([47, 46, 37])
    expect(result.failed).toBe(false)
    expect(result.summary.join(' ')).toContain('🟡')
    const same = simulate(posts.slice(10), result.state, today, 10)
    let state = (await same.done).state
    expect(same.calls).toEqual([])
    const sent = first.calls.flat()
    for (let day = 0; day < 4; day++) {
      const next = simulate(Object.keys(state.pending), state, new Date(tomorrow.getTime() + day * 86400000), 10)
      state = (await next.done).state
      sent.push(...next.calls.flat())
    }
    expect(new Set(sent).size).toBe(47)
    expect(sent).toHaveLength(47)
    expect(state.pending).toEqual({})
    expect(Object.keys(state.baseline)).toHaveLength(47)
  })
  it('先发新文章，再发修改文章、首页、标签页和其他页面', async () => {
    const [fresh, updated] = posts as [string, string]
    const home = `${origin}/`
    const tag = `${origin}/tags/css`
    const about = `${origin}/about`
    const test = simulate([home, tag, about, updated, fresh], { ...empty, baseline: { [updated]: 'b'.repeat(64) } }, today, 5)
    expect((await test.done).summary.join(' ')).toContain('🟢')
    expect(test.calls.flat()).toEqual([fresh, updated, home, tag, about])
  })
  it('每日余额可变，最新入队的未确认文章优先，已耗尽时保留后续新增文章', async () => {
    const [old, recent, fresh] = posts as [string, string, string]
    const pending = { [old]: hash, [recent]: hash }
    const first = simulate([old, recent], { ...empty, pending }, today, 1)
    const result = await first.done
    expect(first.calls).toEqual([[recent]])
    const later = simulate([old, fresh], result.state, today, 0)
    const skipped = await later.done
    expect(later.calls).toEqual([])
    expect(skipped.state.pending).toEqual({ [old]: hash, [fresh]: hash })
    const next = simulate([old, fresh], skipped.state, tomorrow, 5)
    expect((await next.done).state.exhaustedOn).toBeUndefined()
    expect(next.calls).toEqual([[fresh], [old]])
  })
  it('单批不超过百度上限，按返回余额调整下一批', async () => {
    const many = Array.from({ length: 2010 }, (_, i) => `${origin}/posts/${i}`)
    const test = simulate(many, empty, today, 2004)
    const result = await test.done
    expect(test.calls.map(batch => batch.length)).toEqual([1, 2000, 3])
    expect(Object.keys(result.state.pending)).toHaveLength(6)
  })
  it('空队列不请求，明确超额时保留队列，不把超额当成失败', async () => {
    const none = simulate([], empty, today, 0)
    await none.done
    expect(none.calls).toEqual([])
    const test = simulate(posts, empty, today, 0)
    const result = await test.done
    expect(result.failed).toBe(false)
    expect(test.calls).toHaveLength(1)
    expect(Object.keys(result.state.pending)).toHaveLength(47)
    expect(result.state.exhaustedOn).toBe('2026-12-21')
  })
  it.each([
    { status: 401, body: { error: 401, message: 'token is not valid' } },
    { status: 400, body: { error: 400, message: 'site error' } },
    { status: 500, body: { error: 400, message: 'over quota' } },
    { status: 0, body: null },
    { status: 200, body: { success: 0, remain: 9 } },
    { status: 200, body: { success: 0, remain: 9, not_valid: [posts[0]] } },
  ])('真实异常停止发送并报错 %#', async (error) => {
    const test = simulate(posts, empty, today, 10, error)
    const result = await test.done
    expect(result.failed).toBe(true)
    expect(result.summary.join(' ')).toContain('🔴')
    expect(test.calls).toHaveLength(1)
    expect(Object.keys(result.state.pending)).toHaveLength(47)
    expect(result.state.exhaustedOn).toBeUndefined()
  })
  it('校验额度日期，兼容旧状态', () => {
    const state = { version: 1, origin, engines: { baidu: empty } }
    expect(validateState(state, origin)).toEqual(state)
    expect(() => validateState({ ...state, engines: { baidu: { ...empty, exhaustedOn: 'bad' } } }, origin)).toThrow()
  })
})
