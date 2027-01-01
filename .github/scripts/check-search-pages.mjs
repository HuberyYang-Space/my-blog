import { execFileSync } from 'node:child_process'
import { readFileSync } from 'node:fs'
import process from 'node:process'
import { fileURLToPath } from 'node:url'
import { fingerprintPage, parseSitemapUrls, validateSnapshot } from '../../scripts/lib/search-snapshot.ts'

const host = 'https://blog.huberyyang.site'

export function checkPages(snapshot, read) {
  const { pages } = validateSnapshot(snapshot, host)
  const urls = parseSitemapUrls(read(`${host}/sitemap.xml`), host)
  // 回退后首页可能仍然相同，发送前只读核对每个公开页面的正文指纹。
  if (urls.length !== Object.keys(pages).length || !urls.every(url => Object.hasOwn(pages, url)))
    throw new Error('在役页面清单与快照不同，暂停通知')
  for (const url of urls) {
    if (fingerprintPage(read(url), url) !== pages[url])
      throw new Error('在役页面与快照不同，暂停通知')
  }
}

export function body(response) {
  if (!response.endsWith('\n200'))
    throw new Error('公开页面响应异常，暂停通知')
  return response.slice(0, -4)
}

if (fileURLToPath(import.meta.url) === process.argv[1]) {
  const snapshot = JSON.parse(readFileSync('.search/snapshot.json', 'utf8'))
  checkPages(snapshot, url => body(execFileSync('curl', [
    '-q',
    '--fail',
    '--silent',
    '--proto',
    '=https',
    '--max-time',
    '10',
    '--max-filesize',
    '4194304',
    '--write-out',
    '\n%{http_code}',
    '--',
    url,
  ], { encoding: 'utf8', env: { PATH: '/usr/bin:/bin' }, maxBuffer: 4194308 })))
}
