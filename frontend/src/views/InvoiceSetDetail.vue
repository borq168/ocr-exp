<template>
  <div>
    <n-space vertical size="large">
      <!-- 页面标题 -->
      <n-page-header @back="$router.push('/')">
        <template #title>
          {{ invoiceSet?.name || "发票集详情" }}
        </template>
        <template #subtitle>
          共 {{ invoiceSet?.total_invoices || 0 }} 张发票
        </template>
        <template #extra>
          <n-space>
            <n-button @click="refreshData" :loading="refreshing">
              <template #icon>
                <n-icon><refresh-outline /></n-icon>
              </template>
              刷新
            </n-button>
            <n-button @click="showUploadModal = true">
              <template #icon>
                <n-icon><cloud-upload-outline /></n-icon>
              </template>
              上传发票
            </n-button>
            <n-button
              type="primary"
              @click="reprocessInvoiceSet"
              :loading="reprocessing"
            >
              重新识别
            </n-button>
            <n-button type="primary" @click="showAuditModal = true">
              开始审计
            </n-button>
            <n-button @click="viewAuditResults"> 查看审计结果 </n-button>
          </n-space>
        </template>
      </n-page-header>

      <!-- 内容区域 -->
      <n-grid :cols="24" :x-gap="16">
        <!-- 左侧：发票列表 -->
        <n-grid-item :span="16">
          <!-- 识别状态统计 -->
          <n-card title="识别状态统计" style="margin-bottom: 16px" size="small">
            <template #header-extra>
              <n-button
                text
                size="small"
                @click="refreshData"
                :loading="refreshing"
              >
                <template #icon>
                  <n-icon><refresh-outline /></n-icon>
                </template>
              </n-button>
            </template>
            <n-space>
              <n-statistic label="总数" :value="recognitionSummary.total">
                <template #suffix>张</template>
              </n-statistic>
              <n-statistic label="完整" :value="recognitionSummary.complete">
                <template #suffix>
                  <n-tag type="success" size="small">张</n-tag>
                </template>
              </n-statistic>
              <n-statistic
                label="不完整"
                :value="recognitionSummary.incomplete"
              >
                <template #suffix>
                  <n-tag type="warning" size="small">张</n-tag>
                </template>
              </n-statistic>
              <n-statistic label="失败" :value="recognitionSummary.failed">
                <template #suffix>
                  <n-tag type="error" size="small">张</n-tag>
                </template>
              </n-statistic>
            </n-space>
          </n-card>

          <n-card title="发票列表">
            <n-data-table
              :columns="invoiceColumns"
              :data="invoices"
              :loading="loadingInvoices"
              size="small"
              max-height="600"
              virtual-scroll
            />
          </n-card>
        </n-grid-item>

        <!-- 右侧：问答面板 -->
        <n-grid-item :span="8">
          <n-card title="智能问答" size="small">
            <template #header-extra>
              <n-button text @click="clearChat">
                <template #icon>
                  <n-icon><trash-outline /></n-icon>
                </template>
                清空
              </n-button>
            </template>

            <n-space vertical size="small">
              <!-- 聊天记录 -->
              <div class="chat-container" ref="chatContainer">
                <div v-if="chatHistory.length === 0" class="chat-empty">
                  <n-text depth="3">
                    您可以询问关于此发票集的任何问题，例如：
                  </n-text>
                  <n-ul>
                    <n-li>总金额是多少？</n-li>
                    <n-li>有哪些商户？</n-li>
                    <n-li>金额最大的发票是哪张？</n-li>
                  </n-ul>
                </div>

                <div v-else>
                  <div
                    v-for="(chat, index) in chatHistory"
                    :key="index"
                    class="chat-item"
                  >
                    <n-card
                      size="small"
                      :class="
                        chat.type === 'user' ? 'user-message' : 'bot-message'
                      "
                    >
                      <div class="chat-content">
                        <div class="chat-role">
                          {{ chat.type === "user" ? "🙋‍♂️ 您" : "🤖 AI助手" }}
                        </div>
                        <div class="chat-text">{{ chat.content }}</div>
                      </div>
                    </n-card>
                  </div>
                </div>
              </div>

              <!-- 输入框 -->
              <n-input-group>
                <n-input
                  v-model:value="questionInput"
                  placeholder="请输入您的问题..."
                  @keyup.enter="askQuestion"
                  :disabled="asking"
                />
                <n-button type="primary" @click="askQuestion" :loading="asking">
                  发送
                </n-button>
              </n-input-group>
            </n-space>
          </n-card>
        </n-grid-item>
      </n-grid>
    </n-space>

    <!-- 审计任务对话框 -->
    <n-modal v-model:show="showAuditModal">
      <n-card
        style="width: 600px"
        title="配置审计规则"
        :bordered="false"
        size="huge"
        role="dialog"
        aria-modal="true"
      >
        <template #header-extra>
          <n-button quaternary circle @click="showAuditModal = false">
            <template #icon>
              <n-icon><close-outline /></n-icon>
            </template>
          </n-button>
        </template>

        <n-form :model="auditForm">
          <n-form-item label="内置规则">
            <n-checkbox-group v-model:value="auditForm.rules">
              <n-space vertical>
                <n-checkbox value="连号">连号检查</n-checkbox>
                <n-checkbox value="同日同商户">同日同商户多票</n-checkbox>
                <n-checkbox value="金额异常">金额异常检测</n-checkbox>
                <n-checkbox value="退补票">退补票识别</n-checkbox>
              </n-space>
            </n-checkbox-group>
          </n-form-item>

          <n-form-item label="自定义规则">
            <n-input
              v-model:value="auditForm.customRule"
              type="textarea"
              :rows="3"
              placeholder="请用自然语言描述审计规则，例如：找出金额大于1000元的发票"
            />
          </n-form-item>
        </n-form>

        <template #footer>
          <n-space justify="end">
            <n-button @click="showAuditModal = false">取消</n-button>
            <n-button type="primary" @click="startAudit" :loading="auditing">
              开始审计
            </n-button>
          </n-space>
        </template>
      </n-card>
    </n-modal>

    <!-- 发票详情对话框 -->
    <n-modal v-model:show="showInvoiceDetail">
      <n-card
        style="width: 800px; max-height: 80vh; overflow-y: auto"
        title="发票详情"
        :bordered="false"
        size="huge"
        role="dialog"
        aria-modal="true"
      >
        <template #header-extra>
          <n-button quaternary circle @click="showInvoiceDetail = false">
            <template #icon>
              <n-icon><close-outline /></n-icon>
            </template>
          </n-button>
        </template>

        <div v-if="selectedInvoice">
          <!-- 发票预览容器 - 置顶显示 -->
          <div style="margin-bottom: 16px">
            <n-card size="small">
              <template #header>
                <span>发票预览</span>
              </template>
              <n-spin :show="loadingPreview">
                <div style="text-align: center; min-height: 400px">
                  <iframe
                    v-if="selectedInvoice.file_url"
                    :src="convertMinioUrl(selectedInvoice.file_url)"
                    style="width: 100%; height: 500px; border: none"
                    @load="loadingPreview = false"
                    @error="loadingPreview = false"
                  />
                  <n-empty
                    v-else-if="!selectedInvoice.file_url"
                    description="无法预览此文件"
                  />
                </div>
              </n-spin>
            </n-card>
          </div>

          <n-divider>发票信息</n-divider>

          <n-descriptions label-placement="left" :column="2" bordered>
            <n-descriptions-item label="发票号码">
              {{ selectedInvoice.invoice_number }}
            </n-descriptions-item>
            <n-descriptions-item label="开票日期">
              {{ dayjs(selectedInvoice.issue_date).format("YYYY-MM-DD") }}
            </n-descriptions-item>
            <n-descriptions-item label="购买方">
              {{ selectedInvoice.buyer_name }}
            </n-descriptions-item>
            <n-descriptions-item label="销售方">
              {{ selectedInvoice.seller_name }}
            </n-descriptions-item>
            <n-descriptions-item label="价税合计" :span="2">
              ¥{{ selectedInvoice.amount_tax_incl }}
            </n-descriptions-item>
            <n-descriptions-item label="识别状态" :span="2">
              <n-tag
                :type="
                  getRecognitionStatusType(selectedInvoice.recognition_status)
                "
              >
                {{
                  getRecognitionStatusText(selectedInvoice.recognition_status)
                }}
              </n-tag>
            </n-descriptions-item>
          </n-descriptions>

          <n-divider>发票项目</n-divider>

          <n-data-table
            :columns="itemColumns"
            :data="selectedInvoice.raw_json?.items || []"
            size="small"
          />

          <n-divider>审计结果</n-divider>

          <div v-if="getInvoiceAuditResults(selectedInvoice.id).length === 0">
            <n-empty description="暂无审计结果" />
          </div>
          <div v-else>
            <n-space vertical size="small">
              <n-alert
                v-for="result in getInvoiceAuditResults(selectedInvoice.id)"
                :key="result.id"
                :type="
                  result.severity === 'error'
                    ? 'error'
                    : result.severity === 'warn'
                      ? 'warning'
                      : 'info'
                "
                :title="result.rule_name"
              >
                {{ result.detail }}
              </n-alert>
            </n-space>
          </div>
        </div>
      </n-card>
    </n-modal>

    <!-- 上传发票对话框 -->
    <n-modal v-model:show="showUploadModal">
      <n-card
        style="width: 600px"
        title="上传发票"
        :bordered="false"
        size="huge"
        role="dialog"
        aria-modal="true"
      >
        <template #header-extra>
          <n-button quaternary circle @click="showUploadModal = false">
            <template #icon>
              <n-icon><close-outline /></n-icon>
            </template>
          </n-button>
        </template>

        <n-form ref="uploadFormRef" :model="uploadForm" :rules="uploadRules">
          <n-form-item label="上传文件" path="files">
            <n-upload
              v-model:file-list="uploadForm.files"
              multiple
              :max="20"
              accept=".pdf,.jpg,.jpeg,.png"
              :show-file-list="true"
              :default-upload="false"
            >
              <n-upload-dragger>
                <div style="margin-bottom: 12px">
                  <n-icon size="48" :depth="3">
                    <document-text-outline />
                  </n-icon>
                </div>
                <n-text style="font-size: 16px">
                  点击或者拖拽文件到该区域来上传
                </n-text>
                <n-p depth="3" style="margin: 8px 0 0 0">
                  支持 PDF、JPG、JPEG、PNG 格式，最多20个文件
                </n-p>
                <n-p depth="3" style="margin: 4px 0 0 0; font-size: 12px">
                  💡 系统会自动检测并跳过重复文件
                </n-p>
              </n-upload-dragger>
            </n-upload>
          </n-form-item>
        </n-form>

        <template #footer>
          <n-space justify="end">
            <n-button @click="showUploadModal = false">取消</n-button>
            <n-button type="primary" @click="handleUpload" :loading="uploading">
              开始上传
            </n-button>
          </n-space>
        </template>
      </n-card>
    </n-modal>

    <!-- 删除发票确认对话框 -->
    <n-modal v-model:show="showDeleteModal">
      <n-card
        style="width: 500px"
        title="确认删除"
        :bordered="false"
        size="huge"
        role="dialog"
        aria-modal="true"
      >
        <template #header-extra>
          <n-button quaternary circle @click="showDeleteModal = false">
            <template #icon>
              <n-icon><close-outline /></n-icon>
            </template>
          </n-button>
        </template>

        <div v-if="invoiceToDelete">
          <n-alert type="warning" style="margin-bottom: 16px">
            删除后无法恢复，请谨慎操作！
          </n-alert>
          <p>确定要删除以下发票吗？</p>
          <n-descriptions
            label-placement="left"
            :column="1"
            bordered
            size="small"
          >
            <n-descriptions-item label="发票号码">
              {{ invoiceToDelete.invoice_number }}
            </n-descriptions-item>
            <n-descriptions-item label="销售方">
              {{ invoiceToDelete.seller_name }}
            </n-descriptions-item>
            <n-descriptions-item label="金额">
              ¥{{ invoiceToDelete.amount_tax_incl }}
            </n-descriptions-item>
          </n-descriptions>
        </div>

        <template #footer>
          <n-space justify="end">
            <n-button @click="showDeleteModal = false">取消</n-button>
            <n-button
              type="error"
              @click="deleteInvoice"
              :loading="deletingInvoices.includes(invoiceToDelete?.id)"
            >
              确认删除
            </n-button>
          </n-space>
        </template>
      </n-card>
    </n-modal>
  </div>
</template>

<script setup>
import { ref, onMounted, nextTick, h } from "vue";
import { useRouter } from "vue-router";
import { useMessage } from "naive-ui";
import {
  NSpace,
  NPageHeader,
  NGrid,
  NGridItem,
  NCard,
  NDataTable,
  NButton,
  NIcon,
  NModal,
  NForm,
  NFormItem,
  NCheckboxGroup,
  NCheckbox,
  NInput,
  NInputGroup,
  NText,
  NUl,
  NLi,
  NDescriptions,
  NDescriptionsItem,
  NDivider,
  NEmpty,
  NAlert,
  NTag,
  NUpload,
  NUploadDragger,
  NP,
  NStatistic,
  NSpin,
} from "naive-ui";
import {
  CloseOutline,
  TrashOutline,
  CloudUploadOutline,
  DocumentTextOutline,
  RefreshOutline,
  EyeOutline,
} from "@vicons/ionicons5";
import api from "@/utils/api";
import dayjs from "dayjs";
import { convertMinioUrl } from "@/utils/fileUtils";

const props = defineProps({
  id: {
    type: String,
    required: true,
  },
});

const message = useMessage();
const $router = useRouter();

// 数据状态
const invoiceSet = ref(null);
const invoices = ref([]);
const auditResults = ref([]);
const loadingInvoices = ref(false);
const recognitionSummary = ref({
  total: 0,
  complete: 0,
  incomplete: 0,
  failed: 0,
});

// 问答相关状态
const chatHistory = ref([]);
const questionInput = ref("");
const asking = ref(false);
const chatContainer = ref(null);

// 审计相关状态
const showAuditModal = ref(false);
const auditing = ref(false);
const auditForm = ref({
  rules: [],
  customRule: "",
});

// 发票详情相关状态
const showInvoiceDetail = ref(false);
const selectedInvoice = ref(null);

// 上传相关状态
const showUploadModal = ref(false);
const uploading = ref(false);
const uploadFormRef = ref(null);
const uploadForm = ref({
  files: [],
});

const uploadRules = {
  files: [
    {
      required: true,
      message: "请选择要上传的文件",
      trigger: "change",
      validator: (rule, value) => {
        if (!value || value.length === 0) {
          return new Error("请选择要上传的文件");
        }
        return true;
      },
    },
  ],
};

// 重新识别相关状态
const reprocessing = ref(false);
const reprocessingInvoices = ref([]);

// 刷新相关状态
const refreshing = ref(false);

// 删除相关状态
const deletingInvoices = ref([]);
const showDeleteModal = ref(false);
const invoiceToDelete = ref(null);

// 预览相关状态
const loadingPreview = ref(false);
const showPreview = ref(false);
const previewUrl = ref("");

// 发票列表表格列配置
const invoiceColumns = [
  {
    title: "发票号码",
    key: "invoice_number",
    width: 180,
    ellipsis: { tooltip: true },
  },
  {
    title: "开票日期",
    key: "issue_date",
    width: 120,
    render: (row) => dayjs(row.issue_date).format("MM-DD"),
  },
  {
    title: "销售方",
    key: "seller_name",
    width: 150,
    ellipsis: { tooltip: true },
  },
  {
    title: "金额",
    key: "amount_tax_incl",
    width: 100,
    render: (row) => `¥${row.amount_tax_incl}`,
  },
  {
    title: "识别状态",
    key: "recognition_status",
    width: 100,
    render: (row) => {
      let type, text;
      switch (row.recognition_status) {
        case "complete":
          type = "success";
          text = "完整";
          break;
        case "incomplete":
          type = "warning";
          text = "不完整";
          break;
        case "failed":
          type = "error";
          text = "失败";
          break;
        default:
          type = "default";
          text = "未知";
      }
      return h(NTag, { type, size: "small" }, { default: () => text });
    },
  },
  {
    title: "异常",
    key: "audit_status",
    width: 80,
    render: (row) => {
      const results = getInvoiceAuditResults(row.id);
      if (results.length === 0) return "";

      const hasError = results.some((r) => r.severity === "error");
      const hasWarn = results.some((r) => r.severity === "warn");

      if (hasError) {
        return h(
          NTag,
          { type: "error", size: "small" },
          { default: () => "严重" },
        );
      } else if (hasWarn) {
        return h(
          NTag,
          { type: "warning", size: "small" },
          { default: () => "警告" },
        );
      } else {
        return h(
          NTag,
          { type: "info", size: "small" },
          { default: () => "提醒" },
        );
      }
    },
  },
  {
    title: "操作",
    key: "actions",
    width: 160,
    render: (row) => {
      return h(
        NSpace,
        { size: "small" },
        {
          default: () => [
            h(
              NButton,
              {
                size: "small",
                type: "primary",
                text: true,
                onClick: () => showInvoiceDetailModal(row),
              },
              { default: () => "详情" },
            ),
            h(
              NButton,
              {
                size: "small",
                type: "warning",
                text: true,
                loading: reprocessingInvoices.value.includes(row.id),
                onClick: () => reprocessSingleInvoice(row.id),
              },
              { default: () => "重识别" },
            ),
            h(
              NButton,
              {
                size: "small",
                type: "error",
                text: true,
                loading: deletingInvoices.value.includes(row.id),
                onClick: () => confirmDeleteInvoice(row),
              },
              { default: () => "删除" },
            ),
          ],
        },
      );
    },
  },
];

// 发票项目表格列配置
const itemColumns = [
  { title: "名称", key: "name", width: 200 },
  { title: "数量", key: "quantity", width: 80 },
  { title: "单价", key: "unit_price", width: 100 },
  { title: "金额", key: "amount", width: 100 },
  { title: "税率", key: "tax_rate", width: 80 },
];

// 获取发票的审计结果
const getInvoiceAuditResults = (invoiceId) => {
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

// 显示发票详情
const showInvoiceDetailModal = (invoice) => {
  selectedInvoice.value = invoice;
  showInvoiceDetail.value = true;
  // 自动开始加载预览
  loadingPreview.value = true;
  // 模拟加载完成（实际由iframe的@load事件处理）
  if (!invoice.file_url) {
    loadingPreview.value = false;
  }
};

// 加载发票集信息
const loadInvoiceSet = async () => {
  try {
    const data = await api.invoiceSets.get(props.id);
    invoiceSet.value = data;
  } catch (error) {
    message.error("加载发票集信息失败");
    console.error(error);
  }
};

// 加载发票列表
const loadInvoices = async () => {
  loadingInvoices.value = true;
  try {
    const data = await api.invoiceSets.getInvoices(props.id);
    invoices.value = data;
  } catch (error) {
    message.error("加载发票列表失败");
    console.error(error);
  } finally {
    loadingInvoices.value = false;
  }
};

// 加载识别状态统计
const loadRecognitionSummary = async () => {
  try {
    const data = await api.invoiceSets.getRecognitionSummary(props.id);
    recognitionSummary.value = data;
  } catch (error) {
    console.error("加载识别状态统计失败:", error);
  }
};

// 开始审计
const startAudit = async () => {
  try {
    auditing.value = true;

    const auditTask = await api.auditTasks.create({
      set_id: parseInt(props.id),
      rules: auditForm.value.rules,
      custom_nl: auditForm.value.customRule,
    });

    message.success("审计任务已启动，正在后台执行...");
    showAuditModal.value = false;

    // 轮询获取审计结果
    const checkResults = async () => {
      try {
        const results = await api.auditTasks.getResults(auditTask.id);
        auditResults.value = results;
        if (results.length > 0) {
          message.success(`审计完成，发现 ${results.length} 个异常`);
        }
      } catch (error) {
        console.error("获取审计结果失败:", error);
      }
    };

    // 延迟检查结果
    setTimeout(checkResults, 3000);
  } catch (error) {
    message.error("启动审计失败");
    console.error(error);
  } finally {
    auditing.value = false;
  }
};

// 提问
const askQuestion = async () => {
  if (!questionInput.value.trim()) return;

  const question = questionInput.value.trim();
  questionInput.value = "";

  // 添加用户问题到聊天记录
  chatHistory.value.push({
    type: "user",
    content: question,
  });

  asking.value = true;

  try {
    const response = await api.qa.ask({
      set_id: parseInt(props.id),
      question: question,
    });

    // 添加AI回答到聊天记录
    chatHistory.value.push({
      type: "bot",
      content: response.answer,
    });

    // 滚动到底部
    await nextTick();
    if (chatContainer.value) {
      chatContainer.value.scrollTop = chatContainer.value.scrollHeight;
    }
  } catch (error) {
    message.error("提问失败，请重试");
    console.error(error);
  } finally {
    asking.value = false;
  }
};

// 清空聊天记录
const clearChat = () => {
  chatHistory.value = [];
};

// 刷新所有数据
const refreshData = async () => {
  try {
    refreshing.value = true;
    await Promise.all([
      loadInvoiceSet(),
      loadInvoices(),
      loadRecognitionSummary(),
    ]);
    message.success("数据已刷新");
  } catch (error) {
    message.error("刷新数据失败");
    console.error(error);
  } finally {
    refreshing.value = false;
  }
};

// 重新识别整个发票集
const reprocessInvoiceSet = async () => {
  try {
    reprocessing.value = true;
    await api.invoiceSets.reprocess(props.id);
    message.success("已开始重新识别发票集，正在自动刷新状态...");

    // 立即刷新一次数据
    await refreshData();

    // 设置定时刷新，监控识别进度
    const refreshInterval = setInterval(async () => {
      if (!reprocessing.value) {
        clearInterval(refreshInterval);
        return;
      }

      try {
        await Promise.all([loadInvoices(), loadRecognitionSummary()]);
      } catch (error) {
        console.error("定时刷新失败:", error);
      }
    }, 5000); // 每5秒刷新一次

    // 10秒后停止定时刷新
    setTimeout(() => {
      clearInterval(refreshInterval);
      reprocessing.value = false;
      message.info("识别任务可能仍在后台进行，您可以手动刷新查看最新状态");
    }, 30000); // 30秒后停止监控
  } catch (error) {
    message.error("启动重新识别失败");
    console.error(error);
    reprocessing.value = false;
  }
};

// 重新识别单个发票
const reprocessSingleInvoice = async (invoiceId) => {
  try {
    reprocessingInvoices.value.push(invoiceId);
    await api.invoices.reprocess(invoiceId);
    message.success("已开始重新识别发票，正在刷新状态...");

    // 立即刷新数据
    await Promise.all([loadInvoices(), loadRecognitionSummary()]);

    // 5秒后再次刷新确保状态更新
    setTimeout(async () => {
      try {
        await Promise.all([loadInvoices(), loadRecognitionSummary()]);
      } catch (error) {
        console.error("延迟刷新失败:", error);
      }
      reprocessingInvoices.value = reprocessingInvoices.value.filter(
        (id) => id !== invoiceId,
      );
    }, 5000);
  } catch (error) {
    message.error("启动重新识别失败");
    console.error(error);
    reprocessingInvoices.value = reprocessingInvoices.value.filter(
      (id) => id !== invoiceId,
    );
  }
};

// 确认删除发票
const confirmDeleteInvoice = (invoice) => {
  invoiceToDelete.value = invoice;
  showDeleteModal.value = true;
};

// 删除发票
const deleteInvoice = async () => {
  if (!invoiceToDelete.value) return;

  try {
    deletingInvoices.value.push(invoiceToDelete.value.id);

    await api.invoices.delete(invoiceToDelete.value.id);

    message.success("发票删除成功");
    showDeleteModal.value = false;
    invoiceToDelete.value = null;

    // 刷新所有相关数据
    await refreshData();
  } catch (error) {
    message.error("删除发票失败，请重试");
    console.error(error);
  } finally {
    if (invoiceToDelete.value) {
      deletingInvoices.value = deletingInvoices.value.filter(
        (id) => id !== invoiceToDelete.value.id,
      );
    }
  }
};

// 处理文件上传
const handleUpload = async () => {
  try {
    // 直接检查文件，不使用表单验证
    if (!uploadForm.value.files || uploadForm.value.files.length === 0) {
      message.error("请先选择文件");
      return;
    }

    uploading.value = true;

    // 上传文件到当前发票集
    const files = uploadForm.value.files.map((item) => item.file || item);
    console.log("Files to upload:", files);

    // 过滤掉无效的文件
    const validFiles = files.filter((file) => file instanceof File);
    if (validFiles.length === 0) {
      message.error("没有有效的文件");
      return;
    }

    const result = await api.invoices.upload(props.id, validFiles);

    // 处理上传结果和重复文件提醒
    if (result.duplicates && result.duplicates.length > 0) {
      if (result.uploaded_count === 0) {
        message.warning(
          `所有 ${result.duplicates.length} 个文件都已存在，未上传任何文件`,
        );
        // 显示重复文件列表
        const duplicateList = result.duplicates.join("、");
        message.info(`重复文件：${duplicateList}`, {
          duration: 8000,
        });
      } else {
        message.success(
          `成功上传 ${result.uploaded_count} 个文件，跳过 ${result.duplicates.length} 个重复文件`,
        );
        // 显示重复文件列表
        const duplicateList = result.duplicates.join("、");
        message.warning(`重复文件已跳过：${duplicateList}`, {
          duration: 8000,
        });
      }
    } else {
      message.success("文件上传成功，正在处理中...");
    }

    // 重置表单
    uploadForm.value = { files: [] };
    showUploadModal.value = false;

    // 立即刷新数据
    await refreshData();

    // 设置定时刷新监控上传处理进度
    if (result.uploaded_count > 0) {
      const uploadRefreshInterval = setInterval(async () => {
        try {
          await Promise.all([loadInvoices(), loadRecognitionSummary()]);
        } catch (error) {
          console.error("定时刷新失败:", error);
        }
      }, 3000); // 每3秒刷新一次

      // 15秒后停止监控
      setTimeout(() => {
        clearInterval(uploadRefreshInterval);
        message.info("文件可能仍在处理中，您可以手动刷新查看最新状态");
      }, 15000);
    }
  } catch (error) {
    console.error("Upload error details:", error);

    // 提供更具体的错误信息
    let errorMessage = "上传失败，请重试";
    if (error.response) {
      // 服务器返回错误
      if (error.response.status === 413) {
        errorMessage = "文件太大，请选择较小的文件";
      } else if (error.response.status === 400) {
        errorMessage = error.response.data?.detail || "请检查文件格式是否正确";
      } else if (error.response.status === 404) {
        errorMessage = "发票集不存在";
      } else {
        errorMessage = `服务器错误: ${error.response.status}`;
      }
    } else if (error.code === "NETWORK_ERROR") {
      errorMessage = "网络连接失败，请检查网络";
    }

    message.error(errorMessage);
  } finally {
    uploading.value = false;
  }
};

// 查看审计结果
const viewAuditResults = () => {
  $router.push(`/invoice-sets/${props.id}/audit-results`);
};

// 页面加载
onMounted(async () => {
  await loadInvoiceSet();
  await loadInvoices();
  await loadRecognitionSummary();
});
</script>

<style scoped>
.chat-container {
  height: 400px;
  overflow-y: auto;
  padding: 8px;
  border: 1px solid #e0e0e0;
  border-radius: 6px;
  background-color: #fafafa;
}

.chat-empty {
  text-align: center;
  padding: 20px;
}

.chat-item {
  margin-bottom: 12px;
}

.user-message {
  margin-left: 20px;
}

.bot-message {
  margin-right: 20px;
}

.chat-content {
  padding: 4px;
}

.chat-role {
  font-size: 12px;
  color: #666;
  margin-bottom: 4px;
}

.chat-text {
  font-size: 14px;
  line-height: 1.5;
}
</style>
