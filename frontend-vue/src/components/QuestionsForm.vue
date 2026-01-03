
<template>
  <div class="card questions-card">
    <h3>② 回答 AI 的追问</h3>
    <div v-for="(q, i) in questions" :key="i" class="question-item">
      <div class="question-header">
        <span class="question-number">Q{{ i+1 }}</span>
        <span class="question-text">{{ q }}</span>
      </div>
      <textarea 
        rows="5" 
        class="input answer-input" 
        v-model="answers[i]" 
        :placeholder="`请输入你对问题 ${i+1} 的回答...`" 
      />
    </div>
    <button class="btn submit-btn" :disabled="loading" @click="submit">
      <span v-if="loading">⏳ 评估中…</span>
      <span v-else>✨ 提交答案并获取评估</span>
    </button>
  </div>
</template>

<script setup>
import { ref, watch } from 'vue'
import { answerLecture } from '../api'

const props = defineProps({
  userId: { type: Number, required: true },
  lectureId: { type: Number, required: true },
  topic: { type: String, required: true },
  questions: { type: Array, required: true }
})
const emit = defineEmits(['scored'])

const answers = ref([])
const loading = ref(false)

watch(()=>props.questions, (qs)=>{ answers.value = Array.from({length: qs.length}, ()=> '') }, { immediate: true })

async function submit(){
  loading.value = true
  try{
    const data = await answerLecture({ user_id: props.userId, topic: props.topic, lecture_id: props.lectureId, answers: answers.value })
    emit('scored', data)
  }catch(e){ alert(e.message) } finally { loading.value = false }
}
</script>

<style scoped>
.questions-card {
  background: linear-gradient(135deg, rgba(26, 31, 46, 0.9) 0%, rgba(20, 25, 38, 0.9) 100%);
}

.question-item {
  margin-bottom: 24px;
  padding: 20px;
  background: rgba(15, 20, 32, 0.4);
  border: 1px solid var(--border);
  border-radius: 16px;
  transition: all 0.3s ease;
}

.question-item:hover {
  background: rgba(15, 20, 32, 0.6);
  border-color: var(--border-light);
  transform: translateX(4px);
}

.question-header {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  margin-bottom: 12px;
}

.question-number {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 42px;
  height: 42px;
  background: linear-gradient(135deg, var(--accent), var(--accent2));
  color: white;
  font-weight: 700;
  font-size: 14px;
  border-radius: 12px;
  box-shadow: 0 4px 12px rgba(139, 92, 246, 0.3);
  flex-shrink: 0;
}

.question-text {
  flex: 1;
  font-size: 15px;
  font-weight: 600;
  color: var(--text);
  line-height: 1.6;
  padding-top: 8px;
}

.answer-input {
  margin-top: 8px;
  font-size: 14px;
  line-height: 1.7;
}

.submit-btn {
  margin-top: 16px;
  width: 100%;
  font-size: 15px;
  padding: 16px 24px;
}

.submit-btn span {
  display: inline-flex;
  align-items: center;
  gap: 8px;
}
</style>
