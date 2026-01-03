
<template>
  <div class="card records-card">
    <h3>📚 历史记录</h3>
    <div class="list">
      <div v-for="r in rows" :key="r.id" class="record-item">
        <div class="record-header">
          <div class="record-info">
            <div class="record-title">
              <span class="record-id">#{{ r.id }}</span>
              <span class="record-topic">{{ r.topic }}</span>
            </div>
            <span :class="['score-badge', getScoreClass(r.score)]">
              <span class="score-icon">🎯</span>
              分数: {{ (r.score ?? '-').toFixed ? r.score.toFixed(1) : r.score }}
            </span>
            <div class="small record-time">🕐 {{ r.created_at }}</div>
          </div>
          <button class="btn secondary toggle-btn" @click="toggle(r.id)">
            <span v-if="openId===r.id">⬆️ 收起</span>
            <span v-else>⬇️ 查看详情</span>
          </button>
        </div>
        <div v-if="openId===r.id && detail" class="record-details">
          <div v-if="!detail" class="loading">⏳ 加载中…</div>
          <div v-else>
            <div class="grid-2 content-grid">
              <div class="detail-section">
                <div class="section-header">
                  <span class="section-icon">📝</span>
                  <strong>讲解内容</strong>
                </div>
                <div class="content-box">{{ detail.lecture }}</div>
              </div>
              <div class="detail-section">
                <div class="section-header">
                  <span class="section-icon">❓</span>
                  <strong>系统追问</strong>
                </div>
                <ul class="questions-list">
                  <li v-for="(q,i) in (detail.questions||[])" :key="i">
                    <span class="q-number">Q{{ i+1 }}</span> {{ q }}
                  </li>
                </ul>
              </div>
            </div>
          </div>
          <div v-if="detail.feedback" class="feedback-section">
            <div class="section-header">
              <span class="section-icon">🤖</span>
              <strong>AI 反馈</strong>
            </div>
            <div class="grid-3 feedback-grid">
              <div class="stat-card score-card">
                <div class="stat-label">得分</div>
                <div class="stat-value">{{ (detail.score ?? '-').toFixed ? detail.score.toFixed(1) : detail.score }}</div>
              </div>
              <div class="stat-card">
                <div class="stat-label">缺失点</div>
                <div class="stat-content">{{ (detail.feedback.missing_points||[]).join('、') || '—' }}</div>
              </div>
              <div class="stat-card">
                <div class="stat-label">建议</div>
                <div class="stat-content">
                  <ul class="suggestions-list">
                    <li v-for="(s,i) in (detail.feedback.suggestions||[])" :key="i">{{ s }}</li>
                  </ul>
                </div>
              </div>
            </div>
            <div class="review-plan">
              <div class="stat-label">📅 一周复习计划</div>
              <ul class="plan-list">
                <li v-for="(p,i) in (detail.feedback.one_week_review_plan||[])" :key="i">{{ p }}</li>
              </ul>
            </div>
          </div>
        </div>
      </div>
      <div v-if="!rows.length" class="empty-state">
        <div class="empty-icon">📭</div>
        <div class="empty-text">暂无历史记录</div>
        <div class="small">开始你的第一次教学演练吧！</div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { listRecords, getRecord } from '../api'

const props = defineProps({ userId: { type: Number, required: true } })

const rows = ref([])
const openId = ref(null)
const detail = ref(null)

function getScoreClass(score) {
  if (typeof score !== 'number') return ''
  if (score >= 8) return 'excellent'
  if (score >= 6) return 'good'
  return 'needs-improvement'
}

onMounted(async()=>{
  try{
    const data = await listRecords(props.userId)
    rows.value = data.records || []
  }catch(e){ console.error(e) }
})

async function toggle(rid){
  // openId.value = (rid===openId.value ? null : rid)
  const isOpening = openId.value !== rid      // 先判断
  openId.value = isOpening ? rid : null       // 再切换

  // if(rid!==openId.value){
  //   try{ detail.value = await getRecord(rid) }catch(e){ console.error(e) }
  // }
  if (isOpening) {
    try {
      detail.value = await getRecord(rid)     // 只有在打开时才拉详情
    } catch(e) {
      console.error(e)
    }
  }
}
</script>

<style scoped>
.records-card {
  background: linear-gradient(135deg, rgba(26, 31, 46, 0.9) 0%, rgba(30, 35, 48, 0.9) 100%);
}

.list {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.record-item {
  background: rgba(15, 20, 32, 0.5);
  border: 1px solid var(--border);
  border-radius: 16px;
  padding: 20px;
  transition: all 0.3s ease;
}

.record-item:hover {
  border-color: var(--border-light);
  background: rgba(15, 20, 32, 0.7);
  transform: translateY(-2px);
  box-shadow: var(--shadow-md);
}

.record-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
  flex-wrap: wrap;
}

.record-info {
  flex: 1;
  min-width: 200px;
}

.record-title {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 8px;
  flex-wrap: wrap;
}

.record-id {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 48px;
  padding: 4px 12px;
  background: linear-gradient(135deg, var(--accent), var(--accent2));
  color: white;
  font-weight: 700;
  font-size: 13px;
  border-radius: 8px;
  box-shadow: 0 2px 8px rgba(139, 92, 246, 0.3);
}

.record-topic {
  font-size: 16px;
  font-weight: 700;
  color: var(--text);
}

.score-badge {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 6px 12px;
  border-radius: 20px;
  font-size: 13px;
  font-weight: 600;
  margin: 4px 0;
}

.score-badge.excellent {
  background: rgba(16, 185, 129, 0.15);
  border: 1px solid rgba(16, 185, 129, 0.4);
  color: #10b981;
}

.score-badge.good {
  background: rgba(245, 158, 11, 0.15);
  border: 1px solid rgba(245, 158, 11, 0.4);
  color: #f59e0b;
}

.score-badge.needs-improvement {
  background: rgba(239, 68, 68, 0.15);
  border: 1px solid rgba(239, 68, 68, 0.4);
  color: #ef4444;
}

.score-icon {
  font-size: 14px;
}

.record-time {
  margin-top: 4px;
}

.toggle-btn {
  white-space: nowrap;
}

.toggle-btn span {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

.record-details {
  margin-top: 20px;
  padding-top: 20px;
  border-top: 1px solid var(--border);
  animation: slideDown 0.3s ease-out;
}

@keyframes slideDown {
  from {
    opacity: 0;
    max-height: 0;
  }
  to {
    opacity: 1;
    max-height: 1000px;
  }
}

.loading {
  text-align: center;
  padding: 20px;
  color: var(--muted);
  font-size: 14px;
}

.content-grid {
  margin-bottom: 20px;
}

.detail-section {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.section-header {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 15px;
  color: var(--text);
  margin-bottom: 8px;
}

.section-icon {
  font-size: 18px;
}

.content-box {
  background: rgba(15, 20, 32, 0.6);
  padding: 16px;
  border-radius: 12px;
  border: 1px solid var(--border);
  line-height: 1.7;
  color: var(--text-secondary);
}

.questions-list {
  list-style: none;
  padding: 0;
  margin: 0;
}

.questions-list li {
  background: rgba(15, 20, 32, 0.6);
  padding: 12px 16px;
  border-radius: 10px;
  border: 1px solid var(--border);
  margin-bottom: 10px;
  color: var(--text-secondary);
  transition: all 0.2s ease;
}

.questions-list li:hover {
  background: rgba(15, 20, 32, 0.8);
  border-color: var(--accent);
  transform: translateX(4px);
}

.q-number {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 32px;
  height: 24px;
  background: linear-gradient(135deg, var(--accent), var(--accent2));
  color: white;
  font-weight: 700;
  font-size: 11px;
  border-radius: 6px;
  margin-right: 8px;
}

.feedback-section {
  background: rgba(139, 92, 246, 0.05);
  border: 1px solid rgba(139, 92, 246, 0.2);
  border-radius: 12px;
  padding: 20px;
  margin-top: 16px;
}

.feedback-grid {
  margin: 16px 0;
}

.stat-card {
  background: rgba(15, 20, 32, 0.6);
  padding: 16px;
  border-radius: 12px;
  border: 1px solid var(--border);
  transition: all 0.2s ease;
}

.stat-card:hover {
  border-color: var(--accent);
  transform: translateY(-2px);
}

.stat-card.score-card {
  background: linear-gradient(135deg, rgba(139, 92, 246, 0.1), rgba(6, 182, 212, 0.1));
  border-color: var(--accent);
}

.stat-label {
  color: var(--muted);
  font-size: 12px;
  font-weight: 600;
  margin-bottom: 8px;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.stat-value {
  font-size: 36px;
  font-weight: 800;
  color: var(--text);
  background: linear-gradient(135deg, var(--accent-light), var(--accent2));
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}

.stat-content {
  color: var(--text-secondary);
  font-size: 14px;
  line-height: 1.6;
}

.suggestions-list, .plan-list {
  list-style: none;
  padding: 0;
  margin: 0;
}

.suggestions-list li, .plan-list li {
  padding: 8px 0;
  padding-left: 20px;
  position: relative;
}

.suggestions-list li::before, .plan-list li::before {
  content: '✓';
  position: absolute;
  left: 0;
  color: var(--success);
  font-weight: bold;
}

.review-plan {
  margin-top: 16px;
  padding-top: 16px;
  border-top: 1px solid var(--border);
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

@media (max-width: 768px) {
  .record-header {
    flex-direction: column;
    align-items: flex-start;
  }
  
  .toggle-btn {
    width: 100%;
  }
}
</style>
