import { defineStore } from 'pinia'
import { ref } from 'vue'
import api from '../api/client'

export interface Transaction {
  id: number
  trade_date: string
  stock_code: string
  stock_name: string
  market: string
  currency: string
  direction: string
  quantity: number
  price: number
  amount: number
  fee: number
  notes: string
  created_at: string
}

export const useTransactionStore = defineStore('transactions', () => {
  const transactions = ref<Transaction[]>([])
  const total = ref(0)
  const loading = ref(false)

  async function fetchTransactions(page = 1, size = 20, filters?: { market?: string; keyword?: string }) {
    loading.value = true
    try {
      const params: any = { page, size }
      if (filters?.market) params.market = filters.market
      if (filters?.keyword) params.keyword = filters.keyword
      const { data } = await api.get('/transactions/', { params })
      transactions.value = data.items
      total.value = data.total
    } finally {
      loading.value = false
    }
  }

  async function createTransaction(payload: any) {
    await api.post('/transactions/', payload)
  }

  async function updateTransaction(id: number, payload: any) {
    await api.put(`/transactions/${id}`, payload)
  }

  async function deleteTransaction(id: number) {
    await api.delete(`/transactions/${id}`)
  }

  return { transactions, total, loading, fetchTransactions, createTransaction, updateTransaction, deleteTransaction }
})
