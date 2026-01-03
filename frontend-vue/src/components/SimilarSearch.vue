
<template>
  <div class="card search-card">
    <h3>🔍 相似讲解检索</h3>
    <div class="search-hint">
      <span class="hint-icon">💡</span>
      <span>使用语义向量技术，智能匹配相似的讲解内容</span>
    </div>
    <div class="search-controls">
      <div class="input-group">
        <label>🔎 搜索内容</label>
        <input 
          class="input search-input" 
          v-model="q" 
          placeholder="输入要复习的问题或主题…" 
          @keyup.enter="go"
        />
      </div>
      <div class="input-group">
        <label>📚 筛选主题</label>
        <select class="input topic-select" v-model="topic">
          <option value="">📋 全部主题</option>
          <option v-for="t in topics" :key="t" :value="t">{{ t }}</option>
        </select>
      </div>
      <button class="btn search-btn" :disabled="loading" @click="go">
        <span v-if="loading">⏳ 检索中...</span>
        <span v-else>🚀 开始检索</span>
      </button>
    </div>
    <div class="results-section">
      <div v-if="matches.length" class="results-header">
        <span class="results-count">找到 {{ matches.length }} 条相似记录</span>
      </div>
      <div class="list">
        <div v-for="(m,i) in matches" :key="i" class="match-item" @click="viewDetail(m)">
          <div class="match-header">
            <div class="similarity-badge" :class="getSimilarityClass(m.score)">
              <span class="badge-icon">🎯</span>
              相似度: {{ fmt(m.score) }}
            </div>
            <div class="match-meta">
              <span class="meta-item" v-if="m.topic">📌 {{ m.topic }}</span>
              <span class="meta-item" v-if="m.lecture_id">#{{ m.lecture_id }}</span>
              <span class="meta-item" v-if="m.created_at">🕐 {{ formatDate(m.created_at) }}</span>
            </div>
          </div>
          <div class="match-content" v-html="highlight(m.text, q)"></div>
          
          <!-- 详情展开区域 -->
          <div v-if="expandedId === m.lecture_id && recordDetail" 
               :id="`detail-${m.lecture_id}`"
               class="detail-panel">
            <div class="detail-header">
              <h4>📋 完整记录详情</h4>
            </div>
            <div class="detail-content">
              <div class="detail-section">
                <strong>📝 讲解内容</strong>
                <div class="content-box">{{ recordDetail.lecture }}</div>
              </div>
              <div class="detail-section" v-if="recordDetail.questions && recordDetail.questions.length">
                <strong>❓ 系统追问</strong>
                <ul class="questions-list">
                  <li v-for="(q,i) in recordDetail.questions" :key="i">
                    <span class="q-num">Q{{ i+1 }}</span> {{ q }}
                  </li>
                </ul>
              </div>
              <div class="detail-section" v-if="recordDetail.feedback">
                <strong>🤖 AI 反馈</strong>
                <div class="feedback-box">
                  <div class="feedback-item">
                    <span class="label">得分:</span>
                    <span class="value score-value">{{ recordDetail.score?.toFixed(1) || '-' }}</span>
                  </div>
                  <div class="feedback-item" v-if="recordDetail.feedback.missing_points">
                    <span class="label">缺失点:</span>
                    <span class="value">{{ recordDetail.feedback.missing_points.join('、') || '无' }}</span>
                  </div>
                  <div class="feedback-item" v-if="recordDetail.feedback.suggestions">
                    <span class="label">建议:</span>
                    <ul class="suggestions">
                      <li v-for="(s,i) in recordDetail.feedback.suggestions" :key="i">{{ s }}</li>
                    </ul>
                  </div>
                </div>
              </div>
            </div>
          </div>
          
          <div class="match-actions" v-if="m.lecture_id">
            <button class="btn secondary view-btn" @click.stop="viewDetail(m)">
              <span v-if="expandedId === m.lecture_id">⬆️ 收起详情</span>
              <span v-else>📄 查看完整记录</span>
            </button>
          </div>
        </div>
        <div v-if="!matches.length && !loading" class="empty-state">
          <div class="empty-icon">🔍</div>
          <div class="empty-text">暂无匹配结果</div>
          <div class="small">尝试调整搜索关键词或筛选条件</div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { searchSimilar, listTopics, getRecord } from '../api'

const props = defineProps({ userId: { type: Number, required: true } })
const emit = defineEmits(['view-record'])

const q = ref('线程同步代价')
const topic = ref('')
const topics = ref([])
const matches = ref([])
const loading = ref(false)
const expandedId = ref(null)
const recordDetail = ref(null)

function fmt(v){ return (typeof v==='number' ? v.toFixed(3) : '-') }

function getSimilarityClass(score) {
  if (typeof score !== 'number') return ''
  if (score >= 0.8) return 'high'
  if (score >= 0.5) return 'medium'
  return 'low'
}

function formatDate(dateStr) {
  if (!dateStr) return ''
  try {
    const d = new Date(dateStr)
    return d.toLocaleString('zh-CN', { 
      year: 'numeric', 
      month: '2-digit', 
      day: '2-digit',
      hour: '2-digit',
      minute: '2-digit'
    })
  } catch {
    return dateStr
  }
}

async function viewDetail(match) {
  if (!match.lecture_id) return
  
  try {
    // 如果已经展开，就收起
    if (expandedId.value === match.lecture_id) {
      expandedId.value = null
      recordDetail.value = null
      return
    }
    
    // 获取完整记录
    const detail = await getRecord(match.lecture_id)
    expandedId.value = match.lecture_id
    recordDetail.value = detail
    
    // 滚动到视图
    setTimeout(() => {
      const el = document.getElementById(`detail-${match.lecture_id}`)
      if (el) el.scrollIntoView({ behavior: 'smooth', block: 'nearest' })
    }, 100)
  } catch (e) {
    alert('获取详情失败: ' + e.message)
  }
}

function escapeHtml(s){
  return s.replace(/[&<>"']/g, (c)=>({ '&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;' }[c]))
}
function highlight(text, keyword){
  if(!keyword) return escapeHtml(text)
  const pattern = new RegExp(keyword.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'), 'gi')
  const safe = escapeHtml(text)
  return safe.replace(pattern, (m)=>`<mark>${m}</mark>`)
}

async function loadTopics(){
  try{
    const data = await listTopics(props.userId)
    topics.value = data.topics || []
  }catch(e){ console.error(e) }
}

async function go(){
  if (!q.value.trim()) {
    alert('请输入搜索内容')
    return
  }
  
  loading.value = true
  expandedId.value = null
  recordDetail.value = null
  
  try{
    const data = await searchSimilar({ 
      q: q.value, 
      k: 5, 
      user_id: props.userId, 
      topic: topic.value || undefined 
    })
    matches.value = data.matches || []
  }catch(e){ 
    alert('搜索失败: ' + e.message) 
  } finally{ 
    loading.value = false 
  }
}

onMounted(()=>{ loadTopics() })
</script>

<style scoped>
.search-card {
  background: linear-gradient(135deg, rgba(26, 31, 46, 0.9) 0%, rgba(30, 35, 48, 0.9) 100%);
}

.search-hint {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px 16px;
  background: rgba(139, 92, 246, 0.1);
  border: 1px solid rgba(139, 92, 246, 0.3);
  border-radius: 12px;
  margin-bottom: 24px;
  color: var(--accent-light);
  font-size: 13px;
}

.hint-icon {
  font-size: 18px;
  animation: pulse 2s ease-in-out infinite;
}

.search-controls {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
  margin-bottom: 24px;
}

.input-group {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.search-btn {
  grid-column: 1 / -1;
  font-size: 15px;
  padding: 16px 24px;
}

.search-btn span {
  display: inline-flex;
  align-items: center;
  gap: 8px;
}

.results-section {
  margin-top: 24px;
}

.results-header {
  padding: 12px 16px;
  background: rgba(6, 182, 212, 0.1);
  border-left: 3px solid var(--accent2);
  border-radius: 8px;
  margin-bottom: 16px;
}

.results-count {
  color: var(--accent2);
  font-weight: 600;
  font-size: 14px;
}

.list {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.match-item {
  background: rgba(15, 20, 32, 0.5);
  border: 1px solid var(--border);
  border-radius: 16px;
  padding: 20px;
  transition: all 0.3s ease;
  animation: fadeInUp 0.4s ease-out;
}

.match-item:hover {
  border-color: var(--accent);
  background: rgba(15, 20, 32, 0.7);
  transform: translateY(-2px);
  box-shadow: var(--shadow-md);
}

.match-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 12px;
  flex-wrap: wrap;
}

.similarity-badge {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 8px 14px;
  border-radius: 20px;
  font-size: 13px;
  font-weight: 700;
  white-space: nowrap;
}

.similarity-badge.high {
  background: rgba(16, 185, 129, 0.15);
  border: 1.5px solid rgba(16, 185, 129, 0.5);
  color: #10b981;
}

.similarity-badge.medium {
  background: rgba(245, 158, 11, 0.15);
  border: 1.5px solid rgba(245, 158, 11, 0.5);
  color: #f59e0b;
}

.similarity-badge.low {
  background: rgba(139, 92, 246, 0.15);
  border: 1.5px solid rgba(139, 92, 246, 0.5);
  color: var(--accent-light);
}

.badge-icon {
  font-size: 14px;
}

.match-meta {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
  font-size: 12px;
  color: var(--muted);
}

.meta-item {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 4px 10px;
  background: rgba(15, 20, 32, 0.6);
  border-radius: 8px;
  border: 1px solid var(--border);
}

.match-content {
  padding: 16px;
  background: rgba(15, 20, 32, 0.4);
  border-radius: 12px;
  line-height: 1.8;
  color: var(--text-secondary);
  border: 1px solid transparent;
  transition: all 0.2s ease;
}

.match-content:hover {
  border-color: var(--border-light);
  background: rgba(15, 20, 32, 0.6);
}

.match-content ::v-deep(mark) {
  background: linear-gradient(90deg, var(--warning), #fbbf24);
  color: #1a1f2e;
  padding: 3px 7px;
  border-radius: 5px;
  font-weight: 700;
  box-shadow: 0 2px 8px rgba(245, 158, 11, 0.3);
}

.match-actions {
  margin-top: 16px;
  padding-top: 16px;
  border-top: 1px solid var(--border);
  display: flex;
  justify-content: flex-end;
}

.view-btn {
  font-size: 13px;
  padding: 10px 20px;
}

.view-btn:hover {
  border-color: var(--accent);
  color: var(--accent-light);
}

.detail-panel {
  margin-top: 20px;
  padding: 20px;
  background: rgba(139, 92, 246, 0.05);
  border: 1.5px solid rgba(139, 92, 246, 0.3);
  border-radius: 12px;
  animation: slideDown 0.3s ease-out;
}

@keyframes slideDown {
  from {
    opacity: 0;
    max-height: 0;
    padding: 0 20px;
  }
  to {
    opacity: 1;
    max-height: 2000px;
    padding: 20px;
  }
}

.detail-header h4 {
  margin: 0 0 16px 0;
  color: var(--accent-light);
  font-size: 16px;
  font-weight: 700;
}

.detail-content {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.detail-section {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.detail-section strong {
  color: var(--text);
  font-size: 14px;
  display: flex;
  align-items: center;
  gap: 8px;
}

.content-box {
  background: rgba(15, 20, 32, 0.6);
  padding: 14px;
  border-radius: 10px;
  border: 1px solid var(--border);
  color: var(--text-secondary);
  line-height: 1.7;
  font-size: 14px;
}

.questions-list {
  list-style: none;
  padding: 0;
  margin: 0;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.questions-list li {
  background: rgba(15, 20, 32, 0.6);
  padding: 10px 12px;
  border-radius: 8px;
  border: 1px solid var(--border);
  color: var(--text-secondary);
  font-size: 13px;
  display: flex;
  align-items: flex-start;
  gap: 10px;
}

.q-num {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 28px;
  height: 22px;
  background: linear-gradient(135deg, var(--accent), var(--accent2));
  color: white;
  font-weight: 700;
  font-size: 11px;
  border-radius: 6px;
  flex-shrink: 0;
}

.feedback-box {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.feedback-item {
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding: 12px;
  background: rgba(15, 20, 32, 0.4);
  border-radius: 8px;
  border: 1px solid var(--border);
}

.feedback-item .label {
  font-size: 12px;
  color: var(--muted);
  font-weight: 600;
  text-transform: uppercase;
}

.feedback-item .value {
  color: var(--text-secondary);
  font-size: 14px;
}

.score-value {
  font-size: 24px;
  font-weight: 800;
  background: linear-gradient(135deg, var(--accent-light), var(--accent2));
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}

.suggestions {
  list-style: none;
  padding: 0;
  margin: 0;
}

.suggestions li {
  padding: 6px 0 6px 20px;
  position: relative;
  color: var(--text-secondary);
  font-size: 13px;
}

.suggestions li::before {
  content: '✓';
  position: absolute;
  left: 0;
  color: var(--success);
  font-weight: bold;
}

.empty-state {
  text-align: center;
  padding: 60px 20px;
}

.empty-icon {
  font-size: 64px;
  margin-bottom: 16px;
  opacity: 0.5;
}

.empty-text {
  font-size: 18px;
  font-weight: 600;
  color: var(--text-secondary);
  margin-bottom: 8px;
}

@keyframes fadeInUp {
  from {
    opacity: 0;
    transform: translateY(20px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

@media (max-width: 768px) {
  .search-controls {
    grid-template-columns: 1fr;
  }
  
  .match-header {
    flex-direction: column;
    align-items: flex-start;
  }
  
  .match-meta {
    width: 100%;
  }
}
</style>
