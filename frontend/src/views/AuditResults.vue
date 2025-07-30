<template>
  <div class="audit-results-container">
    <n-space vertical size="large">
      <!-- 页面标题 -->
      <n-page-header @back="$router.push(`/invoice-sets/${setId}`)">
        <template #title> 审计结果 </template>
        <template #subtitle> {{ invoiceSetName }} - 审计分析报告 </template>
        <template #extra>
          <n-space>
            <n-button @click="refreshData" :loading="loading">
              <template #icon>
                <n-icon><refresh-outline /></n-icon>
              </template>
              刷新
            </n-button>
            <n-button
              type="primary"
              @click="$router.push(`/invoice-sets/${setId}`)"
            >
              返回发票集
            </n-button>
          </n-space>
        </template>
      </n-page-header>

      <!-- 审计摘要 -->
      <n-card title="审计摘要" size="small">
        <n-grid :cols="24" :x-gap="16">
          <n-grid-item :span="6">
            <n-statistic label="总问题数" :value="summary.total_issues">
              <template #suffix>个</template>
            </n-statistic>
          </n-grid-item>
          <n-grid-item :span="6">
            <n-statistic
              label="严重问题"
              :value="summary.severity_counts.error"
            >
              <template #suffix>
                <n-tag type="error" size="small">个</n-tag>
              </template>
            </n-statistic>
          </n-grid-item>
          <n-grid-item :span="6">
            <n-statistic label="警告问题" :value="summary.severity_counts.warn">
              <template #suffix>
                <n-tag type="warning" size="small">个</n-tag>
              </template>
            </n-statistic>
          </n-grid-item>
          <n-grid-item :span="6">
            <n-statistic label="受影响发票" :value="summary.affected_invoices">
              <template #suffix>张</template>
            </n-statistic>
          </n-grid-item>
        </n-grid>
      </n-card>

      <!-- 内容区域 -->
      <n-grid :cols="24" :x-gap="16">
        <!-- 左侧：统计图表 -->
        <n-grid-item :span="8">
          <!-- 严重程度分布 -->
          <n-card
            title="问题严重程度分布"
            size="small"
            style="margin-bottom: 16px"
          >
            <div class="chart-container">
              <div class="severity-chart">
                <div class="severity-item error">
                  <div
                    class="severity-bar"
                    :style="{ width: getSeverityPercent('error') + '%' }"
                  ></div>
                  <span class="severity-label"
                    >严重: {{ summary.severity_counts.error }}</span
                  >
                </div>
                <div class="severity-item warn">
                  <div
                    class="severity-bar"
                    :style="{ width: getSeverityPercent('warn') + '%' }"
                  ></div>
                  <span class="severity-label"
                    >警告: {{ summary.severity_counts.warn }}</span
                  >
                </div>
                <div class="severity-item info">
                  <div
                    class="severity-bar"
                    :style="{ width: getSeverityPercent('info') + '%' }"
                  ></div>
                  <span class="severity-label"
                    >提示: {{ summary.severity_counts.info }}</span
                  >
                </div>
              </div>
            </div>
          </n-card>

          <!-- 规则分布 -->
          <n-card title="审计规则分布" size="small">
            <div class="rule-stats">
              <div
                v-for="(counts, ruleName) in summary.rule_counts"
                :key="ruleName"
                class="rule-item"
              >
                <div class="rule-name">{{ ruleName }}</div>
                <div class="rule-counts">
                  <n-tag v-if="counts.error > 0" type="error" size="small">{{
                    counts.error
                  }}</n-tag>
                  <n-tag v-if="counts.warn > 0" type="warning" size="small">{{
                    counts.warn
                  }}</n-tag>
                  <n-tag v-if="counts.info > 0" type="info" size="small">{{
                    counts.info
                  }}</n-tag>
                </div>
              </div>
            </div>
          </n-card>
        </n-grid-item>

        <!-- 右侧：问题列表 -->
        <n-grid-item :span="16">
          <n-card title="问题详情">
            <template #header-extra>
              <n-space>
                <n-select
                  v-model:value="selectedSeverity"
                  :options="severityOptions"
                  placeholder="筛选严重程度"
                  clearable
                  size="small"
                  style="width: 150px"
                />
                <n-select
                  v-model:value="selectedRule"
                  :options="ruleOptions"
                  placeholder="筛选规则"
                  clearable
                  size="small"
                  style="width: 150px"
                />
              </n-space>
            </template>

            <n-data-table
              :columns="resultColumns"
              :data="filteredResults"
              :loading="loading"
              size="small"
              :pagination="{ pageSize: 10 }"
              max-height="600"
            />
          </n-card>
        </n-grid-item>
      </n-grid>

      <!-- 审计任务历史 -->
      <n-card title="审计任务历史" size="small">
        <n-data-table
          :columns="taskColumns"
          :data="auditTasks"
          :loading="loading"
          size="small"
        />
      </n-card>
    </n-space>

    <!-- 发票详情模态框 -->
    <n-modal v-model:show="showInvoiceModal">
      <n-card
        style="width: 90vw; max-width: 1200px; max-height: 90vh"
        title="发票详情"
        :bordered="false"
        size="huge"
        role="dialog"
        aria-modal="true"
      >
        <template #header-extra>
          <n-button quaternary circle @click="showInvoiceModal = false">
            <template #icon>
              <n-icon><close-outline /></n-icon>
            </template>
          </n-button>
        </template>

        <div
          v-if="selectedInvoiceDetail"
          style="height: 70vh; overflow: hidden"
        >
          <n-grid :cols="24" :x-gap="16" style="height: 100%">
            <!-- 左侧：发票信息 -->
            <n-grid-item :span="8">
              <n-scrollbar style="max-height: 100%">
                <n-space vertical size="large">
                  <!-- 基本信息 -->
                  <n-descriptions
                    label-placement="left"
                    :column="1"
                    bordered
                    size="small"
                  >
                    <n-descriptions-item label="发票号码">
                      {{ selectedInvoiceDetail.invoice_number }}
                    </n-descriptions-item>
                    <n-descriptions-item label="开票日期">
                      {{
                        dayjs(selectedInvoiceDetail.issue_date).format(
                          "YYYY-MM-DD",
                        )
                      }}
                    </n-descriptions-item>
                    <n-descriptions-item label="购买方">
                      {{ selectedInvoiceDetail.buyer_name }}
                    </n-descriptions-item>
                    <n-descriptions-item label="销售方">
                      {{ selectedInvoiceDetail.seller_name }}
                    </n-descriptions-item>
                    <n-descriptions-item label="价税合计">
                      ¥{{ selectedInvoiceDetail.amount_tax_incl }}
                    </n-descriptions-item>
                    <n-descriptions-item label="识别状态">
                      <n-tag
                        :type="
                          getRecognitionStatusType(
                            selectedInvoiceDetail.recognition_status,
                          )
                        "
                      >
                        {{
                          getRecognitionStatusText(
                            selectedInvoiceDetail.recognition_status,
                          )
                        }}
                      </n-tag>
                    </n-descriptions-item>
                  </n-descriptions>

                  <!-- 审计问题 -->
                  <div>
                    <n-divider>审计问题</n-divider>
                    <div
                      v-if="
                        getInvoiceIssues(selectedInvoiceDetail.id).length === 0
                      "
                    >
                      <n-empty description="无审计问题" size="small" />
                    </div>
                    <div v-else>
                      <n-space vertical size="small">
                        <n-alert
                          v-for="issue in getInvoiceIssues(
                            selectedInvoiceDetail.id,
                          )"
                          :key="issue.id"
                          :type="
                            issue.severity === 'error'
                              ? 'error'
                              : issue.severity === 'warn'
                                ? 'warning'
                                : 'info'
                          "
                          :title="issue.rule_name"
                          size="small"
                        >
                          {{ issue.detail }}
                        </n-alert>
                      </n-space>
                    </div>
                  </div>

                  <!-- 发票项目 -->
                  <div>
                    <n-divider>发票项目</n-divider>
                    <n-data-table
                      :columns="itemColumns"
                      :data="selectedInvoiceDetail.raw_json?.items || []"
                      size="small"
                      :pagination="false"
                      max-height="200"
                    />
                  </div>
                </n-space>
              </n-scrollbar>
            </n-grid-item>

            <!-- 右侧：PDF预览 -->
            <n-grid-item :span="16">
              <div class="pdf-container">
                <div class="pdf-toolbar">
                  <n-space>
                    <n-button size="small" @click="zoomOut">
                      <template #icon>
                        <n-icon><remove-outline /></n-icon>
                      </template>
                    </n-button>
                    <span>{{ Math.round(pdfScale * 100) }}%</span>
                    <n-button size="small" @click="zoomIn">
                      <template #icon>
                        <n-icon><add-outline /></n-icon>
                      </template>
                    </n-button>
                    <n-button size="small" @click="resetZoom"> 重置 </n-button>
                    <n-button size="small" @click="openInNewTab" type="primary">
                      新窗口打开
                    </n-button>
                  </n-space>
                </div>
                <div class="pdf-viewer" ref="pdfViewerRef">
                  <iframe
                    v-if="selectedInvoiceDetail.file_url"
                    :src="
                      selectedInvoiceDetail.file_url +
                      '#toolbar=1&navpanes=0&scrollbar=1'
                    "
                    :style="{
                      width: '100%',
                      height: '100%',
                      transform: `scale(${pdfScale})`,
                      transformOrigin: 'top left',
                    }"
                    frameborder="0"
                  />
                  <div v-else class="pdf-placeholder">
                    <n-empty description="无法预览文件" />
                  </div>
                </div>
              </div>
            </n-grid-item>
          </n-grid>
        </div>

        <div
          v-else
          style="
            height: 400px;
            display: flex;
            align-items: center;
            justify-content: center;
          "
        >
          <n-spin size="large" />
        </div>
      </n-card>
    </n-modal>
  </div>
</template>

<script setup>
import { ref, onMounted, computed, h } from "vue";
import { useRoute } from "vue-router";
import { useMessage } from "naive-ui";
import {
  NSpace,
  NPageHeader,
  NCard,
  NGrid,
  NGridItem,
  NStatistic,
  NTag,
  NDataTable,
  NButton,
  NIcon,
  NSelect,
  NAlert,
  NModal,
  NDescriptions,
  NDescriptionsItem,
  NDivider,
  NEmpty,
  NSpin,
  NScrollbar,
} from "naive-ui";
import {
  RefreshOutline,
  CloseOutline,
  AddOutline,
  RemoveOutline,
} from "@vicons/ionicons5";
import api from "@/utils/api";
import dayjs from "dayjs";

const route = useRoute();
const message = useMessage();

// 路由参数
const setId = route.params.id;
const invoiceSetName = ref("");

// 数据状态
const loading = ref(false);
const auditData = ref({
  results: [],
  summary: {
    total_issues: 0,
    severity_counts: { info: 0, warn: 0, error: 0 },
    rule_counts: {},
    affected_invoices: 0,
    invoice_issues: {},
  },
  tasks: [],
});

// 筛选状态
const selectedSeverity = ref(null);
const selectedRule = ref(null);

// 发票详情模态框状态
const showInvoiceModal = ref(false);
const selectedInvoiceDetail = ref(null);
const pdfScale = ref(1);
const pdfViewerRef = ref(null);

// 计算属性
const summary = computed(() => auditData.value.summary);
const auditResults = computed(() => auditData.value.results);
const auditTasks = computed(() => auditData.value.tasks);

// 筛选选项
const severityOptions = [
  { label: "严重", value: "error" },
  { label: "警告", value: "warn" },
  { label: "提示", value: "info" },
];

const ruleOptions = computed(() => {
  const rules = Object.keys(summary.value.rule_counts);
  return rules.map((rule) => ({ label: rule, value: rule }));
});

// 筛选结果
const filteredResults = computed(() => {
  let results = auditResults.value;

  if (selectedSeverity.value) {
    results = results.filter((r) => r.severity === selectedSeverity.value);
  }

  if (selectedRule.value) {
    results = results.filter((r) => r.rule_name === selectedRule.value);
  }

  return results;
});

// 表格列配置
const resultColumns = [
  {
    title: "发票ID",
    key: "invoice_id",
    width: 80,
  },
  {
    title: "规则",
    key: "rule_name",
    width: 120,
  },
  {
    title: "严重程度",
    key: "severity",
    width: 100,
    render: (row) => {
      const typeMap = { error: "error", warn: "warning", info: "info" };
      const textMap = { error: "严重", warn: "警告", info: "提示" };
      return h(
        NTag,
        {
          type: typeMap[row.severity],
          size: "small",
        },
        {
          default: () => textMap[row.severity],
        },
      );
    },
  },
  {
    title: "问题描述",
    key: "detail",
    ellipsis: { tooltip: true },
  },
  {
    title: "操作",
    key: "actions",
    width: 100,
    render: (row) => {
      return h(
        NButton,
        {
          size: "small",
          type: "primary",
          text: true,
          onClick: () => viewInvoiceDetail(row.invoice_id),
        },
        { default: () => "查看发票" },
      );
    },
  },
];

// 发票项目表格列配置
const itemColumns = [
  { title: "名称", key: "name", width: 150, ellipsis: { tooltip: true } },
  { title: "数量", key: "quantity", width: 80 },
  { title: "单价", key: "unit_price", width: 100 },
  { title: "金额", key: "amount", width: 100 },
  { title: "税率", key: "tax_rate", width: 80 },
];

const taskColumns = [
  {
    title: "任务ID",
    key: "id",
    width: 80,
  },
  {
    title: "开始时间",
    key: "started_at",
    width: 160,
    render: (row) =>
      row.started_at
        ? dayjs(row.started_at).format("YYYY-MM-DD HH:mm:ss")
        : "-",
  },
  {
    title: "结束时间",
    key: "ended_at",
    width: 160,
    render: (row) =>
      row.ended_at ? dayjs(row.ended_at).format("YYYY-MM-DD HH:mm:ss") : "-",
  },
  {
    title: "状态",
    key: "status",
    width: 80,
    render: (row) => {
      const typeMap = {
        done: "success",
        running: "info",
        failed: "error",
        pending: "warning",
      };
      const textMap = {
        done: "完成",
        running: "运行中",
        failed: "失败",
        pending: "等待",
      };
      return h(
        NTag,
        {
          type: typeMap[row.status],
          size: "small",
        },
        {
          default: () => textMap[row.status],
        },
      );
    },
  },
  {
    title: "规则配置",
    key: "rules_json",
    ellipsis: { tooltip: true },
    render: (row) => {
      const rules = row.rules_json;
      const builtinRules = rules.builtin_rules || [];
      const customNl = rules.custom_nl || "";
      let description = "";

      if (builtinRules.length > 0) {
        description += `内置规则: ${builtinRules.join(", ")}`;
      }

      if (customNl) {
        if (description) description += "; ";
        description += `自定义规则: ${customNl.substring(0, 50)}${customNl.length > 50 ? "..." : ""}`;
      }

      return description || "无规则";
    },
  },
];

// 方法
const getSeverityPercent = (severity) => {
  const total = summary.value.total_issues;
  if (total === 0) return 0;
  return Math.round((summary.value.severity_counts[severity] / total) * 100);
};

const viewInvoiceDetail = async (invoiceId) => {
  try {
    showInvoiceModal.value = true;
    selectedInvoiceDetail.value = null;
    pdfScale.value = 1;

    // 加载发票详情
    const invoiceDetail = await api.invoices.get(invoiceId);
    selectedInvoiceDetail.value = invoiceDetail;
  } catch (error) {
    message.error("加载发票详情失败");
    console.error(error);
    showInvoiceModal.value = false;
  }
};

// 获取发票的审计问题
const getInvoiceIssues = (invoiceId) => {
  return auditResults.value.filter((result) => result.invoice_id === invoiceId);
};

// 获取识别状态类型
const getRecognitionStatusType = (status) => {
  switch (status) {
    case "complete":
      return "success";
    case "incomplete":
      return "warning";
    case "failed":
      return "error";
    default:
      return "default";
  }
};

// 获取识别状态文本
const getRecognitionStatusText = (status) => {
  switch (status) {
    case "complete":
      return "信息完整";
    case "incomplete":
      return "信息不完整";
    case "failed":
      return "识别失败";
    default:
      return "未知";
  }
};

// PDF预览控制方法
const zoomIn = () => {
  pdfScale.value = Math.min(pdfScale.value + 0.25, 3);
};

const zoomOut = () => {
  pdfScale.value = Math.max(pdfScale.value - 0.25, 0.25);
};

const resetZoom = () => {
  pdfScale.value = 1;
};

const openInNewTab = () => {
  if (selectedInvoiceDetail.value?.file_url) {
    window.open(selectedInvoiceDetail.value.file_url, "_blank");
  }
};

const loadData = async () => {
  try {
    loading.value = true;

    // 加载发票集信息
    const invoiceSet = await api.invoiceSets.get(setId);
    invoiceSetName.value = invoiceSet.name;

    // 加载审计结果
    const data = await api.auditResults.getBySet(setId);
    auditData.value = data;
  } catch (error) {
    message.error("加载审计结果失败");
    console.error(error);
  } finally {
    loading.value = false;
  }
};

const refreshData = async () => {
  await loadData();
  message.success("数据已刷新");
};

// 页面加载
onMounted(() => {
  loadData();
});
</script>

<style scoped>
.audit-results-container {
  padding: 16px;
}

.chart-container {
  padding: 16px 0;
}

.severity-chart {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.severity-item {
  display: flex;
  align-items: center;
  position: relative;
  height: 32px;
}

.severity-bar {
  height: 20px;
  border-radius: 4px;
  min-width: 2px;
  transition: width 0.3s ease;
}

.severity-item.error .severity-bar {
  background-color: #d03050;
}

.severity-item.warn .severity-bar {
  background-color: #f0a020;
}

.severity-item.info .severity-bar {
  background-color: #2080f0;
}

.severity-label {
  position: absolute;
  left: 8px;
  font-size: 12px;
  color: #fff;
  font-weight: 500;
  z-index: 1;
}

.rule-stats {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.rule-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 12px;
  background-color: #fafafa;
  border-radius: 6px;
}

.rule-name {
  font-weight: 500;
  color: #333;
}

.rule-counts {
  display: flex;
  gap: 4px;
}

.pdf-container {
  height: 100%;
  display: flex;
  flex-direction: column;
  border: 1px solid #e0e0e6;
  border-radius: 6px;
  overflow: hidden;
}

.pdf-toolbar {
  padding: 8px 12px;
  border-bottom: 1px solid #e0e0e6;
  background-color: #fafafa;
  display: flex;
  align-items: center;
  gap: 8px;
}

.pdf-viewer {
  flex: 1;
  overflow: auto;
  background-color: #f5f5f5;
  position: relative;
}

.pdf-placeholder {
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
}
</style>
