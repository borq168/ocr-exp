<template>
  <div>
    <!-- 技术架构展示区域 -->
    <n-card class="tech-showcase" style="margin-bottom: 24px;">
      <n-space vertical size="large">
        <!-- 标题区域 -->
        <n-space justify="space-between" align="center">
          <div class="title-section">
            <h1 class="main-title">🚀 智能发票OCR审计系统</h1>
            <p class="subtitle">基于大模型的发票识别与智能审计平台</p>
          </div>
          <n-space vertical align="end">
            <img src="/eric.webp" alt="Eric Cartman" class="eric-corner" />
            <n-tag type="info" size="large">实验性项目</n-tag>
            <div class="author-tag">Powered by Sen</div>
          </n-space>
        </n-space>
        
        <!-- 可折叠的技术栈展示 -->
        <n-collapse>
          <n-collapse-item title="🏗️ 技术架构" name="tech-stack">
            <div class="tech-architecture">
          <div class="tech-flow">
            <!-- 前端层 -->
            <div class="tech-layer frontend-layer">
              <div class="layer-title">前端层</div>
              <n-space justify="center">
                <div class="tech-item">
                  <n-icon size="28" color="#42b883"><code-outline /></n-icon>
                  <div>Vue 3</div>
                </div>
                <div class="tech-item">
                  <n-icon size="28" color="#646cff"><flash-outline /></n-icon>
                  <div>Vite</div>
                </div>
                <div class="tech-item">
                  <n-icon size="28" color="#18a058"><library-outline /></n-icon>
                  <div>Naive UI</div>
                </div>
              </n-space>
            </div>
            
            <!-- 连接线 -->
            <div class="connection-line"></div>
            
            <!-- 后端层 -->
            <div class="tech-layer backend-layer">
              <div class="layer-title">后端层</div>
              <n-space justify="center">
                <div class="tech-item">
                  <n-icon size="28" color="#009688"><server-outline /></n-icon>
                  <div>FastAPI</div>
                </div>
                <div class="tech-item">
                  <n-icon size="28" color="#ff6b35"><bulb-outline /></n-icon>
                  <div>Qwen3-32B</div>
                </div>
                <div class="tech-item">
                  <n-icon size="28" color="#4285f4"><chatbubbles-outline /></n-icon>
                  <div>通义千问</div>
                </div>
              </n-space>
            </div>
            
            <!-- 连接线 -->
            <div class="connection-line"></div>
            
            <!-- 存储层 -->
            <div class="tech-layer storage-layer">
              <div class="layer-title">存储层</div>
              <n-space justify="center">
                <div class="tech-item">
                  <n-icon size="28" color="#2196f3"><cloud-outline /></n-icon>
                  <div>MinIO</div>
                </div>
                <div class="tech-item">
                  <n-icon size="28" color="#dc382d"><server-outline /></n-icon>
                  <div>Redis</div>
                </div>
                <div class="tech-item">
                  <n-icon size="28" color="#003b57"><folder-outline /></n-icon>
                  <div>SQLite</div>
                </div>
              </n-space>
            </div>
          </div>
            </div>
            
            <!-- 系统特性 -->
            <div class="features-section">
              <h3 style="margin-bottom: 16px; text-align: center;">✨ 核心特性</h3>
              <n-space justify="center" wrap>
                <n-tag type="success" size="large" class="feature-tag">
                  <template #icon>
                    <n-icon><eye-outline /></n-icon>
                  </template>
                  智能OCR识别
                </n-tag>
                <n-tag type="warning" size="large" class="feature-tag">
                  <template #icon>
                    <n-icon><settings-outline /></n-icon>
                  </template>
                  自定义审计规则
                </n-tag>
                <n-tag type="info" size="large" class="feature-tag">
                  <template #icon>
                    <n-icon><chatbubble-outline /></n-icon>
                  </template>
                  交互式问答
                </n-tag>
                <n-tag type="error" size="large" class="feature-tag">
                  <template #icon>
                    <n-icon><cube-outline /></n-icon>
                  </template>
                  容器化部署
                </n-tag>
              </n-space>
            </div>
            
            <!-- 项目信息 -->
            <div class="project-info">
              <n-space justify="space-between" align="center">
                <div class="version-info">
                  <n-text depth="3">Version 1.0.0 | 创建于 2024</n-text>
                </div>
                <div class="stats">
                  <n-space>
                    <n-statistic label="技术栈" value="8+" />
                    <n-statistic label="功能模块" value="5" />
                    <n-statistic label="部署方式" value="Docker" />
                  </n-space>
                </div>
              </n-space>
            </div>
          </n-collapse-item>
        </n-collapse>
      </n-space>
    </n-card>

    <!-- 原有的发票集管理内容 -->
    <n-space vertical size="large">
      <!-- 页面标题和上传按钮 -->
      <n-space justify="space-between" align="center">
        <h1>发票集管理</h1>
        <n-button type="primary" @click="showUploadModal = true">
          <template #icon>
            <n-icon><add-outline /></n-icon>
          </template>
          上传发票
        </n-button>
      </n-space>

      <!-- 发票集列表 -->
      <n-card>
        <n-data-table
          :columns="columns"
          :data="invoiceSets"
          :loading="loading"
          :pagination="pagination"
          remote
          @update:page="handlePageChange"
        />
      </n-card>
    </n-space>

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
          <n-form-item label="发票集名称" path="name">
            <n-input
              v-model:value="uploadForm.name"
              placeholder="请输入发票集名称"
            />
          </n-form-item>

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
  </div>
</template>

<script setup>
import { ref, onMounted, h } from "vue";
import { useRouter } from "vue-router";
import { useMessage } from "naive-ui";
import {
  NSpace,
  NButton,
  NIcon,
  NCard,
  NDataTable,
  NModal,
  NForm,
  NFormItem,
  NInput,
  NUpload,
  NUploadDragger,
  NText,
  NP,
  NTag,
  NStatistic,
  NCollapse,
  NCollapseItem,
} from "naive-ui";
import {
  AddOutline,
  CloseOutline,
  DocumentTextOutline,
  DownloadOutline,
  ServerOutline,
  BulbOutline,
  CloudOutline,
  FolderOutline,
  FlashOutline,
  LibraryOutline,
  ChatbubblesOutline,
  ChatbubbleOutline,
  EyeOutline,
  SettingsOutline,
  CubeOutline,
  CodeOutline, // 替换 LogoVue
} from "@vicons/ionicons5";
import api from "@/utils/api";
import dayjs from "dayjs";

const router = useRouter();
const message = useMessage();

// 数据状态
const invoiceSets = ref([]);
const loading = ref(false);
const pagination = ref({
  page: 1,
  pageSize: 10,
  itemCount: 0,
  showSizePicker: true,
  pageSizes: [5, 10, 20, 50],
});

// 上传相关状态
const showUploadModal = ref(false);
const uploading = ref(false);
const uploadFormRef = ref(null);
const uploadForm = ref({
  name: "",
  files: [],
});

// 下载相关状态
const downloadingIds = ref([]);

const uploadRules = {
  name: [{ required: true, message: "请输入发票集名称", trigger: "blur" }],
  files: [
    {
      required: true,
      validator: (rule, value) => {
        if (!value || value.length === 0) {
          return new Error("请选择要上传的文件");
        }
        return true;
      },
      trigger: "change",
    },
  ],
};

// 表格列配置
const columns = [
  {
    title: "发票集名称",
    key: "name",
    width: 200,
  },
  {
    title: "发票数量",
    key: "total_invoices",
    width: 100,
    render: (row) => h("span", row.total_invoices || 0),
  },
  {
    title: "创建时间",
    key: "created_at",
    width: 180,
    render: (row) => dayjs(row.created_at).format("YYYY-MM-DD HH:mm:ss"),
  },
  {
    title: "处理状态",
    key: "status",
    width: 120,
    render: (row) => {
      const statusMap = {
        pending: { type: "default", text: "待处理" },
        running: { type: "info", text: "处理中" },
        done: { type: "success", text: "已完成" },
        failed: { type: "error", text: "失败" },
      };
      const status = statusMap[row.status] || statusMap.pending;
      return h(NTag, { type: status.type }, { default: () => status.text });
    },
  },
  {
    title: "操作",
    key: "actions",
    width: 160,
    render: (row) => {
      return h("div", { style: "display: flex; gap: 8px;" }, [
        h(
          NButton,
          {
            size: "small",
            type: "primary",
            onClick: () => router.push(`/invoice-sets/${row.id}`),
          },
          { default: () => "详情" }
        ),
        h(
          NButton,
          {
            size: "small",
            type: "default",
            onClick: () => handleDownload(row),
            loading: downloadingIds.value.includes(row.id),
          },
          {
            default: () => "下载",
            icon: () => h(NIcon, null, { default: () => h(DownloadOutline) }),
          }
        ),
      ]);
    },
  },
];

// 加载发票集列表
const loadInvoiceSets = async () => {
  loading.value = true;
  try {
    const data = await api.invoiceSets.list();
    invoiceSets.value = data;
    pagination.value.itemCount = data.length;
  } catch (error) {
    message.error("加载发票集列表失败");
    console.error(error);
  } finally {
    loading.value = false;
  }
};

// 页码变化处理
const handlePageChange = (page) => {
  pagination.value.page = page;
  // 这里可以实现真正的分页逻辑
};

// 处理文件上传
const handleUpload = async () => {
  try {
    await uploadFormRef.value?.validate();

    uploading.value = true;

    // 1. 创建发票集
    const invoiceSet = await api.invoiceSets.create({
      name: uploadForm.value.name,
    });

    // 2. 上传文件
    const files = uploadForm.value.files.map((item) => item.file);
    await api.invoices.upload(invoiceSet.id, files);

    message.success("文件上传成功，正在后台处理...");

    // 重置表单
    uploadForm.value = { name: "", files: [] };
    showUploadModal.value = false;

    // 刷新列表
    await loadInvoiceSets();
  } catch (error) {
    message.error("上传失败，请重试");
    console.error(error);
  } finally {
    uploading.value = false;
  }
};

// 处理下载
const handleDownload = async (row) => {
  if (row.total_invoices === 0) {
    message.warning("该发票集中没有发票文件");
    return;
  }

  downloadingIds.value.push(row.id);
  
  try {
    const blob = await api.invoiceSets.download(row.id);
    
    // 创建下载链接
    const url = window.URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    
    // 生成文件名
    const timestamp = new Date().toISOString().slice(0, 10).replace(/-/g, '');
    link.download = `${row.name}_${timestamp}.zip`;
    
    // 触发下载
    document.body.appendChild(link);
    link.click();
    
    // 清理
    document.body.removeChild(link);
    window.URL.revokeObjectURL(url);
    
    message.success("下载成功");
  } catch (error) {
    message.error("下载失败，请重试");
    console.error('下载失败:', error);
  } finally {
    const index = downloadingIds.value.indexOf(row.id);
    if (index > -1) {
      downloadingIds.value.splice(index, 1);
    }
  }
};

// 页面加载时获取数据
onMounted(() => {
  loadInvoiceSets();

  // 自动刷新状态（简单实现）
  const timer = setInterval(loadInvoiceSets, 5000);

  // 组件卸载时清除定时器
  return () => clearInterval(timer);
});
</script>

<style scoped>
.tech-showcase {
  background: linear-gradient(135deg, #f8fafc 0%, #f1f5f9 100%);
  color: #334155;
  border-radius: 16px;
  overflow: hidden;
  position: relative;
  border: 1px solid #e2e8f0;
  box-shadow: 0 1px 3px 0 rgb(0 0 0 / 0.1), 0 1px 2px -1px rgb(0 0 0 / 0.1);
}

.tech-showcase::before {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: url('data:image/svg+xml,<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><defs><pattern id="grain" width="100" height="100" patternUnits="userSpaceOnUse"><circle cx="50" cy="50" r="0.5" fill="%23cbd5e1" opacity="0.3"/></pattern></defs><rect width="100" height="100" fill="url(%23grain)"/></svg>') repeat;
  pointer-events: none;
}

.main-title {
  margin: 0;
  font-size: 2.2rem;
  font-weight: 600;
  background: linear-gradient(45deg, #1e293b, #475569);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}

.subtitle {
  margin: 8px 0 0 0;
  font-size: 1rem;
  opacity: 0.7;
  font-weight: 400;
  color: #64748b;
}

.author-tag {
  font-size: 0.85rem;
  opacity: 0.6;
  font-style: italic;
  color: #64748b;
}

.tech-architecture {
  background: rgba(255, 255, 255, 0.6);
  border-radius: 12px;
  padding: 20px;
  backdrop-filter: blur(10px);
  border: 1px solid rgba(226, 232, 240, 0.5);
}

.tech-flow {
  display: flex;
  flex-direction: column;
  gap: 16px;
  align-items: center;
}

.tech-layer {
  background: rgba(255, 255, 255, 0.8);
  border-radius: 12px;
  padding: 16px 20px;
  width: 100%;
  max-width: 600px;
  backdrop-filter: blur(5px);
  border: 1px solid rgba(226, 232, 240, 0.3);
  box-shadow: 0 1px 2px 0 rgb(0 0 0 / 0.05);
}

.layer-title {
  text-align: center;
  font-weight: 600;
  margin-bottom: 12px;
  font-size: 1rem;
  color: #475569;
}

.tech-item {
  text-align: center;
  padding: 10px 14px;
  border-radius: 10px;
  background: rgba(255, 255, 255, 0.9);
  backdrop-filter: blur(5px);
  transition: all 0.3s ease;
  min-width: 75px;
  border: 1px solid rgba(226, 232, 240, 0.4);
  box-shadow: 0 1px 2px 0 rgb(0 0 0 / 0.05);
}

.tech-item:hover {
  transform: translateY(-1px);
  background: rgba(255, 255, 255, 1);
  box-shadow: 0 4px 6px -1px rgb(0 0 0 / 0.1), 0 2px 4px -2px rgb(0 0 0 / 0.1);
}

.tech-item div {
  margin-top: 6px;
  font-size: 0.8rem;
  font-weight: 500;
  color: #475569;
}

.connection-line {
  width: 2px;
  height: 16px;
  background: linear-gradient(to bottom, transparent, rgba(148, 163, 184, 0.6), transparent);
  margin: 6px 0;
}

.features-section {
  background: rgba(255, 255, 255, 0.7);
  border-radius: 12px;
  padding: 20px;
  backdrop-filter: blur(10px);
  border: 1px solid rgba(226, 232, 240, 0.3);
  margin-top: 16px;
}

.features-section h3 {
  color: #475569;
}

.feature-tag {
  padding: 6px 12px;
  font-weight: 500;
  font-size: 0.85rem;
}

.project-info {
  border-top: 1px solid rgba(226, 232, 240, 0.4);
  padding-top: 16px;
  margin-top: 16px;
}

.version-info {
  font-size: 0.85rem;
}

.stats .n-statistic {
  color: #475569;
}

/* 响应式设计 */
@media (max-width: 768px) {
  .main-title {
    font-size: 2rem;
  }
  
  .tech-flow {
    gap: 12px;
  }
  
  .tech-layer {
    padding: 12px 16px;
  }
  
  .tech-item {
    min-width: 60px;
    padding: 8px 12px;
  }
  
  .tech-item div {
    font-size: 0.75rem;
  }
}

/* 动画效果 */
@keyframes float {
  0%, 100% { transform: translateY(0px); }
  50% { transform: translateY(-5px); }
}

.tech-item {
  animation: float 3s ease-in-out infinite;
}

.tech-item:nth-child(2) {
  animation-delay: 0.5s;
}

.tech-item:nth-child(3) {
  animation-delay: 1s;
}

/* Eric Cartman 样式 */
.eric-corner {
  width: 35px;
  height: 35px;
  object-fit: contain;
  opacity: 0.6;
  transition: all 0.3s ease;
  border-radius: 50%;
  filter: grayscale(20%);
}

.eric-corner:hover {
  opacity: 1;
  transform: scale(1.1) rotate(5deg);
  filter: grayscale(0%);
}
</style>
