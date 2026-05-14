import { defineStore } from 'pinia'
import { ref } from 'vue'
import api from '../api/client'

export interface Holding {
  id: number
  stock_code: string
  stock_name: string
  market: string
  currency: string
  quantity: number
  avg_cost: number
  total_cost: number
  current_price: number | null
  market_value: number | null
  pnl: number | null
  pnl_pct: number | null
  position_pct: number | null
  updated_at: string
}

export interface PortfolioSummary {
  holdings_by_currency: Record<string, { market_value: number; cash: number; total: number }>
  total_assets_base: number
  base_currency: string
  exchange_rates: Record<string, number>
}

export const usePortfolioStore = defineStore('portfolio', () => {
  const holdings = ref<Holding[]>([])
  const summary = ref<PortfolioSummary | null>(null)
  const loading = ref(false)

  async function fetchPortfolio() {
    loading.value = true
    try {
      const { data } = await api.get('/portfolio/')
      holdings.value = data
    } finally {
      loading.value = false
    }
  }

  async function fetchSummary() {
    const { data } = await api.get('/portfolio/summary')
    summary.value = data
  }

  async function importHoldings(payload: any) {
    await api.post('/portfolio/holdings/import', payload)
    await Promise.all([fetchPortfolio(), fetchSummary()])
  }

  async function refresh() {
    await Promise.all([fetchPortfolio(), fetchSummary()])
  }

  return { holdings, summary, loading, fetchPortfolio, fetchSummary, importHoldings, refresh }
})
