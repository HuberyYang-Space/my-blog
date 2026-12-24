import manifest from '../../public/pwa-b00/manifest.json'

// 换标时连同清单和相对路径图标一起换目录，避免新旧资源混用。
const base = '/pwa-b00'

// 竖屏逻辑宽高与像素比。414 × 896 同时有 2x 和 3x 设备。
const screens = [
  [1024, 1366, 2],
  [834, 1194, 2],
  [768, 1024, 2],
  [820, 1180, 2],
  [834, 1112, 2],
  [810, 1080, 2],
  [744, 1133, 2],
  [440, 956, 3],
  [402, 874, 3],
  [420, 912, 3],
  [430, 932, 3],
  [393, 852, 3],
  [390, 844, 3],
  [428, 926, 3],
  [375, 812, 3],
  [414, 896, 3],
  [414, 896, 2],
  [414, 736, 3],
  [375, 667, 2],
  [320, 568, 2],
] as const

export const pwaMeta = [
  { name: 'apple-mobile-web-app-title', content: manifest.short_name },
  { name: 'apple-mobile-web-app-capable', content: 'yes' },
  { name: 'mobile-web-app-capable', content: 'yes' },
  { name: 'theme-color', content: manifest.theme_color },
]

export const pwaLinks = [
  { rel: 'icon', type: 'image/svg+xml', href: `${base}/favicon.svg` },
  { rel: 'manifest', href: `${base}/manifest.json` },
  { rel: 'apple-touch-icon', sizes: '180x180', href: `${base}/apple-touch-icon.png` },
  ...screens.flatMap(([w, h, ratio]) => ['portrait', 'landscape'].map((direction) => {
    const width = (direction === 'portrait' ? w : h) * ratio
    const height = (direction === 'portrait' ? h : w) * ratio
    return {
      rel: 'apple-touch-startup-image' as const,
      href: `${base}/startup-${width}x${height}.png`,
      media: `screen and (device-width: ${w}px) and (device-height: ${h}px) and (-webkit-device-pixel-ratio: ${ratio}) and (orientation: ${direction})`,
    }
  })),
] as const
