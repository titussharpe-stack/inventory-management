<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.description') }}</p>
    </div>

    <div class="card budget-card">
      <div class="budget-label">{{ t('restocking.budget') }}</div>
      <div class="budget-readout">{{ formatMoney(budget) }}</div>
      <input
        v-model.number="budget"
        class="budget-slider"
        type="range"
        min="0"
        max="500000"
        step="5000"
        :aria-label="t('restocking.budget')"
      />
      <div class="budget-hint">{{ t('restocking.budgetHint') }}</div>
    </div>

    <div v-if="orderSuccess" class="success-message">{{ orderSuccess }}</div>
    <div v-if="orderError" class="error">{{ orderError }}</div>
    <div v-if="error" class="error">{{ error }}</div>

    <div class="stats-grid">
      <div class="stat-card">
        <div class="stat-label">{{ t('restocking.totalCost') }}</div>
        <div class="stat-value">{{ formatMoney(totalCost) }}</div>
      </div>
      <div class="stat-card success">
        <div class="stat-label">{{ t('restocking.remainingBudget') }}</div>
        <div class="stat-value">{{ formatMoney(remainingBudget) }}</div>
      </div>
      <div class="stat-card info">
        <div class="stat-label">{{ t('restocking.itemsRecommended') }}</div>
        <div class="stat-value">{{ lines.length }}</div>
      </div>
      <div class="stat-card warning">
        <div class="stat-label">{{ t('restocking.longestLeadTime') }}</div>
        <div class="stat-value">{{ t('restocking.days', { count: longestLeadTime }) }}</div>
      </div>
    </div>

    <div class="card">
      <div class="card-header">
        <h3 class="card-title">{{ t('restocking.recommendations') }} ({{ lines.length }})</h3>
        <button
          type="button"
          class="btn btn-primary"
          :disabled="lines.length === 0 || submitting"
          @click="placeOrder"
        >
          {{ submitting ? t('restocking.placing') : t('restocking.placeOrder') }}
        </button>
      </div>

      <div v-if="loading && !loaded" class="loading">{{ t('common.loading') }}</div>
      <div v-else-if="lines.length === 0" class="empty-state">{{ t('restocking.empty') }}</div>
      <div v-else class="table-container">
        <table>
          <thead>
            <tr>
              <th>{{ t('restocking.table.sku') }}</th>
              <th>{{ t('restocking.table.product') }}</th>
              <th>{{ t('restocking.table.category') }}</th>
              <th>{{ t('restocking.table.trend') }}</th>
              <th class="num">{{ t('restocking.table.shortfall') }}</th>
              <th class="num">{{ t('restocking.table.quantity') }}</th>
              <th class="num">{{ t('restocking.table.unitCost') }}</th>
              <th class="num">{{ t('restocking.table.lineCost') }}</th>
              <th class="num">{{ t('restocking.table.leadTime') }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="line in lines" :key="line.sku">
              <td><strong>{{ line.sku }}</strong></td>
              <td>{{ translateProductName(line.name) }}</td>
              <td>{{ line.category }}</td>
              <td>
                <span :class="['badge', line.trend]">{{ trendLabel(line.trend) }}</span>
              </td>
              <td class="num">{{ line.shortfall.toLocaleString() }}</td>
              <td class="num">{{ line.quantity.toLocaleString() }}</td>
              <td class="num">{{ formatMoney(line.unit_cost) }}</td>
              <td class="num"><strong>{{ formatMoney(line.line_cost) }}</strong></td>
              <td class="num">{{ t('restocking.days', { count: line.lead_time_days }) }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, computed, watch, onMounted, onBeforeUnmount } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'
import { formatCurrency } from '../utils/currency'

export default {
  name: 'Restocking',
  setup() {
    const { t, currentCurrency, currentLocale, translateProductName } = useI18n()

    const budget = ref(100000)
    const lines = ref([])
    const totalCost = ref(0)
    const remainingBudget = ref(0)
    const loading = ref(false)
    const loaded = ref(false)
    const error = ref(null)
    const submitting = ref(false)
    const orderError = ref(null)
    const orderSuccess = ref(null)

    let debounceTimer = null
    let requestSeq = 0

    const formatMoney = (value) => formatCurrency(Number(value) || 0, currentCurrency.value)

    const longestLeadTime = computed(() =>
      lines.value.reduce((max, l) => Math.max(max, l.lead_time_days || 0), 0)
    )

    const trendLabel = (trend) => {
      const key = `trends.${trend}`
      const label = t(key)
      return label === key ? trend : label
    }

    const formatDate = (dateString) => {
      const date = new Date(dateString)
      if (isNaN(date.getTime())) return dateString
      const locale = currentLocale.value === 'ja' ? 'ja-JP' : 'en-US'
      return date.toLocaleDateString(locale, { year: 'numeric', month: 'short', day: 'numeric' })
    }

    const loadRecommendations = async () => {
      const seq = ++requestSeq
      loading.value = true
      error.value = null
      try {
        const data = await api.getRestockRecommendations(budget.value)
        if (seq !== requestSeq) return
        lines.value = data.lines || []
        totalCost.value = data.total_cost
        remainingBudget.value = data.remaining_budget
        loaded.value = true
      } catch (err) {
        if (seq !== requestSeq) return
        error.value = t('restocking.loadError')
        console.error('Failed to load recommendations:', err)
      } finally {
        if (seq === requestSeq) loading.value = false
      }
    }

    watch(budget, () => {
      clearTimeout(debounceTimer)
      debounceTimer = setTimeout(loadRecommendations, 250)
    })

    const placeOrder = async () => {
      if (submitting.value || lines.value.length === 0) return
      submitting.value = true
      orderError.value = null
      orderSuccess.value = null
      try {
        const order = await api.createRestockOrder({ budget: budget.value })
        orderSuccess.value = t('restocking.orderSuccess', {
          orderNumber: order.order_number,
          date: formatDate(order.expected_delivery)
        })
        clearTimeout(debounceTimer)
        await loadRecommendations()
      } catch (err) {
        const detail = err.response?.data?.detail
        orderError.value = typeof detail === 'string'
          ? detail
          : (detail ? JSON.stringify(detail) : t('restocking.orderError'))
      } finally {
        submitting.value = false
      }
    }

    onMounted(loadRecommendations)
    onBeforeUnmount(() => clearTimeout(debounceTimer))

    return {
      t,
      budget,
      lines,
      totalCost,
      remainingBudget,
      loading,
      loaded,
      error,
      submitting,
      orderError,
      orderSuccess,
      longestLeadTime,
      formatMoney,
      trendLabel,
      placeOrder,
      translateProductName
    }
  }
}
</script>

<style scoped>
.budget-card {
  min-width: 0;
}

.budget-label {
  font-size: var(--text-sm);
  color: var(--color-text-muted);
  font-weight: 500;
}

.budget-readout {
  font-size: var(--text-2xl);
  font-weight: 600;
  letter-spacing: -0.02em;
  font-variant-numeric: tabular-nums;
  color: var(--color-text);
  margin: var(--space-1) 0 var(--space-4);
}

.budget-slider {
  width: 100%;
  accent-color: var(--color-accent);
}

.budget-hint {
  margin-top: var(--space-2);
  font-size: var(--text-xs);
  color: var(--color-text-muted);
}

.success-message {
  background: var(--color-success-soft);
  border: 1px solid var(--color-success);
  color: var(--color-success);
  border-radius: var(--radius-sm);
  padding: var(--space-4);
  margin-bottom: var(--space-4);
  font-size: var(--text-base);
}

.empty-state {
  padding: var(--space-6);
  text-align: center;
  color: var(--color-text-muted);
}

.card-header {
  flex-wrap: wrap;
}

table {
  min-width: 720px;
}
</style>
