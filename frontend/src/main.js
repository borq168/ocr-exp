import { createApp } from "vue";
import { createPinia } from "pinia";
import { createRouter, createWebHistory } from "vue-router";
import naive from "naive-ui";

import App from "./App.vue";
import Home from "./views/Home.vue";
import InvoiceSetDetail from "./views/InvoiceSetDetail.vue";
import AuditResults from "./views/AuditResults.vue";

// 路由配置
const routes = [
  { path: "/", component: Home },
  { path: "/invoice-sets/:id", component: InvoiceSetDetail, props: true },
  {
    path: "/invoice-sets/:id/audit-results",
    component: AuditResults,
    props: true,
  },
];

const router = createRouter({
  history: createWebHistory(),
  routes,
});

const pinia = createPinia();
const app = createApp(App);

app.use(pinia);
app.use(router);
app.use(naive);
app.mount("#app");
