<script setup lang="ts">
import { ref } from 'vue'
import { useAIStore } from '../stores/ai'
import { usePortfolioStore } from '../stores/portfolio'

const aiStore = useAIStore()
const portfolioStore = usePortfolioStore()

const model = ref('claude')
const prompt = ref('')
const stockCode = ref('')
const refreshNews = ref(false)

const models = ['gpt', 'claude', 'deepseek', 'kimi']

async function send() {
  if (!prompt.value.trim()) return
  const sc = stockCode.value.trim() || undefined
  await aiStore.sendMessage(model.value, prompt.value, sc, refreshNews.value)
  prompt.value = ''
  stockCode.value = ''
  refreshNews.value = false
  await portfolioStore.refresh()
}
</script>

<template>
  <div class="ai-view">
    <div class="model-bar">
      <select v-model="model" class="model-select">
        <option v-for="m in models" :key="m" :value="m">{{ m }}</option>
      </select>
    </div>

    <div class="chat-area" ref="chatRef">
      <div v-if="aiStore.messages.length === 0" class="empty">
        选择模型，输入问题，AI 会基于你的持仓、技术指标和新闻给出分析
      </div>
      <div v-for="(msg, i) in aiStore.messages" :key="i" :class="['chat-msg', msg.role]">
        <div class="msg-role">{{ msg.role === 'user' ? '你' : msg.model || 'AI' }}</div>
        <div class="msg-content">{{ msg.content }}</div>
      </div>
      <div v-if="aiStore.loading" class="chat-msg assistant">
        <div class="msg-role">AI</div>
        <div class="msg-content typing">正在分析...</div>
      </div>
    </div>

    <div class="input-area">
      <div class="input-options">
        <input v-model="stockCode" placeholder="指定股票代码 (可选，如00700)" class="stock-input" />
        <label class="refresh-label">
          <input type="checkbox" v-model="refreshNews" />
          <span>刷新新闻</span>
        </label>
      </div>
      <div class="send-row">
        <input
          v-model="prompt"
          placeholder="输入问题，例如：分析我的持仓风险"
          class="chat-input"
          @keyup.enter="send"
        />
        <button @click="send" :disabled="aiStore.loading" class="send-btn">发送</button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.ai-view {
  display: flex;
  flex-direction: column;
  height: 100%;
}

.model-bar {
  margin-bottom: 12px;
}

.model-select {
  background: #1a1a1a;
  border: 1px solid #333;
  color: #4fc3f7;
  padding: 6px 12px;
  border-radius: 8px;
  font-size: 13px;
}

.chat-area {
  flex: 1;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.empty {
  color: #555;
  text-align: center;
  padding: 32px 0;
  font-size: 13px;
  line-height: 1.6;
}

.chat-msg {
  padding: 10px 12px;
  border-radius: 10px;
  max-width: 90%;
}

.chat-msg.user {
  align-self: flex-end;
  background: #1a3a4a;
}

.chat-msg.assistant {
  align-self: flex-start;
  background: #1a1a1a;
}

.msg-role {
  font-size: 11px;
  color: #666;
  margin-bottom: 4px;
}

.msg-content {
  font-size: 13px;
  line-height: 1.6;
  white-space: pre-wrap;
  word-break: break-word;
}

.typing { color: #666; }

.input-area {
  border-top: 1px solid #1a1a1a;
  padding-top: 10px;
  margin-top: 10px;
}

.input-options {
  display: flex;
  gap: 12px;
  align-items: center;
  margin-bottom: 8px;
}

.stock-input {
  background: #1a1a1a;
  border: 1px solid #333;
  color: #e0e0e0;
  padding: 4px 8px;
  border-radius: 6px;
  font-size: 12px;
  width: 140px;
}

.refresh-label {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
  color: #666;
  cursor: pointer;
}

.send-row {
  display: flex;
  gap: 8px;
}

.chat-input {
  flex: 1;
  background: #1a1a1a;
  border: 1px solid #333;
  color: #e0e0e0;
  padding: 10px 12px;
  border-radius: 8px;
  font-size: 13px;
}

.send-btn {
  padding: 10px 20px;
  background: #4fc3f7;
  color: #0f0f0f;
  border: none;
  border-radius: 8px;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
}

.send-btn:disabled { opacity: 0.5; cursor: default; }
</style>
