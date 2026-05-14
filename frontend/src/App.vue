<script setup lang="ts">
import { useRoute } from 'vue-router'
import { computed } from 'vue'

const route = useRoute()
const activeTab = computed(() => route.path)

const tabs = [
  { path: '/portfolio', label: '持仓', icon: '📊' },
  { path: '/transactions', label: '交易', icon: '📝' },
  { path: '/ai', label: 'AI', icon: '🤖' },
  { path: '/settings', label: '设置', icon: '⚙️' },
]
</script>

<template>
  <div class="app">
    <header class="app-header">
      <h1>FCAgent</h1>
      <span class="subtitle">AI 投资助手</span>
    </header>
    <main class="app-main">
      <router-view />
    </main>
    <nav class="app-nav">
      <router-link
        v-for="tab in tabs"
        :key="tab.path"
        :to="tab.path"
        class="nav-item"
        :class="{ active: activeTab === tab.path }"
      >
        <span class="nav-icon">{{ tab.icon }}</span>
        <span class="nav-label">{{ tab.label }}</span>
      </router-link>
    </nav>
  </div>
</template>

<style>
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
  background: #0f0f0f;
  color: #e0e0e0;
  height: 100vh;
  overflow: hidden;
}

#app {
  height: 100vh;
}

.app {
  display: flex;
  flex-direction: column;
  height: 100vh;
  max-width: 480px;
  margin: 0 auto;
}

.app-header {
  padding: 16px 20px 8px;
  display: flex;
  align-items: baseline;
  gap: 10px;
  border-bottom: 1px solid #1a1a1a;
}

.app-header h1 {
  font-size: 20px;
  font-weight: 700;
  color: #fff;
}

.subtitle {
  font-size: 13px;
  color: #666;
}

.app-main {
  flex: 1;
  overflow-y: auto;
  padding: 16px 20px;
}

.app-nav {
  display: flex;
  border-top: 1px solid #1a1a1a;
  padding: 6px 0;
  background: #0f0f0f;
}

.nav-item {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 8px 0;
  text-decoration: none;
  color: #666;
  font-size: 11px;
  gap: 3px;
  transition: color 0.2s;
}

.nav-item.active {
  color: #4fc3f7;
}

.nav-icon {
  font-size: 20px;
}
</style>
