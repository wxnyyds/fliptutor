<template>
  <div class="container">
    <div class="nav">
      <div class="brand">
        <div class="brand-logo"></div>
        <h1>FlipTutor · 以教促学</h1>
      </div>

      <!-- ✅ 以 authed 控制右上角显示 -->
      <div v-if="authed" style="display:flex; align-items:center; gap:10px">
        <span class="small">用户：{{ user?.username }}</span>
        <button class="btn secondary" @click="logout">退出</button>
      </div>
    </div>

    <!-- ✅ 未登录显示登录面板 -->
    <AuthPanel v-if="!authed" @signed="onSigned" />

    <!-- ✅ 已登录显示主功能区 -->
    <template v-else>
      <div class="tabs">
        <div :class="['tab', active==='teach' && 'active']" @click="active='teach'">教学演练</div>
        <div :class="['tab', active==='records' && 'active']" @click="active='records'">历史记录</div>
        <div :class="['tab', active==='review' && 'active']" @click="active='review'">相似复习</div>
      </div>

      <div v-if="active==='teach'">
        <LectureForm :user-id="user.id" @started="onStarted" />
        <QuestionsForm
          v-if="questions.length"
          :user-id="user.id"
          :lecture-id="lectureId"
          :topic="topic"
          :questions="questions"
          @scored="onScored"
        />
        <div v-if="scoreData" class="card result-card">
          <h3>③ 评估结果</h3>
          <div class="grid-3 result-grid">
            <div class="card stat-card score-highlight">
              <div class="stat-label">🎯 得分</div>
              <div class="stat-score">{{ fmt(scoreData.score) }}</div>
              <div class="score-indicator" :style="{width: (scoreData.score * 10) + '%'}"></div>
            </div>
            <div class="card stat-card">
              <div class="stat-label">⚠️ 缺失点</div>
              <div class="stat-content">{{ (scoreData.feedback?.missing_points||[]).join('、') || '—' }}</div>
            </div>
            <div class="card stat-card">
              <div class="stat-label">💡 建议</div>
              <div class="stat-content suggestions">
                <ul><li v-for="(s,i) in (scoreData.feedback?.suggestions||[])" :key="i">{{ s }}</li></ul>
              </div>
            </div>
          </div>
          <div class="review-section">
            <div class="review-header">
              <span class="review-icon">📅</span>
              <strong>一周复习计划</strong>
            </div>
            <ul class="review-list">
              <li v-for="(p,i) in (scoreData.feedback?.one_week_review_plan||[])" :key="i">{{ p }}</li>
            </ul>
          </div>
        </div>
      </div>

      <Records v-else-if="active==='records'" :user-id="user.id" />
      <SimilarSearch v-else :user-id="user.id" />
    </template>

    <div class="footer">© 2025 FlipTutor. Semantic + Auth Edition.</div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import AuthPanel from './components/AuthPanel.vue'
import LectureForm from './components/LectureForm.vue'
import QuestionsForm from './components/QuestionsForm.vue'
import Records from './components/Records.vue'
import SimilarSearch from './components/SimilarSearch.vue'
import { logout as apiLogout } from './api'   // ✅ 调后端 /auth/logout

const active = ref('teach')

// 兼容两种认证方式：本地 token（Bearer） + HttpOnly Cookie
const token = ref(localStorage.getItem('token') || null)
const user  = ref(localStorage.getItem('user') ? JSON.parse(localStorage.getItem('user')) : null)

// ✅ 登录态用 user 是否存在判断（Cookie 模式不会有 token）
const authed = computed(() => !!user.value)

const lectureId = ref(null)
const topic = ref('')
const questions = ref([])
const scoreData = ref(null)

function fmt(v){ return typeof v==='number' ? v.toFixed(1) : '-' }
function onStarted({ lectureId: lid, questions: qs, topic: t }){
  lectureId.value = lid; questions.value = qs; topic.value = t; scoreData.value = null
}
function onScored(data){ scoreData.value = data }

// ✅ 登录成功时：如果后端返回 token 就保存；没有则清掉本地旧 token（Cookie 模式）
function onSigned({ token: t, user: u }){
  if (t) localStorage.setItem('token', t); else localStorage.removeItem('token')
  localStorage.setItem('user', JSON.stringify(u))
  token.value = t || null
  user.value = u
}

// ✅ 登出：调用后端清 Cookie，并清空本地状态
async function logout(){
  try { await apiLogout() } catch (e) { /* 忽略网络错误 */ }
  localStorage.removeItem('token'); localStorage.removeItem('user')
  token.value = null; user.value = null
  active.value = 'teach'
  lectureId.value = null; topic.value = ''; questions.value = []; scoreData.value = null
}
</script>

<style scoped>
.result-card {
  background: linear-gradient(135deg, rgba(16, 185, 129, 0.05) 0%, rgba(139, 92, 246, 0.05) 100%);
  border: 1.5px solid rgba(16, 185, 129, 0.3);
  animation: slideInUp 0.5s ease-out;
}

@keyframes slideInUp {
  from {
    opacity: 0;
    transform: translateY(20px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

.result-grid {
  margin-bottom: 24px;
}

.stat-card {
  position: relative;
  overflow: hidden;
  transition: all 0.3s ease;
}

.stat-card:hover {
  transform: translateY(-4px);
  box-shadow: var(--shadow-lg);
}

.score-highlight {
  background: linear-gradient(135deg, rgba(139, 92, 246, 0.15), rgba(6, 182, 212, 0.15));
  border: 1.5px solid var(--accent);
  position: relative;
}

.stat-label {
  font-size: 13px;
  font-weight: 700;
  color: var(--text-secondary);
  margin-bottom: 12px;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.stat-score {
  font-size: 48px;
  font-weight: 900;
  background: linear-gradient(135deg, var(--accent-light), var(--accent2));
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
  line-height: 1.2;
  margin-bottom: 12px;
}

.score-indicator {
  height: 4px;
  background: linear-gradient(90deg, var(--accent), var(--accent2));
  border-radius: 2px;
  transition: width 1s ease-out;
  box-shadow: 0 0 12px rgba(139, 92, 246, 0.6);
}

.stat-content {
  color: var(--text-secondary);
  font-size: 14px;
  line-height: 1.7;
  min-height: 60px;
}

.stat-content.suggestions ul {
  list-style: none;
  padding: 0;
  margin: 0;
}

.stat-content.suggestions li {
  padding: 6px 0;
  padding-left: 20px;
  position: relative;
  color: var(--text-secondary);
}

.stat-content.suggestions li::before {
  content: '✓';
  position: absolute;
  left: 0;
  color: var(--success);
  font-weight: bold;
}

.review-section {
  margin-top: 20px;
  padding: 20px;
  background: rgba(15, 20, 32, 0.4);
  border-radius: 16px;
  border: 1px solid var(--border);
}

.review-header {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 16px;
  color: var(--text);
  font-size: 16px;
}

.review-icon {
  font-size: 20px;
}

.review-list {
  list-style: none;
  padding: 0;
  margin: 0;
  display: grid;
  gap: 12px;
}

.review-list li {
  padding: 12px 16px;
  padding-left: 48px;
  background: rgba(15, 20, 32, 0.6);
  border-left: 3px solid var(--accent2);
  border-radius: 10px;
  color: var(--text-secondary);
  position: relative;
  transition: all 0.2s ease;
}

.review-list li:hover {
  background: rgba(15, 20, 32, 0.8);
  border-left-color: var(--accent);
  transform: translateX(4px);
}

.review-list li::before {
  content: counter(list-item);
  position: absolute;
  left: 16px;
  top: 50%;
  transform: translateY(-50%);
  width: 24px;
  height: 24px;
  background: linear-gradient(135deg, var(--accent), var(--accent2));
  color: white;
  font-weight: 700;
  font-size: 12px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
}

@media (max-width: 768px) {
  .stat-score {
    font-size: 36px;
  }
}
</style>
