import { defineStore } from 'pinia'
import { ref } from 'vue'
import api from '../api/client'

export const useSettingsStore = defineStore('settings', () => {
  const settings = ref<Record<string, string>>({})
  const loading = ref(false)

  async function fetchSettings() {
    loading.value = true
    try {
      const { data } = await api.get('/settings/')
      settings.value = data
    } finally {
      loading.value = false
    }
  }

  async function setSetting(key: string, value: string) {
    await api.put(`/settings/${key}`, { value })
    settings.value[key] = value
  }

  return { settings, loading, fetchSettings, setSetting }
})
