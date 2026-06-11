<template>
  <div>
    <el-row :gutter="12" class="mb-4">
      <el-col :span="5">
        <el-select v-model="filter.status" placeholder="状态筛选" clearable style="width: 100%">
          <el-option label="草稿" value="draft" />
          <el-option label="进行中" value="in_progress" />
          <el-option label="已暂停" value="paused" />
          <el-option label="已完成" value="completed" />
          <el-option label="已取消" value="cancelled" />
        </el-select>
      </el-col>
      <el-col :span="5">
        <el-select v-model="filter.scope_type" placeholder="盘点范围" clearable style="width: 100%">
          <el-option label="按库区" value="zone" />
          <el-option label="按库位" value="location" />
          <el-option label="按SKU" value="sku" />
          <el-option label="全仓" value="full" />
        </el-select>
      </el-col>
      <el-col :span="6">
        <el-button type="primary" @click="load" :icon="Search">查询</el-button>
        <el-button type="success" @click="createDialog = true" :icon="Plus">新建盘点</el-button>
      </el-col>
    </el-row>

    <el-table :data="list" border v-loading="loading">
      <el-table-column prop="count_no" label="盘点单号" width="160" />
      <el-table-column prop="scope_type" label="范围类型" width="100">
        <template #default="{ row }">{{ scopeTypeLabel(row.scope_type) }}</template>
      </el-table-column>
      <el-table-column label="盘点进度" width="150">
        <template #default="{ row }">
          <el-progress :percentage="progressPercent(row)" :stroke-width="12" />
        </template>
      </el-table-column>
      <el-table-column prop="total_items" label="总项数" width="80" />
      <el-table-column prop="diff_items" label="差异项" width="80">
        <template #default="{ row }">
          <span :style="{ color: row.diff_items > 0 ? '#f56c6c' : '' }">{{ row.diff_items }}</span>
        </template>
      </el-table-column>
      <el-table-column prop="status" label="状态" width="100">
        <template #default="{ row }">
          <el-tag :type="statusTag(row.status)">{{ statusLabel(row.status) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="operator.real_name" label="操作人" width="100" />
      <el-table-column prop="created_at" label="创建时间" width="160">
        <template #default="{ row }">{{ formatDate(row.created_at) }}</template>
      </el-table-column>
      <el-table-column label="操作" width="280" fixed="right">
        <template #default="{ row }">
          <el-button size="small" type="primary" link @click="goDetail(row)">详情</el-button>
          <el-button v-if="row.status === 'draft'" size="small" type="success" link @click="doStart(row)">开始</el-button>
          <el-button v-if="row.status === 'in_progress'" size="small" type="warning" link @click="doPause(row)">暂停</el-button>
          <el-button v-if="row.status === 'paused'" size="small" type="success" link @click="doResume(row)">恢复</el-button>
          <el-button v-if="row.status === 'in_progress'" size="small" type="primary" link @click="doComplete(row)">完成</el-button>
          <el-button v-if="!['completed','cancelled'].includes(row.status)" size="small" type="danger" link @click="doCancel(row)">取消</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="createDialog" title="新建盘点任务" width="600px">
      <el-form :model="createForm" label-width="100px">
        <el-form-item label="盘点类型">
          <el-select v-model="createForm.count_type" style="width: 100%">
            <el-option label="周期盘点" value="cycle" />
            <el-option label="随机盘点" value="random" />
            <el-option label="全面盘点" value="full" />
          </el-select>
        </el-form-item>
        <el-form-item label="盘点范围">
          <el-radio-group v-model="createForm.scope_type" @change="onScopeChange">
            <el-radio value="zone">按库区</el-radio>
            <el-radio value="location">按库位</el-radio>
            <el-radio value="sku">按SKU</el-radio>
            <el-radio value="full">全仓</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item v-if="createForm.scope_type === 'zone'" label="库区">
          <el-select v-model="createForm.scope_value" style="width: 100%">
            <el-option label="收货区" value="receiving" />
            <el-option label="存储区" value="storage" />
            <el-option label="拣货区" value="picking" />
            <el-option label="包装区" value="packing" />
            <el-option label="发货区" value="shipping" />
            <el-option label="冷链区" value="cold" />
            <el-option label="危险品区" value="dangerous" />
          </el-select>
        </el-form-item>
        <el-form-item v-if="createForm.scope_type === 'location'" label="库位">
          <el-select v-model="createForm.location_ids" multiple filterable style="width: 100%" placeholder="请选择库位">
            <el-option v-for="l in areaList" :key="l.id" :label="l.name" :value="l.id" />
          </el-select>
        </el-form-item>
        <el-form-item v-if="createForm.scope_type === 'sku'" label="SKU">
          <el-select v-model="createForm.sku_ids" multiple filterable style="width: 100%" placeholder="请选择SKU">
            <el-option v-for="s in skuList" :key="s.id" :label="s.name" :value="s.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="createForm.remark" type="textarea" :rows="2" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createDialog = false">取消</el-button>
        <el-button type="primary" @click="doCreate" :loading="creating">创建</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { Search, Plus } from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import request from '../api/request.js'

const router = useRouter()
const loading = ref(false)
const creating = ref(false)
const list = ref([])
const areaList = ref([])
const skuList = ref([])
const filter = ref({ status: '', scope_type: '' })
const createDialog = ref(false)
const createForm = ref({
  count_type: 'cycle',
  scope_type: 'zone',
  scope_value: 'storage',
  location_ids: [],
  sku_ids: [],
  remark: '',
})

function formatDate(d) {
  if (!d) return '-'
  return new Date(d).toLocaleString()
}

function scopeTypeLabel(t) {
  const map = { zone: '按库区', location: '按库位', sku: '按SKU', full: '全仓' }
  return map[t] || t
}

function statusLabel(s) {
  const map = { draft: '草稿', in_progress: '进行中', paused: '已暂停', completed: '已完成', cancelled: '已取消' }
  return map[s] || s
}

function statusTag(s) {
  const map = { draft: 'info', in_progress: 'primary', paused: 'warning', completed: 'success', cancelled: 'danger' }
  return map[s] || ''
}

function progressPercent(row) {
  if (!row.total_items) return 0
  return Math.round((row.checked_items / row.total_items) * 100)
}

function onScopeChange() {
  createForm.value.scope_value = ''
  createForm.value.location_ids = []
  createForm.value.sku_ids = []
}

async function load() {
  loading.value = true
  const params = {}
  if (filter.value.status) params.status = filter.value.status
  if (filter.value.scope_type) params.scope_type = filter.value.scope_type
  list.value = await request.get('/cycle-count', { params })
  loading.value = false
}

async function doCreate() {
  const data = { ...createForm.value }
  if (data.scope_type === 'zone' && !data.scope_value) {
    ElMessage.warning('请选择库区')
    return
  }
  if (data.scope_type === 'location' && (!data.location_ids || data.location_ids.length === 0)) {
    ElMessage.warning('请选择库位')
    return
  }
  if (data.scope_type === 'sku' && (!data.sku_ids || data.sku_ids.length === 0)) {
    ElMessage.warning('请选择SKU')
    return
  }
  creating.value = true
  try {
    await request.post('/cycle-count', data)
    ElMessage.success('创建成功')
    createDialog.value = false
    load()
  } finally {
    creating.value = false
  }
}

function goDetail(row) {
  router.push(`/cycle-count/${row.id}`)
}

async function doStart(row) {
  await ElMessageBox.confirm('确定开始盘点吗？', '提示', { type: 'warning' })
  await request.post(`/cycle-count/${row.id}/start`)
  ElMessage.success('已开始盘点')
  load()
}

async function doPause(row) {
  await ElMessageBox.confirm('确定暂停盘点吗？', '提示', { type: 'warning' })
  await request.post(`/cycle-count/${row.id}/pause`)
  ElMessage.success('已暂停')
  load()
}

async function doResume(row) {
  await request.post(`/cycle-count/${row.id}/resume`)
  ElMessage.success('已恢复')
  load()
}

async function doComplete(row) {
  try {
    await ElMessageBox.confirm('确定完成盘点吗？完成后将无法修改。', '提示', { type: 'warning' })
    await request.post(`/cycle-count/${row.id}/complete`)
    ElMessage.success('盘点已完成')
    load()
  } catch (e) {
    if (e.response?.data?.detail) {
      ElMessage.warning(e.response.data.detail)
    }
  }
}

async function doCancel(row) {
  await ElMessageBox.confirm('确定取消盘点吗？', '提示', { type: 'warning' })
  await request.post(`/cycle-count/${row.id}/cancel`)
  ElMessage.success('已取消')
  load()
}

onMounted(async () => {
  areaList.value = await request.get('/warehouse/areas')
  skuList.value = await request.get('/skus?limit=1000')
  load()
})
</script>
