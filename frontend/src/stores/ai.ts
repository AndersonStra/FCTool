import { defineStore } from 'pinia'
import { ref } from 'vue'
import api from '../api/client'

export interface AIMessage {
  role: 'user' | 'assistant'
  content: string
  model?: string
}

export const useAIStore = defineStore('ai', () => {
  const messages = ref<AIMessage[]>([])
  const loading = ref(false)

  async function sendMessage(model: string, prompt: string, stockCode?: string, refresh = false) {
    messages.value.push({ role: 'user', content: prompt })
    loading.value = true
    try {
      const { data } = await api.post('/ai/suggest', {
        model,
        prompt,
        stock_code: stockCode || undefined,
        refresh,
      })
      messages.value.push({ role: 'assistant', content: data.suggestion, model: data.model })
      return data
    } finally {
      loading.value = false
    }
  }

  function clearMessages() {
    messages.value = []
  }

  return { messages, loading, sendMessage, clearMessages }
})
