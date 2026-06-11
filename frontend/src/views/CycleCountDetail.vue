<template>
  <div>
    <div class="page-header">
      <el-button @click="goBack" :icon="ArrowLeft">返回</el-button>
      <h2 class="title">{{ countInfo?.count_no || '盘点详情' }}</h2>
      <div class="header-actions">
        <el-tag size="large" :type="statusTag(countInfo?.status)">{{ statusLabel(countInfo?.status) }}</el-tag>
      </div>
    </div>

    <el-row :gutter="16" class="stats-row">
      <el-col :span="6">
        <el-card shadow="hover">
          <div class="stat-item">
            <div class="stat-label">总项数</div>
            <div class="stat-value">{{ countInfo?.total_items || 0 }}</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover">
          <div class="stat-item">
            <div class="stat-label">已盘点</div>
            <div class="stat-value primary">{{ countInfo?.checked_items || 0 }}</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover">
          <div class="stat-item">
            <div class="stat-label">差异项</div>
            <div class="stat-value danger">{{ countInfo?.diff_items || 0 }}</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card shadow="hover">
          <div class="stat-item">
            <div class="stat-label">已调整</div>
            <div class="stat-value success">{{ countInfo?.adjusted_items || 0 }}</div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-card class="mb-4">
      <template #header>
        <div class="card-header">
          <span>盘点信息</span>
          <div class="actions">
            <el-button v-if="countInfo?.status === 'draft'" size="small" type="success" @click="doStart">开始盘点</el-button>
            <el-button v-if="countInfo?.status === 'in_progress'" size="small" type="warning" @click="doPause">暂停盘点</el-button>
            <el-button v-if="countInfo?.status === 'paused'" size="small" type="success" @click="doResume">恢复盘点</el-button>
            <el-button v-if="countInfo?.status === 'in_progress'" size="small" type="primary" @click="doComplete">完成盘点</el-button>
            <el-button v-if="countInfo?.status === 'completed' && hasUnconfirmedDiff" size="small" type="warning" @click="showDiffPanel = true">确认差异</el-button>
            <el-button v-if="countInfo?.status === 'completed' && hasConfirmedDiff" size="small" type="danger" @click="checkConflict">调整库存</el-button>
          </div>
        </div>
      </template>
      <el-descriptions :column="3" border size="small">
        <el-descriptions-item label="盘点单号">{{ countInfo?.count_no }}</el-descriptions-item>
        <el-descriptions-item label="盘点类型">{{ countInfo?.count_type }}</el-descriptions-item>
        <el-descriptions-item label="范围类型">{{ scopeTypeLabel(countInfo?.scope_type) }}</el-descriptions-item>
        <el-descriptions-item label="创建时间">{{ formatDate(countInfo?.created_at) }}</el-descriptions-item>
        <el-descriptions-item label="开始时间">{{ formatDate(countInfo?.started_at) }}</el-descriptions-item>
        <el-descriptions-item label="完成时间">{{ formatDate(countInfo?.completed_at) }}</el-descriptions-item>
        <el-descriptions-item label="操作人">{{ countInfo?.operator?.real_name || '-' }}</el-descriptions-item>
        <el-descriptions-item label="备注" :span="2">{{ countInfo?.remark || '-' }}</el-descriptions-item>
      </el-descriptions>
    </el-card>

    <el-card>
      <template #header>
        <div class="card-header">
          <span>盘点明细</span>
          <div class="filters">
            <el-radio-group v-model="itemFilter" size="small" @change="loadItems">
              <el-radio-button value="all">全部</el-radio-button>
              <el-radio-button value="pending">待盘点</el-radio-button>
              <el-radio-button value="checked">已盘点</el-radio-button>
              <el-radio-button value="diff">有差异</el-radio-button>
            </el-radio-group>
          </div>
        </div>
      </template>

      <el-table :data="items" border v-loading="itemsLoading">
        <el-table-column type="selection" width="55" v-if="showDiffPanel" />
        <el-table-column prop="location.name" label="库位" width="130" />
        <el-table-column prop="sku.name" label="商品" width="180" />
        <el-table-column prop="batch_no" label="批次" width="130" />
        <el-table-column prop="system_qty" label="系统库存" width="100" align="right" />
        <el-table-column prop="actual_qty" label="实盘数量" width="100" align="right">
          <template #default="{ row }">
            <span :style="{ color: row.diff_qty !== 0 && row.status !== 'pending' ? '#f56c6c' : '' }">
              {{ row.check_count > 0 ? row.actual_qty : '-' }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="diff_qty" label="差异" width="80" align="right">
          <template #default="{ row }">
            <span v-if="row.status !== 'pending'" :style="{ color: row.diff_qty > 0 ? '#67c23a' : (row.diff_qty < 0 ? '#f56c6c' : '') }">
              {{ row.diff_qty > 0 ? '+' : '' }}{{ row.diff_qty }}
            </span>
            <span v-else>-</span>
          </template>
        </el-table-column>
        <el-table-column prop="check_count" label="盘点次数" width="80" align="center" />
        <el-table-column prop="status" label="状态" width="110">
          <template #default="{ row }">
            <el-tag size="small" :type="itemStatusTag(row.status)">{{ itemStatusLabel(row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="180" fixed="right">
          <template #default="{ row }">
            <el-button v-if="countInfo?.status === 'in_progress'" size="small" type="primary" link @click="openRecordDialog(row)">
              {{ row.check_count > 0 ? '复盘' : '录入' }}
            </el-button>
            <el-button size="small" link @click="showRecords(row)">历史</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-dialog v-model="recordDialog" title="录入实盘数量" width="450px">
      <el-form :model="recordForm" label-width="100px">
        <el-form-item label="库位">{{ currentItem?.location?.name }}</el-form-item>
        <el-form-item label="商品">{{ currentItem?.sku?.name }}</el-form-item>
        <el-form-item label="批次">{{ currentItem?.batch_no }}</el-form-item>
        <el-form-item label="系统库存">{{ currentItem?.system_qty }}</el-form-item>
        <el-form-item label="实盘数量">
          <el-input-number v-model="recordForm.actual_qty" :min="0" :max="99999" style="width: 100%" />
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="recordForm.remark" type="textarea" :rows="2" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="recordDialog = false">取消</el-button>
        <el-button type="primary" @click="submitRecord" :loading="submitting">确认</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="recordsDialog" title="盘点历史记录" width="600px">
      <el-table :data="currentRecords" border size="small">
        <el-table-column prop="actual_qty" label="实盘数量" width="100" align="right" />
        <el-table-column prop="operator.real_name" label="操作人" width="100" />
        <el-table-column prop="created_at" label="时间">
          <template #default="{ row }">{{ formatDate(row.created_at) }}</template>
        </el-table-column>
        <el-table-column prop="remark" label="备注" />
      </el-table>
    </el-dialog>

    <el-dialog v-model="showDiffPanel" title="确认差异" width="700px">
      <div class="diff-tip">
        <el-alert type="warning" :closable="false" show-icon
          title="请仔细核对以下差异项，确认后将进入库存调整流程。" />
      </div>
      <el-table :data="diffItems" border size="small" @selection-change="onDiffSelect">
        <el-table-column type="selection" width="55" />
        <el-table-column prop="location.name" label="库位" width="100" />
        <el-table-column prop="sku.name" label="商品" width="150" />
        <el-table-column prop="batch_no" label="批次" width="100" />
        <el-table-column prop="system_qty" label="系统库存" width="90" align="right" />
        <el-table-column prop="actual_qty" label="实盘" width="80" align="right" />
        <el-table-column prop="diff_qty" label="差异" width="80" align="right">
          <template #default="{ row }">
            <span :style="{ color: row.diff_qty > 0 ? '#67c23a' : '#f56c6c' }">
              {{ row.diff_qty > 0 ? '+' : '' }}{{ row.diff_qty }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag size="small" :type="itemStatusTag(row.status)">{{ itemStatusLabel(row.status) }}</el-tag>
          </template>
        </el-table-column>
      </el-table>
      <template #footer>
        <el-button @click="showDiffPanel = false">取消</el-button>
        <el-button type="primary" @click="confirmDiff" :disabled="selectedDiffIds.length === 0">
          确认选中项 ({{ selectedDiffIds.length }})
        </el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="adjustDialog" title="库存调整确认" width="500px">
      <div class="conflict-info" v-if="conflictInfo">
        <el-alert :type="conflictInfo.has_conflict ? 'error' : 'success'" :closable="false" show-icon
          :title="conflictInfo.message" />
      </div>
      <div class="adjust-summary mt-4">
        <p>共 <strong>{{ confirmedDiffCount }}</strong> 项差异需要调整</p>
        <p class="adjust-tip">调整后将直接修改库存数量，并生成库存变动日志。</p>
      </div>
      <template #footer>
        <el-button @click="adjustDialog = false">取消</el-button>
        <el-button type="danger" @click="doAdjust" :loading="adjusting">确认调整</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ArrowLeft } from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import request from '../api/request.js'

const route = useRoute()
const router = useRouter()
const countId = route.params.id

const countInfo = ref(null)
const items = ref([])
const itemsLoading = ref(false)
const itemFilter = ref('all')

const recordDialog = ref(false)
const recordsDialog = ref(false)
const currentItem = ref(null)
const currentRecords = ref([])
const recordForm = ref({ actual_qty: 0, remark: '' })
const submitting = ref(false)

const showDiffPanel = ref(false)
const diffItems = ref([])
const selectedDiffIds = ref([])

const adjustDialog = ref(false)
const conflictInfo = ref(null)
const adjusting = ref(false)

const hasUnconfirmedDiff = computed(() => {
  return items.value.some(i => i.status === 'checked' && i.diff_qty !== 0)
})

const hasConfirmedDiff = computed(() => {
  return items.value.some(i => i.status === 'diff_confirmed')
})

const confirmedDiffCount = computed(() => {
  return items.value.filter(i => i.status === 'diff_confirmed').length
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

function itemStatusLabel(s) {
  const map = { pending: '待盘点', checked: '已盘点', diff_confirmed: '差异已确认', adjusted: '已调整' }
  return map[s] || s
}

function itemStatusTag(s) {
  const map = { pending: 'info', checked: 'primary', diff_confirmed: 'warning', adjusted: 'success' }
  return map[s] || ''
}

function goBack() {
  router.push('/cycle-count')
}

async function loadInfo() {
  countInfo.value = await request.get(`/cycle-count/${countId}`)
}

async function loadItems() {
  itemsLoading.value = true
  const params = {}
  if (itemFilter.value === 'pending') params.status = 'pending'
  else if (itemFilter.value === 'checked') params.status = 'checked'
  else if (itemFilter.value === 'diff') params.only_diff = true
  items.value = await request.get(`/cycle-count/${countId}/items`, { params })
  itemsLoading.value = false
}

async function doStart() {
  await ElMessageBox.confirm('确定开始盘点吗？', '提示', { type: 'warning' })
  await request.post(`/cycle-count/${countId}/start`)
  ElMessage.success('已开始盘点')
  loadInfo()
  loadItems()
}

async function doPause() {
  await ElMessageBox.confirm('确定暂停盘点吗？', '提示', { type: 'warning' })
  await request.post(`/cycle-count/${countId}/pause`)
  ElMessage.success('已暂停')
  loadInfo()
}

async function doResume() {
  await request.post(`/cycle-count/${countId}/resume`)
  ElMessage.success('已恢复')
  loadInfo()
}

async function doComplete() {
  try {
    await ElMessageBox.confirm('确定完成盘点吗？完成后将无法修改。', '提示', { type: 'warning' })
    await request.post(`/cycle-count/${countId}/complete`)
    ElMessage.success('盘点已完成')
    loadInfo()
    loadItems()
  } catch (e) {
    if (e.response?.data?.detail) {
      ElMessage.warning(e.response.data.detail)
    }
  }
}

function openRecordDialog(item) {
  currentItem.value = item
  recordForm.value = {
    actual_qty: item.check_count > 0 ? item.actual_qty : item.system_qty,
    remark: item.remark || '',
  }
  recordDialog.value = true
}

async function submitRecord() {
  submitting.value = true
  try {
    await request.post(`/cycle-count/item/${currentItem.value.id}/record`, recordForm.value)
    ElMessage.success('录入成功')
    recordDialog.value = false
    loadInfo()
    loadItems()
  } finally {
    submitting.value = false
  }
}

function showRecords(item) {
  currentItem.value = item
  currentRecords.value = item.records || []
  recordsDialog.value = true
}

function onDiffSelect(rows) {
  selectedDiffIds.value = rows.map(r => r.id)
}

async function confirmDiff() {
  if (selectedDiffIds.value.length === 0) {
    ElMessage.warning('请选择要确认的差异项')
    return
  }
  await request.post(`/cycle-count/${countId}/confirm-diff`, { item_ids: selectedDiffIds.value })
  ElMessage.success('差异已确认')
  showDiffPanel.value = false
  loadInfo()
  loadItems()
}

async function checkConflict() {
  conflictInfo.value = await request.get(`/cycle-count/${countId}/conflict-check`)
  adjustDialog.value = true
}

async function doAdjust() {
  try {
    await ElMessageBox.confirm('确认调整库存？此操作将直接修改库存数量。', '危险操作', {
      type: 'error',
      confirmButtonText: '确认调整',
      cancelButtonText: '取消',
    })
    adjusting.value = true
    const res = await request.post(`/cycle-count/${countId}/adjust`)
    ElMessage.success(res.message || '调整完成')
    adjustDialog.value = false
    loadInfo()
    loadItems()
  } catch (e) {
    if (e.response?.data?.detail) {
      ElMessage.warning(e.response.data.detail)
    }
  } finally {
    adjusting.value = false
  }
}

onMounted(() => {
  loadInfo()
  loadItems()
})
</script>

<style scoped>
.page-header {
  display: flex;
  align-items: center;
  gap: 16px;
  margin-bottom: 16px;
}
.title {
  margin: 0;
  font-size: 20px;
  flex: 1;
}
.header-actions {
  display: flex;
  gap: 12px;
}
.stats-row {
  margin-bottom: 16px;
}
.stat-item {
  text-align: center;
  padding: 8px 0;
}
.stat-label {
  color: #909399;
  font-size: 14px;
  margin-bottom: 8px;
}
.stat-value {
  font-size: 28px;
  font-weight: 600;
  color: #303133;
}
.stat-value.primary { color: #409eff; }
.stat-value.danger { color: #f56c6c; }
.stat-value.success { color: #67c23a; }
.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.actions {
  display: flex;
  gap: 8px;
}
.filters {
  display: flex;
  gap: 12px;
  align-items: center;
}
.diff-tip {
  margin-bottom: 16px;
}
.adjust-summary {
  padding: 16px;
  background: #f5f7fa;
  border-radius: 4px;
}
.adjust-summary p {
  margin: 8px 0;
}
.adjust-tip {
  color: #909399;
  font-size: 13px;
}
.mb-4 { margin-bottom: 16px; }
.mt-4 { margin-top: 16px; }
</style>
