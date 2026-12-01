<template>
  <div class="app-shell" :class="{ 'is-collapsed': collapsed, 'is-drawer-open': drawerOpen }">
    <div v-if="drawerOpen" class="sidebar-backdrop" @click="closeDrawer"></div>

    <aside id="sidebar" class="sidebar" :class="{ 'is-collapsed': collapsed, 'is-open': drawerOpen }">
      <div class="sidebar-brand">
        <span class="brand-mark" aria-hidden="true">{{ brandInitial }}</span>
        <div class="brand-text">
          <h1 class="brand-name">{{ t('nav.companyName') }}</h1>
          <span class="brand-subtitle">{{ t('nav.subtitle') }}</span>
        </div>
        <button
          type="button"
          class="icon-btn drawer-close"
          :aria-label="t('nav.closeMenu')"
          @click="closeDrawer"
        >
          <svg class="icon" viewBox="0 0 20 20" aria-hidden="true"><path :d="icons.close" /></svg>
        </button>
      </div>

      <nav class="sidebar-nav" :aria-label="t('nav.primary')">
        <router-link
          v-for="item in navItems"
          :key="item.path"
          :to="item.path"
          class="nav-link"
          :class="{ active: route.path === item.path }"
          :aria-current="route.path === item.path ? 'page' : undefined"
          :title="collapsed ? t(item.labelKey) : undefined"
        >
          <svg class="icon" viewBox="0 0 20 20" aria-hidden="true"><path :d="icons[item.icon]" /></svg>
          <span class="nav-label">{{ t(item.labelKey) }}</span>
        </router-link>
      </nav>

      <div class="sidebar-footer">
        <LanguageSwitcher />
        <ProfileMenu
          @show-profile-details="showProfileDetails = true"
          @show-tasks="showTasks = true"
        />
        <button
          type="button"
          class="collapse-btn"
          :aria-label="collapsed ? t('nav.expand') : t('nav.collapse')"
          :aria-expanded="!collapsed"
          :title="collapsed ? t('nav.expand') : t('nav.collapse')"
          @click="toggleCollapsed"
        >
          <svg class="icon collapse-icon" viewBox="0 0 20 20" aria-hidden="true"><path :d="icons.chevronLeft" /></svg>
          <span class="nav-label">{{ t('nav.collapse') }}</span>
        </button>
      </div>
    </aside>

    <div class="content-column">
      <div class="mobile-bar">
        <button
          ref="menuButton"
          type="button"
          class="icon-btn"
          :aria-label="t('nav.openMenu')"
          aria-controls="sidebar"
          :aria-expanded="drawerOpen"
          @click="openDrawer"
        >
          <svg class="icon" viewBox="0 0 20 20" aria-hidden="true"><path :d="icons.menu" /></svg>
        </button>
        <span class="mobile-brand">{{ t('nav.companyName') }}</span>
      </div>

      <FilterBar />
      <main class="main-content">
        <router-view />
      </main>
    </div>

    <ProfileDetailsModal
      :is-open="showProfileDetails"
      @close="showProfileDetails = false"
    />

    <TasksModal
      :is-open="showTasks"
      :tasks="tasks"
      @close="showTasks = false"
      @add-task="addTask"
      @delete-task="deleteTask"
      @toggle-task="toggleTask"
    />
  </div>
</template>

<script>
import { ref, onMounted, onBeforeUnmount, computed, watch, nextTick } from 'vue'
import { useRoute } from 'vue-router'
import { api } from './api'
import { useAuth } from './composables/useAuth'
import { useI18n } from './composables/useI18n'
import FilterBar from './components/FilterBar.vue'
import ProfileMenu from './components/ProfileMenu.vue'
import ProfileDetailsModal from './components/ProfileDetailsModal.vue'
import TasksModal from './components/TasksModal.vue'
import LanguageSwitcher from './components/LanguageSwitcher.vue'

export default {
  name: 'App',
  components: {
    FilterBar,
    ProfileMenu,
    ProfileDetailsModal,
    TasksModal,
    LanguageSwitcher
  },
  setup() {
    const { currentUser } = useAuth()
    const { t } = useI18n()
    const route = useRoute()
    const showProfileDetails = ref(false)
    const showTasks = ref(false)
    const apiTasks = ref([])

    // Merge mock tasks from currentUser with API tasks
    const tasks = computed(() => {
      return [...currentUser.value.tasks, ...apiTasks.value]
    })

    const loadTasks = async () => {
      try {
        apiTasks.value = await api.getTasks()
      } catch (err) {
        console.error('Failed to load tasks:', err)
      }
    }

    const addTask = async (taskData) => {
      try {
        const newTask = await api.createTask(taskData)
        // Add new task to the beginning of the array
        apiTasks.value.unshift(newTask)
      } catch (err) {
        console.error('Failed to add task:', err)
      }
    }

    const deleteTask = async (taskId) => {
      try {
        // Check if it's a mock task (from currentUser)
        const isMockTask = currentUser.value.tasks.some(t => t.id === taskId)

        if (isMockTask) {
          // Remove from mock tasks
          const index = currentUser.value.tasks.findIndex(t => t.id === taskId)
          if (index !== -1) {
            currentUser.value.tasks.splice(index, 1)
          }
        } else {
          // Remove from API tasks
          await api.deleteTask(taskId)
          apiTasks.value = apiTasks.value.filter(t => t.id !== taskId)
        }
      } catch (err) {
        console.error('Failed to delete task:', err)
      }
    }

    const toggleTask = async (taskId) => {
      try {
        // Check if it's a mock task (from currentUser)
        const mockTask = currentUser.value.tasks.find(t => t.id === taskId)

        if (mockTask) {
          // Toggle mock task status
          mockTask.status = mockTask.status === 'pending' ? 'completed' : 'pending'
        } else {
          // Toggle API task
          const updatedTask = await api.toggleTask(taskId)
          const index = apiTasks.value.findIndex(t => t.id === taskId)
          if (index !== -1) {
            apiTasks.value[index] = updatedTask
          }
        }
      } catch (err) {
        console.error('Failed to toggle task:', err)
      }
    }

    const navItems = [
      { path: '/', labelKey: 'nav.overview', icon: 'grid' },
      { path: '/inventory', labelKey: 'nav.inventory', icon: 'box' },
      { path: '/orders', labelKey: 'nav.orders', icon: 'receipt' },
      { path: '/spending', labelKey: 'nav.finance', icon: 'wallet' },
      { path: '/demand', labelKey: 'nav.demandForecast', icon: 'trend' },
      { path: '/restocking', labelKey: 'nav.restocking', icon: 'refresh' },
      { path: '/reports', labelKey: 'nav.reports', icon: 'chart' }
    ]

    // 20x20 grid, stroke-only paths (stroke set in CSS)
    const icons = {
      grid: 'M3.5 3.5h5v5h-5z M11.5 3.5h5v5h-5z M3.5 11.5h5v5h-5z M11.5 11.5h5v5h-5z',
      box: 'M3 6.5L10 3l7 3.5v7L10 17l-7-3.5z M3 6.5l7 3.5 7-3.5 M10 10v7',
      receipt: 'M5 2.5h10v15l-2.5-1.5L10 17.5 7.5 16 5 17.5z M7.5 7h5 M7.5 10.5h5',
      wallet: 'M3 5.5A1.5 1.5 0 014.5 4H16v3 M3 5.5v9A1.5 1.5 0 004.5 16H17V7H4.5A1.5 1.5 0 013 5.5z M13.5 11.5h.01',
      trend: 'M2.5 14l5-5 3 3 7-7 M12.5 5h5v5',
      refresh: 'M16.5 10a6.5 6.5 0 01-11.3 4.4 M3.5 10a6.5 6.5 0 0111.3-4.4 M15 2.5v3.5h-3.5 M5 17.5V14h3.5',
      chart: 'M4 16.5V10 M10 16.5V4 M16 16.5v-9',
      menu: 'M3 5h14 M3 10h14 M3 15h14',
      close: 'M5 5l10 10 M15 5L5 15',
      chevronLeft: 'M12 5l-5 5 5 5'
    }

    const brandInitial = computed(() => t('nav.companyName').charAt(0))

    // Sidebar collapse (desktop), persisted
    const COLLAPSE_KEY = 'sidebar-collapsed'
    const readCollapsed = () => {
      try {
        return localStorage.getItem(COLLAPSE_KEY) === 'true'
      } catch (err) {
        return false
      }
    }
    const collapsed = ref(readCollapsed())
    const toggleCollapsed = () => {
      collapsed.value = !collapsed.value
      try {
        localStorage.setItem(COLLAPSE_KEY, String(collapsed.value))
      } catch (err) {
        // storage unavailable; keep in-memory state only
      }
    }

    // Mobile drawer (< 900px)
    const drawerOpen = ref(false)
    const menuButton = ref(null)
    const openDrawer = () => {
      drawerOpen.value = true
    }
    const closeDrawer = () => {
      if (!drawerOpen.value) return
      drawerOpen.value = false
      nextTick(() => menuButton.value && menuButton.value.focus())
    }
    const onKeydown = (event) => {
      if (event.key === 'Escape') closeDrawer()
    }
    const desktopQuery = window.matchMedia('(min-width: 900px)')
    const onBreakpoint = (event) => {
      if (event.matches) drawerOpen.value = false
    }

    watch(() => route.path, () => {
      closeDrawer()
    })

    onMounted(() => {
      loadTasks()
      window.addEventListener('keydown', onKeydown)
      desktopQuery.addEventListener('change', onBreakpoint)
    })

    onBeforeUnmount(() => {
      window.removeEventListener('keydown', onKeydown)
      desktopQuery.removeEventListener('change', onBreakpoint)
    })

    return {
      t,
      route,
      navItems,
      icons,
      brandInitial,
      collapsed,
      toggleCollapsed,
      drawerOpen,
      menuButton,
      openDrawer,
      closeDrawer,
      showProfileDetails,
      showTasks,
      tasks,
      addTask,
      deleteTask,
      toggleTask
    }
  }
}
</script>

<style>
:root {
  /* Neutrals (slate) */
  --color-bg: #f8fafc;
  --color-surface: #ffffff;
  --color-surface-muted: #f1f5f9;
  --color-border: #e2e8f0;
  --color-border-strong: #cbd5e1;
  --color-text: #0f172a;
  --color-text-muted: #64748b;

  /* Accent: active nav, primary buttons, links, focus ring */
  --color-accent: #4f46e5;
  --color-accent-soft: #eef2ff;

  /* Status */
  --color-success: #16a34a;  --color-success-soft: #f0fdf4;
  --color-info: #2563eb;     --color-info-soft: #eff6ff;
  --color-warning: #ca8a04;  --color-warning-soft: #fefce8;
  --color-danger: #dc2626;   --color-danger-soft: #fef2f2;

  /* Spacing: 4px base, use only these */
  --space-1: 0.25rem; --space-2: 0.5rem;  --space-3: 0.75rem; --space-4: 1rem;
  --space-5: 1.5rem;  --space-6: 2rem;    --space-7: 3rem;

  /* Type */
  --font-sans: 'Inter', system-ui, -apple-system, 'Segoe UI', sans-serif;
  --text-xs: 0.75rem; --text-sm: 0.875rem; --text-base: 0.9375rem;
  --text-lg: 1.125rem; --text-xl: 1.5rem; --text-2xl: 2rem;

  /* Shape and depth */
  --radius-sm: 6px; --radius-md: 10px; --radius-lg: 14px;
  --shadow-sm: 0 1px 2px rgba(15, 23, 42, 0.04);
  --shadow-md: 0 4px 12px rgba(15, 23, 42, 0.06);
  --focus-ring: 0 0 0 3px rgba(79, 70, 229, 0.25);

  /* Layout */
  --sidebar-width: 240px; --sidebar-width-collapsed: 64px; --content-max: 1400px;
}

* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: var(--font-sans);
  background: var(--color-bg);
  color: var(--color-text);
  font-size: var(--text-base);
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}

:focus-visible {
  outline: 2px solid var(--color-accent);
  outline-offset: 2px;
}

button:focus-visible,
select:focus-visible,
input:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

@media (prefers-reduced-motion: reduce) {
  *,
  *::before,
  *::after {
    transition-duration: 0.01ms !important;
    animation-duration: 0.01ms !important;
    scroll-behavior: auto !important;
  }
}

/* ---------- Layout shell ---------- */

.app-shell {
  display: grid;
  grid-template-columns: var(--sidebar-width) minmax(0, 1fr);
  min-height: 100vh;
  transition: grid-template-columns 150ms ease;
}

.app-shell.is-collapsed {
  grid-template-columns: var(--sidebar-width-collapsed) minmax(0, 1fr);
}

.sidebar {
  position: sticky;
  top: 0;
  height: 100vh;
  z-index: 100;
  display: flex;
  flex-direction: column;
  background: var(--color-surface);
  border-right: 1px solid var(--color-border);
}

.sidebar-brand {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  min-height: 64px;
  padding: var(--space-3) var(--space-4);
  border-bottom: 1px solid var(--color-border);
}

.brand-mark {
  flex-shrink: 0;
  width: 32px;
  height: 32px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: var(--radius-sm);
  background: var(--color-accent);
  color: #ffffff;
  font-size: var(--text-sm);
  font-weight: 600;
}

.brand-text {
  min-width: 0;
  flex: 1;
}

.brand-name {
  font-size: var(--text-base);
  font-weight: 600;
  letter-spacing: -0.01em;
  color: var(--color-text);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.brand-subtitle {
  display: block;
  font-size: var(--text-xs);
  color: var(--color-text-muted);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.sidebar-nav {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
  padding: var(--space-3);
  overflow-y: auto;
}

.nav-link,
.collapse-btn {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  height: 40px;
  padding: 0 var(--space-3);
  border: none;
  border-radius: var(--radius-sm);
  background: transparent;
  color: var(--color-text-muted);
  font-family: inherit;
  font-size: var(--text-sm);
  font-weight: 500;
  text-decoration: none;
  white-space: nowrap;
  cursor: pointer;
  transition: color 150ms ease, background-color 150ms ease, border-color 150ms ease;
}

.nav-link:hover,
.collapse-btn:hover {
  background: var(--color-surface-muted);
  color: var(--color-text);
}

.nav-link.active {
  background: var(--color-accent-soft);
  color: var(--color-accent);
  font-weight: 600;
}

.icon {
  width: 20px;
  height: 20px;
  flex-shrink: 0;
  fill: none;
  stroke: currentColor;
  stroke-width: 1.75;
  stroke-linecap: round;
  stroke-linejoin: round;
}

.sidebar-footer {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
  padding: var(--space-3);
  border-top: 1px solid var(--color-border);
}

.collapse-icon {
  transition: transform 150ms ease;
}

.icon-btn {
  width: 36px;
  height: 36px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  border: 1px solid var(--color-border);
  border-radius: var(--radius-sm);
  background: var(--color-surface);
  color: var(--color-text);
  cursor: pointer;
  transition: color 150ms ease, background-color 150ms ease, border-color 150ms ease;
}

.icon-btn:hover {
  background: var(--color-surface-muted);
}

.drawer-close,
.mobile-bar,
.sidebar-backdrop {
  display: none;
}

.content-column {
  min-width: 0;
  display: flex;
  flex-direction: column;
}

.main-content {
  flex: 1;
  width: 100%;
  max-width: var(--content-max);
  padding: var(--space-6);
}

/* Collapsed icon rail (desktop only) */
@media (min-width: 900px) {
  .sidebar.is-collapsed .brand-text,
  .sidebar.is-collapsed .nav-label {
    display: none;
  }

  .sidebar.is-collapsed .sidebar-brand {
    justify-content: center;
    padding: var(--space-3);
  }

  .sidebar.is-collapsed .nav-link,
  .sidebar.is-collapsed .collapse-btn {
    justify-content: center;
    padding: 0;
  }

  .sidebar.is-collapsed .collapse-icon {
    transform: rotate(180deg);
  }
}

/* Mobile: off-canvas drawer */
@media (max-width: 899px) {
  .app-shell,
  .app-shell.is-collapsed {
    grid-template-columns: minmax(0, 1fr);
  }

  .sidebar {
    position: fixed;
    top: 0;
    left: 0;
    bottom: 0;
    width: min(var(--sidebar-width), 85vw);
    z-index: 200;
    transform: translateX(-100%);
    visibility: hidden;
    box-shadow: var(--shadow-md);
    transition: transform 150ms ease, visibility 0s linear 150ms;
  }

  .sidebar.is-open {
    transform: translateX(0);
    visibility: visible;
    transition: transform 150ms ease;
  }

  .sidebar-backdrop {
    display: block;
    position: fixed;
    inset: 0;
    z-index: 200;
    background: rgba(15, 23, 42, 0.4);
  }

  .drawer-close,
  .mobile-bar {
    display: flex;
  }

  .collapse-btn {
    display: none;
  }

  .mobile-bar {
    position: sticky;
    top: 0;
    z-index: 95;
    align-items: center;
    gap: var(--space-3);
    height: 56px;
    padding: 0 var(--space-4);
    background: var(--color-surface);
    border-bottom: 1px solid var(--color-border);
  }

  .mobile-brand {
    font-size: var(--text-base);
    font-weight: 600;
    letter-spacing: -0.01em;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }

  .main-content {
    padding: var(--space-4);
  }
}

/* ---------- Shared components ---------- */

.page-header {
  margin-bottom: var(--space-6);
}

.page-header h2 {
  font-size: var(--text-2xl);
  font-weight: 600;
  letter-spacing: -0.02em;
  color: var(--color-text);
  margin-bottom: var(--space-1);
}

.page-header p {
  color: var(--color-text-muted);
  font-size: var(--text-base);
}

.card {
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  box-shadow: var(--shadow-sm);
  padding: var(--space-5);
  margin-bottom: var(--space-5);
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: var(--space-3);
  margin-bottom: var(--space-4);
  padding-bottom: var(--space-4);
  border-bottom: 1px solid var(--color-border);
}

.card-title {
  font-size: var(--text-lg);
  font-weight: 600;
  letter-spacing: -0.01em;
  color: var(--color-text);
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
  gap: var(--space-5);
  margin-bottom: var(--space-5);
}

.stat-card {
  --stat-dot: var(--color-border-strong);
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  box-shadow: var(--shadow-sm);
  padding: var(--space-5);
}

.stat-card.success { --stat-dot: var(--color-success); }
.stat-card.info { --stat-dot: var(--color-info); }
.stat-card.warning { --stat-dot: var(--color-warning); }
.stat-card.danger { --stat-dot: var(--color-danger); }

.stat-label {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  color: var(--color-text-muted);
  font-size: var(--text-sm);
  font-weight: 500;
  margin-bottom: var(--space-2);
}

.stat-label::before {
  content: '';
  width: 8px;
  height: 8px;
  flex-shrink: 0;
  border-radius: 50%;
  background: var(--stat-dot);
}

.stat-value {
  font-size: var(--text-xl);
  font-weight: 600;
  letter-spacing: -0.02em;
  color: var(--color-text);
  font-variant-numeric: tabular-nums;
}

.table-container {
  overflow-x: auto;
}

table {
  width: 100%;
  border-collapse: collapse;
}

thead {
  background: var(--color-surface-muted);
}

th {
  text-align: left;
  padding: var(--space-3) var(--space-4);
  font-size: var(--text-xs);
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: var(--color-text-muted);
  white-space: nowrap;
}

td {
  height: 48px;
  padding: var(--space-3) var(--space-4);
  border-top: 1px solid var(--color-border);
  color: var(--color-text);
  font-size: var(--text-sm);
}

th.num,
td.num {
  text-align: right;
  font-variant-numeric: tabular-nums;
}

tbody tr {
  transition: background-color 150ms ease;
}

tbody tr:hover {
  background: var(--color-surface-muted);
}

.badge {
  display: inline-block;
  padding: var(--space-1) var(--space-3);
  border-radius: 999px;
  background: var(--color-surface-muted);
  color: var(--color-text-muted);
  font-size: var(--text-xs);
  font-weight: 500;
  line-height: 1.4;
  white-space: nowrap;
}

.badge.success,
.badge.increasing {
  background: var(--color-success-soft);
  color: var(--color-success);
}

.badge.warning,
.badge.medium {
  background: var(--color-warning-soft);
  color: var(--color-warning);
}

.badge.danger,
.badge.decreasing,
.badge.high {
  background: var(--color-danger-soft);
  color: var(--color-danger);
}

.badge.info,
.badge.low {
  background: var(--color-info-soft);
  color: var(--color-info);
}

.badge.stable {
  background: var(--color-accent-soft);
  color: var(--color-accent);
}

.btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: var(--space-2);
  height: 36px;
  padding: 0 var(--space-4);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-sm);
  background: var(--color-surface);
  color: var(--color-text);
  font-family: inherit;
  font-size: var(--text-sm);
  font-weight: 500;
  cursor: pointer;
  transition: color 150ms ease, background-color 150ms ease, border-color 150ms ease;
}

.btn:hover:not(:disabled) {
  background: var(--color-surface-muted);
  border-color: var(--color-border-strong);
}

.btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.btn.btn-primary {
  background: var(--color-accent);
  border-color: var(--color-accent);
  color: #ffffff;
}

.btn.btn-primary:hover:not(:disabled) {
  background: #4338ca;
  border-color: #4338ca;
}

select,
input[type='text'],
input[type='search'],
input[type='number'],
input[type='date'] {
  height: 36px;
  padding: 0 var(--space-3);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-sm);
  background: var(--color-surface);
  color: var(--color-text);
  font-family: inherit;
  font-size: var(--text-sm);
  transition: color 150ms ease, background-color 150ms ease, border-color 150ms ease;
}

select:focus,
input[type='text']:focus,
input[type='search']:focus,
input[type='number']:focus,
input[type='date']:focus {
  outline: none;
  border-color: var(--color-accent);
  box-shadow: var(--focus-ring);
}

.loading {
  text-align: center;
  padding: var(--space-7);
  color: var(--color-text-muted);
  font-size: var(--text-base);
}

.error {
  background: var(--color-danger-soft);
  border: 1px solid var(--color-danger);
  color: var(--color-danger);
  padding: var(--space-4);
  border-radius: var(--radius-sm);
  margin: var(--space-4) 0;
  font-size: var(--text-base);
}
</style>
