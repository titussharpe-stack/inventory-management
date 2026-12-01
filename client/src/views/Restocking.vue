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
          class="place-order-btn"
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
  padding: 1.5rem;
  margin-bottom: 1.5rem;
}

.budget-label {
  font-size: 0.875rem;
  color: #64748b;
  font-weight: 500;
}

.budget-readout {
  font-size: 2.5rem;
  font-weight: 700;
  color: #0f172a;
  margin: 0.25rem 0 1rem;
}

.budget-slider {
  width: 100%;
  accent-color: #0f172a;
}

.budget-hint {
  margin-top: 0.5rem;
  font-size: 0.813rem;
  color: #64748b;
}

.place-order-btn {
  background: #0f172a;
  color: white;
  border: none;
  border-radius: 6px;
  padding: 0.5rem 1.25rem;
  font-size: 0.875rem;
  font-weight: 500;
  cursor: pointer;
}

.place-order-btn:hover:not(:disabled) {
  background: #1e293b;
}

.place-order-btn:disabled {
  background: #cbd5e1;
  cursor: not-allowed;
}

.success-message {
  background: #f0fdf4;
  border: 1px solid #bbf7d0;
  color: #166534;
  border-radius: 8px;
  padding: 0.75rem 1rem;
  margin-bottom: 1rem;
}

.empty-state {
  padding: 2rem;
  text-align: center;
  color: #64748b;
}

.num {
  text-align: right;
}
</style>
