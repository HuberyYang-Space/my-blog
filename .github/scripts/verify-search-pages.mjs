import assert from 'node:assert/strict'
import { fingerprintPage } from '../../scripts/lib/search-snapshot.ts'
import { body, checkPages } from './check-search-pages.mjs'

const host = 'https://blog.huberyyang.site'
const home = `${host}/`
const post = `${host}/posts/demo`
const page = (url, text) => `<head><link rel="canonical" href="${url}"></head><main>${text}</main>`
const files = {
  [`${host}/sitemap.xml`]: `<urlset><url><loc>${home}</loc></url><url><loc>${post}</loc></url></urlset>`,
  [home]: page(home, 'a'),
  [post]: page(post, 'b'),
}
const snapshot = { version: 1, origin: host, pages: { [home]: fingerprintPage(files[home], home), [post]: fingerprintPage(files[post], post) } }

checkPages(snapshot, url => files[url])
assert.throws(() => checkPages(snapshot, url => url === post ? page(post, 'changed') : files[url]))
assert.throws(() => checkPages({ ...snapshot, pages: { [home]: snapshot.pages[home] } }, url => files[url]))

assert.throws(() => checkPages(snapshot, url => url.endsWith('sitemap.xml') ? files[url].replace(post, home) : files[url]))
assert.equal(body('page\n200'), 'page')
for (const status of [301, 302, 304, 401, 404, 500])
  assert.throws(() => body(`page\n${status}`))
