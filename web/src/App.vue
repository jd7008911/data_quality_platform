<template>
  <div class="app">
    <nav class="sidebar">
      <div class="sidebar-brand">
        <h2>DQ Platform</h2>
      </div>
      <ul class="nav-links">
        <li v-for="link in links" :key="link.to">
          <router-link :to="link.to" active-class="active">
            <span class="icon">{{ link.icon }}</span>
            {{ link.label }}
          </router-link>
        </li>
      </ul>
      <div class="sidebar-footer">
        <span class="health-dot" :class="healthOk ? 'green' : 'red'"></span>
        API {{ healthOk ? 'Connected' : 'Disconnected' }}
      </div>
    </nav>
    <main class="content">
      <router-view />
    </main>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import healthApi from './api/health'

interface NavLink {
  to: string
  label: string
  icon: string
}

const links: NavLink[] = [
  { to: '/', label: 'Dashboard', icon: '📊' },
  { to: '/pipelines', label: 'Pipelines', icon: '🔄' },
  { to: '/quality', label: 'Quality Rules', icon: '✅' },
  { to: '/contracts', label: 'Contracts', icon: '📋' },
  { to: '/lineage', label: 'Lineage', icon: '🔗' },
  { to: '/variance', label: 'Variance', icon: '📈' },
]

const healthOk = ref<boolean>(false)

onMounted(async () => {
  try {
    const { data } = await healthApi.check()
    healthOk.value = data.status === 'healthy'
  } catch {
    healthOk.value = false
  }
})
</script>

<style>
* { margin: 0; padding: 0; box-sizing: border-box; }
:root {
  --bg: #0f1117;
  --sidebar: #161822;
  --card: #1c1e2e;
  --border: #2a2d3e;
  --text: #e1e4ed;
  --muted: #8b8fa3;
  --primary: #6366f1;
  --primary-hover: #818cf8;
  --green: #22c55e;
  --red: #ef4444;
  --yellow: #eab308;
  --blue: #3b82f6;
}
body { font-family: 'Inter', -apple-system, sans-serif; background: var(--bg); color: var(--text); }
.app { display: flex; min-height: 100vh; }
.sidebar {
  width: 240px; background: var(--sidebar); border-right: 1px solid var(--border);
  display: flex; flex-direction: column; position: fixed; height: 100vh;
}
.sidebar-brand { padding: 24px 20px; border-bottom: 1px solid var(--border); }
.sidebar-brand h2 { font-size: 18px; font-weight: 700; color: var(--primary); }
.nav-links { list-style: none; padding: 12px 0; flex: 1; }
.nav-links li a {
  display: flex; align-items: center; gap: 10px;
  padding: 10px 20px; color: var(--muted); text-decoration: none;
  font-size: 14px; transition: all .15s;
}
.nav-links li a:hover { color: var(--text); background: rgba(99,102,241,.08); }
.nav-links li a.active { color: var(--primary); background: rgba(99,102,241,.12); border-right: 2px solid var(--primary); }
.icon { font-size: 16px; width: 20px; text-align: center; }
.sidebar-footer {
  padding: 16px 20px; border-top: 1px solid var(--border);
  font-size: 12px; color: var(--muted); display: flex; align-items: center; gap: 8px;
}
.health-dot { width: 8px; height: 8px; border-radius: 50%; }
.health-dot.green { background: var(--green); }
.health-dot.red { background: var(--red); }
.content { margin-left: 240px; flex: 1; padding: 32px; min-width: 0; }
</style>
