<script setup lang="ts">
import BookshelfLogo from '~/components/WorkLogo/Bookshelf.vue'
import EqualsLogo from '~/components/WorkLogo/Equals.vue'
import FitnessLogo from '~/components/WorkLogo/Fitness.vue'
import FlexLogo from '~/components/WorkLogo/Flex.vue'
import ForestLogo from '~/components/WorkLogo/Forest.vue'
import HomeLogo from '~/components/WorkLogo/Home.vue'
import MusicLogo from '~/components/WorkLogo/Music.vue'
import PracticeLogo from '~/components/WorkLogo/Practice.vue'
import WeeklyLogo from '~/components/WorkLogo/Weekly.vue'

const works = [
  { href: 'https://react.huberyyang.site/', label: '主页', logo: HomeLogo },
  { href: 'https://ai.huberyyang.site/', label: 'AI 周报', logo: WeeklyLogo },
  { href: 'https://books.huberyyang.site/', label: '书架', logo: BookshelfLogo },
  { href: 'https://flex.huberyyang.site/', label: 'Flex 游乐场', logo: FlexLogo },
  { href: 'https://jsequals.huberyyang.site/', label: 'equals-demo', logo: EqualsLogo },
  { href: 'https://fitness.huberyyang.site/', label: '健身管理', logo: FitnessLogo },
  { href: 'https://music.huberyyang.site/', label: '音乐', logo: MusicLogo },
  { href: 'https://forest.huberyyang.site/', label: '前端森林', logo: ForestLogo },
  { href: 'https://projects.huberyyang.site/day01', label: '50practice · Vue 3', logo: PracticeLogo },
]
</script>

<template>
  <nav aria-label="作品链接" class="about-works">
    <a
      v-for="{ href, label, logo } in works"
      :key="href"
      class="work-link"
      :href="href"
      target="_blank"
      rel="noreferrer"
    >
      <component :is="logo" class="work-logo" aria-hidden="true" />
      <span class="highlighter">{{ label }}</span>
    </a>
  </nav>
</template>

<style>
.about-works {
  display: flex;
  flex-wrap: wrap;
  gap: 2px min(1rem, 4vw);
  margin-top: 1rem;
  font-size: 1rem;
  line-height: 1.4;
}

.work-link {
  display: flex;
  flex: none;
  align-items: center;
  gap: 4px;
  min-height: 28px;
  white-space: nowrap;
  transition: color 160ms ease;
}

.work-logo {
  width: 20px;
  height: 20px;
  transform-origin: 50% 80%;
}

/* 只为站名画线和底纹，整个图文链接都能触发反馈。 */
.work-link .highlighter {
  --c-marker-ratio: 17%;
  --work-underline: color-mix(in srgb, currentColor 44%, transparent);

  border-color: var(--work-underline);
  transition:
    background-size 180ms ease,
    border-color 180ms ease;
}

.work-link:is(:hover, :focus-visible, :active) {
  color: var(--c-primary);
}

.work-link:is(:hover, :focus-visible, :active) .highlighter {
  background-size: 100% 58%;
  border-color: currentColor;
}

.work-link:focus-visible {
  outline-offset: 3px;
  border-radius: 4px;
}

@media (pointer: coarse) {
  .about-works {
    margin-top: 10px;
    row-gap: 0;
  }

  .work-link {
    min-height: 44px;
  }
}

@media (prefers-reduced-motion: no-preference) {
  .work-logo {
    transition: transform 260ms cubic-bezier(0.2, 0.77, 0.27, 1.32);
  }

  .work-link:is(:hover, :focus-visible) .work-logo {
    transform: translateY(-2px) rotate(-7deg) scale(1.13);
  }

  .work-link:is(:hover, :focus-visible) .work-eye {
    transform-box: fill-box;
    transform-origin: center;
    animation: work-blink 290ms 65ms ease-in-out;
  }

  .work-link:active .work-logo {
    transform: scale(0.94);
    transition-duration: 85ms;
  }
}

/* 触屏轻点可能留下模拟的悬停状态，松手后仍要恢复原样。 */
@media (hover: none) {
  .work-link:hover:not(:focus-visible, :active) {
    color: inherit;

    .highlighter {
      border-color: var(--work-underline);
      background-size: 100% 0%;
    }

    .work-logo {
      transform: none;
    }

    .work-eye {
      animation: none;
    }
  }
}

@media (prefers-reduced-motion: reduce) {
  .about-works .work-link,
  .about-works .work-link * {
    transition-property: none;
  }
}

@keyframes work-blink {
  0%,
  75%,
  100% {
    transform: scaleY(1);
  }

  36%,
  45% {
    transform: scaleY(0.14);
  }
}
</style>
