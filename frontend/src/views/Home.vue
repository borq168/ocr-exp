<template>
  <div>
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
} from "naive-ui";
import {
  AddOutline,
  CloseOutline,
  DocumentTextOutline,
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
    width: 100,
    render: (row) => {
      return h(
        NButton,
        {
          size: "small",
          type: "primary",
          onClick: () => router.push(`/invoice-sets/${row.id}`),
        },
        { default: () => "详情" },
      );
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

// 页面加载时获取数据
onMounted(() => {
  loadInvoiceSets();

  // 自动刷新状态（简单实现）
  const timer = setInterval(loadInvoiceSets, 5000);

  // 组件卸载时清除定时器
  return () => clearInterval(timer);
});
</script>
