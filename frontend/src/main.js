import { createApp } from 'vue'
import { createVuetify } from 'vuetify'
import App from './App.vue'
import './style.css'

createApp(App).use(createVuetify({ theme: false })).mount('#app')

if (import.meta.env.PROD && 'serviceWorker' in navigator) {
  navigator.serviceWorker.register('/sw.js').catch(console.error)
}
