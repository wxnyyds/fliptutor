
<template>
  <div class="card lecture-card">
    <h3>① 讲给 AI 听</h3>
    <div class="row">
      <div>
        <label>📌 主题</label>
        <input class="input" v-model="topic" placeholder="如：TCP 三次握手 / 快速排序 / 事务隔离级别" />
      </div>
      <div>
        <label>👤 用户ID</label>
        <input class="input readonly-input" :value="userId" readonly />
      </div>
    </div>
    <label>📝 你的讲解</label>
    <textarea rows="8" class="input lecture-textarea" v-model="lecture" placeholder="请像老师一样，完整讲解这个主题……

提示：
• 尽可能详细地解释核心概念
• 可以举例说明
• 说明应用场景或注意事项" />
    <div class="action-row">
      <button class="btn submit-btn" :disabled="loading" @click="submit">
        <span v-if="loading">🤔 AI 正在思考并生成追问...</span>
        <span v-else>🚀 提交讲解，获取 AI 追问</span>
      </button>
      <span class="badge info-badge">
        <span class="badge-icon">🔍</span>
        系统会生成语义向量用于相似检索
      </span>
    </div>

    <div v-if="hints.length" class="hints-card">
      <div class="hints-header">
        <span class="hints-icon">💡</span>
        <strong>AI 温和提醒</strong>
      </div>
      <ul class="hints-list">
        <li v-for="(h,i) in hints" :key="i">{{ h }}</li>
      </ul>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { startLecture } from '../api'

const props = defineProps({ userId: { type: Number, required: true } })
const emit = defineEmits(['started'])

const topic = ref('进程与线程的区别')
const lecture = ref('')
const loading = ref(false)
const hints = ref([])

async function submit(){
  if(!lecture.value.trim()){ alert('请先输入讲解内容'); return }
  loading.value = true
  try{
    const data = await startLecture({ user_id: props.userId, topic: topic.value, lecture: lecture.value })
    hints.value = data.hints || []
    emit('started', { lectureId: data.lecture_id, questions: data.questions || [], topic: topic.value })
  }catch(e){ alert(e.message) } finally{ loading.value = false }
}
</script>

<style scoped>
.lecture-card {
  background: linear-gradient(135deg, rgba(26, 31, 46, 0.9) 0%, rgba(30, 35, 48, 0.9) 100%);
}

.readonly-input {
  background: rgba(15, 20, 32, 0.3);
  cursor: not-allowed;
  opacity: 0.7;
}

.lecture-textarea {
  min-height: 200px;
  font-size: 14px;
  line-height: 1.8;
  font-family: inherit;
}

.action-row {
  display: flex;
  gap: 16px;
  margin-top: 16px;
  align-items: center;
  flex-wrap: wrap;
}

.submit-btn {
  flex: 1;
  min-width: 280px;
  font-size: 15px;
}

.submit-btn span {
  display: inline-flex;
  align-items: center;
  gap: 8px;
}

.info-badge {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 8px 14px;
  white-space: nowrap;
}

.badge-icon {
  font-size: 14px;
}

.hints-card {
  margin-top: 20px;
  padding: 20px;
  background: linear-gradient(135deg, rgba(16, 185, 129, 0.1) 0%, rgba(6, 182, 212, 0.1) 100%);
  border: 1.5px solid rgba(16, 185, 129, 0.3);
  border-radius: 16px;
  animation: slideInDown 0.4s ease-out;
}

@keyframes slideInDown {
  from {
    opacity: 0;
    transform: translateY(-10px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.hints-header {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 12px;
  color: var(--success);
}

.hints-icon {
  font-size: 20px;
  animation: pulse 2s ease-in-out infinite;
}

@keyframes pulse {
  0%, 100% {
    transform: scale(1);
  }
  50% {
    transform: scale(1.1);
  }
}

.hints-list {
  list-style: none;
  padding-left: 0;
  margin: 0;
}

.hints-list li {
  padding: 10px 16px;
  margin: 8px 0;
  background: rgba(15, 20, 32, 0.4);
  border-left: 3px solid var(--success);
  border-radius: 8px;
  color: var(--text-secondary);
  transition: all 0.2s ease;
}

.hints-list li:hover {
  background: rgba(15, 20, 32, 0.6);
  transform: translateX(4px);
  border-left-color: var(--accent2);
}

.hints-list li::before {
  content: '→ ';
  color: var(--success);
  font-weight: bold;
  margin-right: 8px;
}
</style>
