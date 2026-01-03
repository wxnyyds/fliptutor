<!-- src/components/AuthPanel.vue -->
<template>
  <div class="card auth">
    <div class="tabs small">
      <div :class="['tab', mode==='login' && 'active']" @click="switchMode('login')">登录</div>
      <div :class="['tab', mode==='register' && 'active']" @click="switchMode('register')">注册</div>
    </div>

    <form @submit.prevent="onSubmit" novalidate>
      <div class="field">
        <label for="username">用户名</label>
        <input
          id="username"
          class="input"
          v-model.trim="form.username"
          placeholder="4-20位字母/数字/下划线"
          :class="{ invalid: errors.username }"

          @keyup.enter="onSubmit"
          @input="validate"         
            
          autocomplete="username"
        />
        <p v-if="errors.username" class="small error">{{ errors.username }}</p>
      </div>

      <div class="field">
        <label for="password">密码</label>
        <div class="pwd">
          <input
            id="password"
            :type="showPwd ? 'text' : 'password'"
            class="input"
            v-model="form.password"
            placeholder="至少 6 位，建议包含大小写与数字"
            :class="{ invalid: errors.password }"

            @keyup.enter="onSubmit"
            @input="validate"

            autocomplete="current-password"
          />
          <button type="button" class="btn link" @click="showPwd=!showPwd">{{ showPwd?'隐藏':'显示' }}</button>
        </div>
        <p v-if="errors.password" class="small error">{{ errors.password }}</p>
      </div>

      <button class="btn w-full" :disabled="loading || !canSubmit">
        {{ loading ? (mode==='login' ? '登录中…' : '注册中…') : (mode==='login' ? '登录' : '注册并登录') }}
      </button>

      <p v-if="tip.text" class="small" :class="tip.ok ? 'success' : 'error'" style="margin-top:8px">
        {{ tip.text }}
      </p>
    </form>
  </div>
</template>

<script setup>
import { ref, computed, nextTick } from 'vue'
import { login, register } from '../api'

const emit = defineEmits(['signed'])

const mode = ref('login') // 'login' | 'register'
const loading = ref(false)
const showPwd = ref(false)
const tip = ref({ ok:false, text:'' })

const form = ref({
  username: '',
  password: ''
})

const errors = ref({ username:'', password:'' })

function switchMode(m){
  mode.value = m
  tip.value = { ok:false, text:'' }
}


const canSubmit = computed(()=>{
  return form.value.username && form.value.password &&
    !errors.value.username && !errors.value.password
})


function validate(){
  errors.value = { username:'', password:'' } // 清空错误信息

  const u = form.value.username
  const p = form.value.password

  if (u && !/^[A-Za-z0-9_]{4,20}$/.test(u)) {
    errors.value.username = '用户名需为4-20位字母/数字/下划线'
  }
  
  if (p && p.length < 6) {
    errors.value.password = '密码至少6位'
  }
}

async function onSubmit(){
  validate()

  if(!canSubmit.value) {
    // 聚焦第一个错误输入框
    await nextTick()
    if(errors.value.username) document.getElementById('username')?.focus()
    else if(errors.value.password) document.getElementById('password')?.focus()
    return
  }

  loading.value = true
  tip.value = { ok:false, text:'' }

  try{
    const fn = mode.value==='login' ? login : register
    const data = await fn({ username: form.value.username, password: form.value.password })
    emit('signed', data)  // { token?, user }
    tip.value = { ok:true, text: mode.value==='login' ? '登录成功' : '注册成功，已登录' }
  }catch(e){
    tip.value = { ok:false, text: e?.message || '操作失败' }
  }finally{
    loading.value = false
  }
}
</script>

<style scoped>
.auth { 
  max-width: 460px; 
  margin: 40px auto; 
  position: relative;
}

.auth::before {
  content: '';
  position: absolute;
  top: -2px;
  left: -2px;
  right: -2px;
  bottom: -2px;
  background: linear-gradient(135deg, var(--accent), var(--accent2));
  border-radius: 22px;
  opacity: 0.15;
  filter: blur(20px);
  z-index: -1;
}

.tabs.small {
  background: rgba(15, 20, 32, 0.4);
  padding: 4px;
  border-radius: 12px;
  margin-bottom: 28px;
  display: flex;
  gap: 6px;
}

.tabs.small .tab {
  flex: 1;
  text-align: center;
  padding: 10px 16px;
  border-radius: 10px;
  font-size: 14px;
  font-weight: 600;
  transition: all 0.25s ease;
}

.field { 
  margin-top: 20px; 
}

.pwd { 
  display: flex; 
  gap: 8px; 
  align-items: stretch;
  position: relative;
}

.pwd .input {
  flex: 1;
}

.pwd .btn.link {
  background: transparent;
  border: none;
  padding: 0 12px;
  text-decoration: none;
  color: var(--accent-light);
  font-weight: 600;
  font-size: 12px;
  cursor: pointer;
  transition: color 0.2s ease;
  white-space: nowrap;
}

.pwd .btn.link:hover {
  color: var(--accent);
  transform: none;
  box-shadow: none;
}

.input.invalid { 
  border-color: var(--danger);
  box-shadow: 0 0 0 3px rgba(239, 68, 68, 0.1);
  animation: shake 0.3s ease;
}

@keyframes shake {
  0%, 100% { transform: translateX(0); }
  25% { transform: translateX(-5px); }
  75% { transform: translateX(5px); }
}

.w-full { 
  width: 100%; 
  margin-top: 24px;
}

.small.error {
  color: var(--danger);
  font-size: 12px;
  margin-top: 6px;
  display: flex;
  align-items: center;
  gap: 6px;
}

.small.error::before {
  content: '⚠️';
  font-size: 14px;
}

.small.success {
  color: var(--success);
  font-size: 12px;
  margin-top: 6px;
  display: flex;
  align-items: center;
  gap: 6px;
}

.small.success::before {
  content: '✅';
  font-size: 14px;
}
</style>
