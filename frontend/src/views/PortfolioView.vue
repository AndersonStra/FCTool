<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { usePortfolioStore } from '../stores/portfolio'

const store = usePortfolioStore()
const showImport = ref(false)
const importForm = ref({
  holdings: [{ stock_code: '', stock_name: '', market: 'HK' as const, currency: 'HKD' as const, quantity: 0, avg_cost: 0, total_cost: 0 }],
  cash: [] as { currency: string; amount: number; type: string; date: string; notes: string }[],
})

onMounted(() => store.refresh())

function addHoldingRow() {
  importForm.value.holdings.push({ stock_code: '', stock_name: '', market: 'HK', currency: 'HKD', quantity: 0, avg_cost: 0, total_cost: 0 })
}

function removeHoldingRow(i: number) {
  importForm.value.holdings.splice(i, 1)
}

function autoCalc(i: number) {
  const h = importForm.value.holdings[i]
  if (h.quantity && h.avg_cost) {
    h.total_cost = h.quantity * h.avg_cost
  }
}

async function doImport() {
  await store.importHoldings(importForm.value)
  showImport.value = false
}

function formatNum(n: number | null | undefined, decimals = 2): string {
  if (n == null) return '--'
  return n.toLocaleString('zh-CN', { minimumFractionDigits: decimals, maximumFractionDigits: decimals })
}
</script>

<template>
  <div class="portfolio-view">
    <!-- Summary Card -->
    <div class="summary-card" v-if="store.summary">
      <div class="total-row">
        <span class="total-label">总资产</span>
        <span class="total-value">{{ formatNum(store.summary.total_assets_base) }} {{ store.summary.base_currency }}</span>
      </div>
      <div class="currency-rows">
        <div v-for="(v, cur) in store.summary.holdings_by_currency" :key="cur" class="currency-row">
          <span class="cur-label">{{ cur }}</span>
          <span class="cur-value">{{ formatNum(v.total) }}</span>
          <span class="cur-detail">股票 {{ formatNum(v.market_value) }} + 现金 {{ formatNum(v.cash) }}</span>
        </div>
      </div>
      <div class="rate-row">
        <span v-for="(rate, cur) in store.summary.exchange_rates" :key="cur" class="rate-item">
          {{ cur }}/{{ store.summary.base_currency }}: {{ rate.toFixed(4) }}
        </span>
      </div>
    </div>

    <!-- Holdings List -->
    <div class="holdings-section">
      <h3>持仓明细</h3>
      <div v-if="store.holdings.length === 0" class="empty">暂无持仓，点击下方导入</div>
      <div v-for="h in store.holdings" :key="h.id" class="holding-card">
        <div class="holding-head">
          <span class="stock-name">{{ h.stock_name }}</span>
          <span class="stock-code">{{ h.stock_code }}.{{ h.market }}</span>
        </div>
        <div class="holding-body">
          <div class="hold-row">
            <span>持仓 {{ h.quantity }} 股</span>
            <span>成本 {{ formatNum(h.avg_cost) }} {{ h.currency }}</span>
          </div>
          <div class="hold-row">
            <span>现价 {{ formatNum(h.current_price) }} {{ h.currency }}</span>
            <span :class="(h.pnl ?? 0) >= 0 ? 'positive' : 'negative'">
              浮盈 {{ formatNum(h.pnl) }} ({{ formatNum(h.pnl_pct) }}%)
            </span>
          </div>
          <div v-if="h.position_pct != null" class="position-bar-wrapper">
            <div class="position-bar">
              <div class="position-fill" :style="{ width: Math.min(h.position_pct, 100) + '%' }"></div>
            </div>
            <span class="position-pct">仓位 {{ h.position_pct.toFixed(1) }}%</span>
          </div>
        </div>
      </div>
    </div>

    <button class="btn-primary" @click="showImport = !showImport">
      {{ showImport ? '取消' : '+ 导入初始持仓' }}
    </button>

    <!-- Import Form -->
    <div v-if="showImport" class="import-form">
      <h3>导入持仓</h3>
      <div v-for="(h, i) in importForm.holdings" :key="i" class="import-row">
        <input v-model="h.stock_code" placeholder="代码" class="input-sm" />
        <input v-model="h.stock_name" placeholder="名称" class="input-sm" />
        <select v-model="h.market" class="input-sm">
          <option value="A">A股</option>
          <option value="HK">港股</option>
          <option value="US">美股</option>
        </select>
        <select v-model="h.currency" class="input-sm">
          <option value="CNY">CNY</option>
          <option value="HKD">HKD</option>
          <option value="USD">USD</option>
        </select>
        <input v-model.number="h.quantity" placeholder="数量" class="input-sm" type="number" />
        <input v-model.number="h.avg_cost" placeholder="成本价" class="input-sm" type="number" @change="autoCalc(i)" />
        <button @click="removeHoldingRow(i)" class="btn-sm">删除</button>
      </div>
      <div class="import-actions">
        <button @click="addHoldingRow" class="btn-secondary">+ 添加行</button>
        <button @click="doImport" class="btn-primary">确认导入</button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.portfolio-view {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.summary-card {
  background: #1a1a1a;
  border-radius: 12px;
  padding: 16px;
}

.total-row {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  margin-bottom: 12px;
}

.total-label { font-size: 13px; color: #888; }
.total-value { font-size: 24px; font-weight: 700; color: #fff; }

.currency-rows { display: flex; flex-direction: column; gap: 4px; margin-bottom: 8px; }
.currency-row { display: flex; gap: 8px; font-size: 13px; }
.cur-label { color: #4fc3f7; min-width: 32px; }
.cur-value { color: #ccc; min-width: 100px; }
.cur-detail { color: #666; font-size: 12px; }

.rate-row { display: flex; gap: 12px; font-size: 11px; }
.rate-item { color: #555; }

.holdings-section h3 { font-size: 15px; margin-bottom: 8px; color: #aaa; }
.empty { color: #555; text-align: center; padding: 32px 0; }

.holding-card {
  background: #1a1a1a;
  border-radius: 10px;
  padding: 12px;
  margin-bottom: 8px;
}

.holding-head {
  display: flex;
  justify-content: space-between;
  margin-bottom: 8px;
}
.stock-name { font-weight: 600; color: #e0e0e0; }
.stock-code { color: #666; font-size: 13px; }

.holding-body { display: flex; flex-direction: column; gap: 4px; }
.hold-row { display: flex; justify-content: space-between; font-size: 13px; color: #aaa; }
.positive { color: #4caf50; }
.negative { color: #f44336; }

.position-bar-wrapper { display: flex; align-items: center; gap: 8px; margin-top: 4px; }
.position-bar { flex: 1; height: 4px; background: #333; border-radius: 2px; overflow: hidden; }
.position-fill { height: 100%; background: #4fc3f7; border-radius: 2px; transition: width 0.3s; }
.position-pct { font-size: 11px; color: #666; }

.btn-primary {
  width: 100%;
  padding: 12px;
  background: #4fc3f7;
  color: #0f0f0f;
  border: none;
  border-radius: 8px;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
}
.btn-secondary {
  padding: 8px 16px;
  background: #333;
  color: #ccc;
  border: none;
  border-radius: 6px;
  font-size: 13px;
  cursor: pointer;
}
.btn-sm {
  padding: 4px 8px;
  background: #f44336;
  color: #fff;
  border: none;
  border-radius: 4px;
  font-size: 12px;
  cursor: pointer;
}

.import-form {
  background: #1a1a1a;
  border-radius: 10px;
  padding: 16px;
}
.import-form h3 { margin-bottom: 12px; }
.import-row {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-bottom: 8px;
  align-items: center;
}
.input-sm {
  background: #0f0f0f;
  border: 1px solid #333;
  color: #e0e0e0;
  padding: 6px 8px;
  border-radius: 4px;
  font-size: 12px;
  width: 70px;
}
.import-actions { display: flex; gap: 8px; margin-top: 8px; }
</style>
