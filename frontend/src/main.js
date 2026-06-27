import { createApp } from 'vue'
import { createRouter, createWebHistory } from 'vue-router'
import App from './App.vue'
import CampaignEditor from './views/CampaignEditor.vue'
import OffersPage from './views/OffersPage.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', redirect: '/campaigns' },
    { path: '/campaigns', component: CampaignEditor },
    { path: '/offers', component: OffersPage },
  ]
})

createApp(App).use(router).mount('#app')
