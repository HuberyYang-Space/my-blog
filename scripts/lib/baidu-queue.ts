import type { SearchSnapshot } from './search-snapshot.ts'
import type { EngineState } from './search-submission.ts'
import { advanceState, baiduDiagnostic, classifyBaidu } from './search-submission.ts'

interface BaiduQueue {
  urls: string[]
  state: EngineState
  snapshot: SearchSnapshot
  now: Date
  send: (urls: string[]) => Promise<{ status: number, body: unknown }>
  save: (state: EngineState) => Promise<void>
}

function orderUrls(urls: string[], state: EngineState): string[] {
  // 旧状态没有发文日期，按首次进入待提交队列的顺序识别近期积压。
  const arrival = new Map(Object.keys(state.pending).map((url, i) => [url, i]))
  function priority(url: string) {
    const path = new URL(url).pathname
    if (path.startsWith('/posts/'))
      return Object.hasOwn(state.baseline, url) ? 1 : 0
    return path === '/' ? 2 : path.startsWith('/tags/') ? 3 : 4
  }
  return [...urls].sort((a, b) => priority(a) - priority(b)
    || (arrival.get(b) ?? arrival.size) - (arrival.get(a) ?? arrival.size))
}

export async function runBaiduQueue({ urls, state, snapshot, now, send, save }: BaiduQueue) {
  const day = new Intl.DateTimeFormat('sv-SE', { timeZone: 'Asia/Shanghai' }).format(now)
  const queue = orderUrls(urls, state)
  const summary: string[] = []
  let current = advanceState(state, snapshot, { accepted: [], failed: [], pending: urls })
  // 额度可能被控制台或其他任务消耗。只缓存当天耗尽的事实，每次有余额时重新探测。
  let remaining: number | undefined = current.exhaustedOn === day ? 0 : undefined
  let accepted = 0
  let rejected = 0
  let offset = 0
  await save(current)
  while (offset < queue.length && remaining !== 0) {
    const batch = queue.slice(offset, offset + Math.min(remaining ?? 1, 2000))
    const { status, body } = await send(batch)
    const result = classifyBaidu(status, body, batch)
    const { code, reason } = baiduDiagnostic(status, body)
    const quota = status === 400 && code === 400 && reason === 'over quota'
    const outcome = result.remaining === undefined ? reason : result.failed.length ? '部分拒绝' : '成功'
    remaining = quota ? 0 : result.remaining
    summary.push(`baidu: 请求 ${batch.length} 条，HTTP ${status}，业务码 ${code ?? '-'}，${outcome}，已接收 ${result.accepted.length} 条，剩余额度 ${result.remaining ?? '未知'}`)
    current = advanceState(current, snapshot, result)
    accepted += result.accepted.length
    offset += batch.length
    if (!quota)
      rejected += result.failed.length
    if (remaining === 0)
      current.exhaustedOn = day
    else
      delete current.exhaustedOn
    await save(current)
    if (rejected)
      break
  }
  const queued = queue.length - accepted
  const failed = rejected > 0
  const label = failed ? '🔴 提交异常' : queued ? '🟡 今日额度不足，次日续传' : '🟢 提交完成'
  summary.push(`baidu: ${label}，已接收 ${accepted}，失败或未确认 ${rejected}，队列剩余 ${queued}`)
  return { state: current, summary, failed }
}
