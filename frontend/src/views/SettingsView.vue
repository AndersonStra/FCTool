<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useSettingsStore } from '../stores/settings'

const store = useSettingsStore()

const modelConfigs = [
  { key: 'api_key_gpt', label: 'OpenAI API Key', baseKey: 'api_base_gpt', baseLabel: 'API Base', defaultBase: 'https://api.openai.com/v1' },
  { key: 'api_key_claude', label: 'Claude API Key', baseKey: 'api_base_claude', baseLabel: 'API Base', defaultBase: '' },
  { key: 'api_key_deepseek', label: 'DeepSeek API Key', baseKey: 'api_base_deepseek', baseLabel: 'API Base', defaultBase: 'https://api.deepseek.com/v1' },
  { key: 'api_key_kimi', label: 'Kimi API Key', baseKey: 'api_base_kimi', baseLabel: 'API Base', defaultBase: 'https://api.moonshot.cn/v1' },
]

const defaultModel = ref('claude')
const baseCurrency = ref('CNY')

onMounted(async () => {
  await store.fetchSettings()
  defaultModel.value = store.settings['default_model'] || 'claude'
  baseCurrency.value = store.settings['base_currency'] || 'CNY'
})

async function saveModelConfig(key: string, value: string) {
  await store.setSetting(key, value)
}

async function saveBaseConfig(key: string, value: string) {
  await store.setSetting(key, value)
}
</script>

<template>
  <div class="settings-view">
    <h3>通用设置</h3>
    <div class="setting-row">
      <label>默认模型</label>
      <select v-model="defaultModel" @change="saveBaseConfig('default_model', defaultModel)" class="setting-input">
        <option value="gpt">GPT</option>
        <option value="claude">Claude</option>
        <option value="deepseek">DeepSeek</option>
        <option value="kimi">Kimi</option>
      </select>
    </div>
    <div class="setting-row">
      <label>基准币种</label>
      <select v-model="baseCurrency" @change="saveBaseConfig('base_currency', baseCurrency)" class="setting-input">
        <option value="CNY">CNY 人民币</option>
        <option value="HKD">HKD 港币</option>
        <option value="USD">USD 美元</option>
      </select>
    </div>

    <h3 style="margin-top: 24px;">API 配置</h3>
    <div v-for="cfg in modelConfigs" :key="cfg.key" class="config-block">
      <h4>{{ cfg.label }}</h4>
      <input
        :value="store.settings[cfg.key] || ''"
        @change="saveModelConfig(cfg.key, ($event.target as HTMLInputElement).value)"
        :placeholder="'输入 ' + cfg.label"
        type="password"
        class="setting-input"
      />
      <input
        v-if="cfg.defaultBase !== undefined"
        :value="store.settings[cfg.baseKey] || ''"
        @change="saveModelConfig(cfg.baseKey, ($event.target as HTMLInputElement).value)"
        :placeholder="cfg.defaultBase || '自定义 API Base (可选)'"
        class="setting-input"
        style="margin-top: 4px;"
      />
    </div>

    <div class="version">FCAgent v0.1.0</div>
  </div>
</template>

<style scoped>
.settings-view {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

h3 { font-size: 15px; color: #aaa; }

.setting-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  background: #1a1a1a;
  padding: 12px;
  border-radius: 8px;
}

.setting-row label { font-size: 13px; color: #ccc; }

.setting-input {
  background: #0f0f0f;
  border: 1px solid #333;
  color: #e0e0e0;
  padding: 8px 10px;
  border-radius: 6px;
  font-size: 13px;
  width: 100%;
}

.config-block {
  background: #1a1a1a;
  padding: 12px;
  border-radius: 8px;
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.config-block h4 { font-size: 13px; color: #888; }

.version { text-align: center; color: #444; font-size: 12px; margin-top: 24px; }
</style>
