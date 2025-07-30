<template>
  <n-config-provider :theme="null">
    <n-message-provider>
      <n-dialog-provider>
        <n-notification-provider>
          <div id="app">
            <n-layout>
              <n-layout-header style="height: 64px; padding: 12px">
                <n-space align="center" justify="space-between">
                  <n-space align="center">
                    <h2 style="margin: 0">📋 发票OCR审计系统</h2>
                  </n-space>
                  <n-space>
                    <n-button
                      type="primary"
                      @click="$router.push('/')"
                      v-if="$route.path !== '/'"
                    >
                      返回首页
                    </n-button>
                  </n-space>
                </n-space>
              </n-layout-header>

              <n-layout-content style="padding: 24px">
                <router-view />
              </n-layout-content>
            </n-layout>
          </div>
        </n-notification-provider>
      </n-dialog-provider>
    </n-message-provider>
  </n-config-provider>
</template>

<script setup>
import {
  NConfigProvider,
  NMessageProvider,
  NDialogProvider,
  NNotificationProvider,
  NLayout,
  NLayoutHeader,
  NLayoutContent,
  NSpace,
  NButton,
} from "naive-ui";
</script>

<style>
body {
  margin: 0;
  font-family:
    -apple-system, BlinkMacSystemFont, "Segoe UI", "Roboto", "Oxygen", "Ubuntu",
    "Cantarell", "Fira Sans", "Droid Sans", "Helvetica Neue", sans-serif;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}

#app {
  height: 100vh;
}
</style>
