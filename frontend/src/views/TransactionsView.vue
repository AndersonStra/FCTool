<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useTransactionStore } from '../stores/transactions'
import { usePortfolioStore } from '../stores/portfolio'

const txStore = useTransactionStore()
const portfolioStore = usePortfolioStore()
const page = ref(1)

const filterMarket = ref('')
const filterKeyword = ref('')

const showForm = ref(false)
const editingId = ref<number | null>(null)
const form = ref({
  trade_date: new Date().toISOString().slice(0, 10),
  stock_code: '', stock_name: '', market: 'HK' as const, currency: 'HKD' as const,
  direction: 'BUY' as const, quantity: 0, price: 0, amount: 0, fee: 0, notes: '',
})

onMounted(() => loadData())

function loadData() {
  txStore.fetchTransactions(page.value, 20, {
    market: filterMarket.value || undefined,
    keyword: filterKeyword.value || undefined,
  })
}

function autoCalcAmount() {
  const f = form.value
  if (f.quantity && f.price) f.amount = f.quantity * f.price
}

function openCreate() {
  editingId.value = null
  form.value = {
    trade_date: new Date().toISOString().slice(0, 10),
    stock_code: '', stock_name: '', market: 'HK', currency: 'HKD',
    direction: 'BUY', quantity: 0, price: 0, amount: 0, fee: 0, notes: '',
  }
  showForm.value = true
}

function openEdit(tx: any) {
  editingId.value = tx.id
  form.value = {
    trade_date: tx.trade_date.slice(0, 10),
    stock_code: tx.stock_code, stock_name: tx.stock_name,
    market: tx.market, currency: tx.currency,
    direction: tx.direction, quantity: tx.quantity,
    price: tx.price, amount: tx.amount, fee: tx.fee, notes: tx.notes,
  }
  showForm.value = true
}

async function submit() {
  if (editingId.value) {
    await txStore.updateTransaction(editingId.value, form.value)
  } else {
    await txStore.createTransaction(form.value)
  }
  showForm.value = false
  await portfolioStore.refresh()
  await loadData()
}

async function remove(id: number) {
  if (!confirm('确认删除？持仓将自动修正。')) return
  await txStore.deleteTransaction(id)
  await portfolioStore.refresh()
  await loadData()
}

function formatNum(n: number): string {
  return n.toLocaleString('zh-CN', { minimumFractionDigits: 2 })
}
</script>

<template>
  <div class="tx-view">
    <div class="toolbar">
      <input v-model="filterKeyword" placeholder="搜索股票..." class="search-input" @keyup.enter="loadData" />
      <select v-model="filterMarket" @change="loadData" class="filter-select">
        <option value="">全部市场</option>
        <option value="A">A股</option>
        <option value="HK">港股</option>
        <option value="US">美股</option>
      </select>
      <button class="btn-add" @click="openCreate">+ 新增</button>
    </div>

    <div v-if="txStore.transactions.length === 0" class="empty">暂无交易记录</div>

    <div v-for="tx in txStore.transactions" :key="tx.id" class="tx-card">
      <div class="tx-head">
        <span class="tx-date">{{ tx.trade_date?.slice(0, 10) }}</span>
        <span :class="['tx-direction', tx.direction === 'BUY' ? 'buy' : 'sell']">
          {{ tx.direction === 'BUY' ? '买入' : '卖出' }}
        </span>
        <span class="tx-stock">{{ tx.stock_name }} {{ tx.stock_code }}</span>
      </div>
      <div class="tx-body">
        <span>{{ tx.quantity }}股 @ {{ formatNum(tx.price) }} {{ tx.currency }}</span>
        <span>金额 {{ formatNum(tx.amount) }}</span>
        <span v-if="tx.fee">手续费 {{ tx.fee }}</span>
      </div>
      <div class="tx-actions">
        <button class="btn-small" @click="openEdit(tx)">编辑</button>
        <button class="btn-small danger" @click="remove(tx.id)">删除</button>
      </div>
    </div>

    <!-- Form Modal -->
    <div v-if="showForm" class="modal-overlay" @click.self="showForm = false">
      <div class="modal">
        <h3>{{ editingId ? '编辑交易' : '新增交易' }}</h3>
        <div class="form-grid">
          <input v-model="form.trade_date" type="date" class="input" />
          <select v-model="form.direction" class="input">
            <option value="BUY">买入</option>
            <option value="SELL">卖出</option>
          </select>
          <input v-model="form.stock_code" placeholder="股票代码" class="input" />
          <input v-model="form.stock_name" placeholder="股票名称" class="input" />
          <select v-model="form.market" class="input">
            <option value="A">A股</option>
            <option value="HK">港股</option>
            <option value="US">美股</option>
          </select>
          <select v-model="form.currency" class="input">
            <option value="CNY">CNY</option>
            <option value="HKD">HKD</option>
            <option value="USD">USD</option>
          </select>
          <input v-model.number="form.quantity" placeholder="数量" type="number" class="input" @change="autoCalcAmount" />
          <input v-model.number="form.price" placeholder="价格" type="number" class="input" @change="autoCalcAmount" />
          <input v-model.number="form.amount" placeholder="金额" type="number" class="input" />
          <input v-model.number="form.fee" placeholder="手续费" type="number" class="input" />
          <input v-model="form.notes" placeholder="备注" class="input" />
        </div>
        <div class="modal-actions">
          <button @click="showForm = false" class="btn-secondary">取消</button>
          <button @click="submit" class="btn-primary">保存</button>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.tx-view { display: flex; flex-direction: column; gap: 8px; }

.toolbar {
  display: flex;
  gap: 8px;
  margin-bottom: 8px;
}

.search-input {
  flex: 1;
  background: #1a1a1a;
  border: 1px solid #333;
  color: #e0e0e0;
  padding: 8px 12px;
  border-radius: 8px;
  font-size: 13px;
}

.filter-select {
  background: #1a1a1a;
  border: 1px solid #333;
  color: #e0e0e0;
  padding: 8px;
  border-radius: 8px;
  font-size: 13px;
}

.btn-add {
  padding: 8px 16px;
  background: #4fc3f7;
  color: #0f0f0f;
  border: none;
  border-radius: 8px;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  white-space: nowrap;
}

.empty { color: #555; text-align: center; padding: 32px 0; }

.tx-card {
  background: #1a1a1a;
  border-radius: 10px;
  padding: 12px;
}

.tx-head {
  display: flex;
  gap: 8px;
  align-items: center;
  margin-bottom: 6px;
}

.tx-date { color: #666; font-size: 12px; }
.tx-direction { font-size: 12px; font-weight: 600; padding: 2px 6px; border-radius: 4px; }
.tx-direction.buy { background: #1b5e20; color: #4caf50; }
.tx-direction.sell { background: #b71c1c; color: #f44336; }
.tx-stock { font-weight: 600; color: #e0e0e0; }

.tx-body { display: flex; flex-wrap: wrap; gap: 8px; font-size: 13px; color: #aaa; }
.tx-actions { display: flex; gap: 8px; margin-top: 8px; }

.btn-small {
  padding: 4px 10px;
  background: #333;
  color: #ccc;
  border: none;
  border-radius: 4px;
  font-size: 12px;
  cursor: pointer;
}
.btn-small.danger { background: #5c1a1a; color: #f44336; }

.modal-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0,0,0,0.7);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 100;
}

.modal {
  background: #1a1a1a;
  border-radius: 12px;
  padding: 20px;
  width: 90%;
  max-width: 400px;
  max-height: 80vh;
  overflow-y: auto;
}

.modal h3 { margin-bottom: 12px; }

.form-grid {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.input {
  background: #0f0f0f;
  border: 1px solid #333;
  color: #e0e0e0;
  padding: 8px 10px;
  border-radius: 6px;
  font-size: 13px;
}

.modal-actions {
  display: flex;
  gap: 8px;
  margin-top: 12px;
}

.btn-primary {
  flex: 1;
  padding: 10px;
  background: #4fc3f7;
  color: #0f0f0f;
  border: none;
  border-radius: 8px;
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
}

.btn-secondary {
  flex: 1;
  padding: 10px;
  background: #333;
  color: #ccc;
  border: none;
  border-radius: 8px;
  font-size: 14px;
  cursor: pointer;
}
</style>
