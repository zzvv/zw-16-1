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
            <el-button v-if="countInfo?.status === 'completed' && hasUnconfirmedDiff" size="small" type="warning" @click="openDiffPanel">确认差异</el-button>
            <el-button v-if="countInfo?.status === 'completed' && hasConfirmedDiff" size="small" type="danger" @click="openAdjustDialog">调整库存</el-button>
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

      <el-table :data="items" border v-loading="itemsLoading" row-key="id">
        <el-table-column prop="location.name" label="库位" width="120" />
        <el-table-column prop="sku.name" label="商品" width="170" />
        <el-table-column prop="batch_no" label="批次" width="120" />
        <el-table-column prop="system_qty" label="系统库存" width="90" align="right" />
        <el-table-column label="实盘(最终)" width="110" align="right">
          <template #default="{ row }">
            <template v-if="row.check_count > 0">
              <span :style="{ color: row.diff_qty !== 0 ? '#f56c6c' : '#67c23a', fontWeight: 600 }">
                {{ row.actual_qty }}
              </span>
              <el-tag v-if="row.final_record_id" size="small" type="success" effect="plain" class="ml-1">已确认</el-tag>
            </template>
            <span v-else style="color:#909399">-</span>
          </template>
        </el-table-column>
        <el-table-column label="差异" width="90" align="right">
          <template #default="{ row }">
            <span v-if="row.status !== 'pending'" :style="{ color: row.diff_qty > 0 ? '#67c23a' : (row.diff_qty < 0 ? '#f56c6c' : '') }">
              {{ row.diff_qty > 0 ? '+' : '' }}{{ row.diff_qty }}
            </span>
            <span v-else>-</span>
          </template>
        </el-table-column>
        <el-table-column label="调整方向" width="100" align="center">
          <template #default="{ row }">
            <el-tag v-if="row.adjust_direction === 'surplus'" size="small" type="success">盘盈入库</el-tag>
            <el-tag v-else-if="row.adjust_direction === 'loss'" size="small" type="danger">盘亏出库</el-tag>
            <span v-else>-</span>
          </template>
        </el-table-column>
        <el-table-column label="调整单号" width="140">
          <template #default="{ row }">
            <span v-if="row.adjust_order_no" style="color:#409eff">{{ row.adjust_order_no }}</span>
            <span v-else>-</span>
          </template>
        </el-table-column>
        <el-table-column prop="check_count" label="复盘次" width="70" align="center" />
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag size="small" :type="itemStatusTag(row.status)">{{ itemStatusLabel(row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <el-button v-if="countInfo?.status === 'in_progress'" size="small" type="primary" link @click="openRecordDialog(row)">
              {{ row.check_count > 0 ? '复盘' : '录入' }}
            </el-button>
            <el-button v-if="row.records && row.records.length > 0" size="small" link @click="showRecords(row)">
              记录
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-dialog v-model="recordDialog" title="录入实盘数量" width="480px">
      <el-form :model="recordForm" label-width="100px">
        <el-form-item label="库位">{{ currentItem?.location?.name }}</el-form-item>
        <el-form-item label="商品">{{ currentItem?.sku?.name }}</el-form-item>
        <el-form-item label="批次">{{ currentItem?.batch_no }}</el-form-item>
        <el-form-item label="系统库存">{{ currentItem?.system_qty }}</el-form-item>
        <el-form-item label="已复盘次数">{{ currentItem?.check_count || 0 }} 次</el-form-item>
        <el-form-item label="实盘数量" required>
          <el-input-number v-model="recordForm.actual_qty" :min="0" :max="99999" style="width: 100%" />
        </el-form-item>
        <el-form-item label="差异预览">
          <span :style="{ color: diffPreview > 0 ? '#67c23a' : (diffPreview < 0 ? '#f56c6c' : '') }">
            {{ diffPreview > 0 ? '+' : '' }}{{ diffPreview }}
            <small style="color:#909399;margin-left:8px">
              {{ diffPreview > 0 ? '（盘盈，将走入库调整）' : (diffPreview < 0 ? '（盘亏，将走出库调整）' : '（无差异）') }}
            </small>
          </span>
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="recordForm.remark" type="textarea" :rows="2" placeholder="可填写盘点说明，如破损、丢失原因等" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="recordDialog = false">取消</el-button>
        <el-button type="primary" @click="submitRecord" :loading="submitting">
          {{ currentItem?.check_count > 0 ? '提交复盘记录' : '提交盘点记录' }}
        </el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="recordsDialog" title="盘点历史记录 & 合并确认" width="700px">
      <div class="records-summary mb-4">
        <el-descriptions :column="3" border size="small">
          <el-descriptions-item label="商品">{{ currentItem?.sku?.name }}</el-descriptions-item>
          <el-descriptions-item label="库位">{{ currentItem?.location?.name }}</el-descriptions-item>
          <el-descriptions-item label="批次">{{ currentItem?.batch_no }}</el-descriptions-item>
          <el-descriptions-item label="系统库存">{{ currentItem?.system_qty }}</el-descriptions-item>
          <el-descriptions-item label="当前最终实盘">
            <span :style="{ fontWeight: 600, color: currentItem?.diff_qty ? '#f56c6c' : '#67c23a'}">{{ currentItem?.check_count > 0 ? currentItem.actual_qty : '-' }}</span>
          </el-descriptions-item>
          <el-descriptions-item label="盘点次数">{{ currentItem?.check_count || 0 }} 次</el-descriptions-item>
        </el-descriptions>
      </div>

      <el-alert v-if="(currentItem?.records?.length || 0) > 1"
        type="info" :closable="false" show-icon class="mb-4"
        title="多次盘点说明：您可以在下方选择任意一条历史记录作为最终盘点结果。选择后系统将自动更新差异数据。" />

      <el-table :data="currentRecords" border size="small">
        <el-table-column label="序号" width="60" align="center">
          <template #default="{ $index }">#{{ $index + 1 }}</template>
        </el-table-column>
        <el-table-column label="是否最终" width="90" align="center">
          <template #default="{ row }">
            <el-tag v-if="currentItem?.final_record_id === row.id" size="small" type="success">最终结果</el-tag>
            <span v-else style="color:#c0c4cc">-</span>
          </template>
        </el-table-column>
        <el-table-column prop="actual_qty" label="实盘数量" width="100" align="right">
          <template #default="{ row }">
            <span :style="{ color: getRecordDiff(row.actual_qty) !== 0 ? '#f56c6c' : '' }">{{ row.actual_qty }}</span>
          </template>
        </el-table-column>
        <el-table-column label="与系统差异" width="100" align="right">
          <template #default="{ row }">
            <span :style="{ color: getRecordDiff(row.actual_qty) > 0 ? '#67c23a' : (getRecordDiff(row.actual_qty) < 0 ? '#f56c6c' : '') }">
              {{ getRecordDiff(row.actual_qty) > 0 ? '+' : '' }}{{ getRecordDiff(row.actual_qty) }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="operator.real_name" label="操作人" width="100" />
        <el-table-column label="时间" width="160">
          <template #default="{ row }">{{ formatDate(row.created_at) }}</template>
        </el-table-column>
        <el-table-column prop="remark" label="备注" />
        <el-table-column label="操作" width="120" fixed="right" v-if="countInfo?.status !== 'completed' || (currentItem?.status === 'checked')">
          <template #default="{ row }">
            <el-button v-if="currentItem?.final_record_id !== row.id"
              size="small" type="primary" link @click="selectFinalRecord(row)">设为最终</el-button>
            <el-tag v-else size="small" type="success">已采纳</el-tag>
          </template>
        </el-table-column>
      </el-table>
    </el-dialog>

    <el-dialog v-model="showDiffPanel" title="差异确认（选择需要确认的差异项）" width="800px">
      <div class="diff-tip">
        <el-alert type="warning" :closable="false" show-icon
          title="请勾选需要确认的差异项。确认后，盘盈项将生成【调整入库单】，盘亏项将生成【盘亏出库单】进行库存修正。" />
      </div>
      <div class="diff-stats mt-4 mb-4">
        <el-tag type="success">盘盈（入库）：{{ diffSurplusCount }} 项，合计 +{{ diffSurplusQty }}</el-tag>
        <el-tag type="danger" style="margin-left:12px">盘亏（出库）：{{ diffLossCount }} 项，合计 {{ diffLossQty }}</el-tag>
      </div>
      <el-table ref="diffTableRef" :data="diffItems" border size="small"
        @selection-change="onDiffSelect" row-key="id" @select-all="onDiffSelectAll">
        <el-table-column type="selection" width="55" />
        <el-table-column label="调整方向" width="100" align="center">
          <template #default="{ row }">
            <el-tag v-if="row.diff_qty > 0" size="small" type="success">盘盈→入库</el-tag>
            <el-tag v-else size="small" type="danger">盘亏→出库</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="location.name" label="库位" width="100" />
        <el-table-column prop="sku.name" label="商品" width="140" />
        <el-table-column prop="batch_no" label="批次" width="100" />
        <el-table-column prop="system_qty" label="系统库存" width="80" align="right" />
        <el-table-column prop="actual_qty" label="实盘" width="70" align="right" />
        <el-table-column prop="diff_qty" label="差异" width="80" align="right">
          <template #default="{ row }">
            <span :style="{ color: row.diff_qty > 0 ? '#67c23a' : '#f56c6c', fontWeight: 600 }">
              {{ row.diff_qty > 0 ? '+' : '' }}{{ row.diff_qty }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="status" label="状态" width="90">
          <template #default="{ row }">
            <el-tag size="small" :type="itemStatusTag(row.status)">{{ itemStatusLabel(row.status) }}</el-tag>
          </template>
        </el-table-column>
      </el-table>
      <template #footer>
        <el-button @click="selectAllDiffItems">全选未确认</el-button>
        <el-button @click="showDiffPanel = false">取消</el-button>
        <el-button type="primary" @click="confirmDiff" :disabled="selectedDiffIds.length === 0">
          确认选中项 ({{ selectedDiffIds.length }})
        </el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="adjustDialog" title="库存调整确认" width="600px" :close-on-click-modal="false">
      <div class="conflict-info" v-if="conflictInfo">
        <el-alert :type="conflictInfo.has_conflict ? 'error' : 'success'" :closable="false" show-icon
          :title="conflictInfo.message" />
      </div>
      <div v-if="adjustPreview" class="adjust-preview mt-4">
        <h4>调整明细预览：</h4>
        <el-descriptions :column="2" border size="small">
          <el-descriptions-item label="盘盈入库项数">{{ adjustPreview.surplus_count }} 项</el-descriptions-item>
          <el-descriptions-item label="盘亏出库项数">{{ adjustPreview.loss_count }} 项</el-descriptions-item>
          <el-descriptions-item label="盘盈入库总量">
            <span style="color:#67c23a;font-weight:600">+{{ adjustPreview.surplus_qty }}</span>
          </el-descriptions-item>
          <el-descriptions-item label="盘亏出库总量">
            <span style="color:#f56c6c;font-weight:600">{{ adjustPreview.loss_qty }}</span>
          </el-descriptions-item>
        </el-descriptions>
        <div class="adjust-note mt-4">
          <p><strong>📦 盘盈调整：</strong>自动创建【入库单】（类型：调整入库），入库后系统库存数量增加</p>
          <p><strong>🗑️ 盘亏调整：</strong>自动创建【出库单】（类型：报损出库），出库后系统库存数量减少</p>
          <p><strong>📝 所有操作：</strong>自动记录库存变动日志（stock_logs），可在库存日志中追溯</p>
        </div>
      </div>
      <div v-if="conflictInfo?.has_conflict" class="conflict-warning mt-4">
        <el-alert type="warning" :closable="false" show-icon
          title="存在并发冲突：如有待处理出入库单，建议先完成或取消相关单据后再执行库存调整，否则可能导致库存数量不准确。" />
      </div>
      <template #footer>
        <el-button @click="adjustDialog = false">取消</el-button>
        <el-button type="danger" @click="doAdjust" :loading="adjusting">
          {{ conflictInfo?.has_conflict ? '强制确认调整' : '确认调整库存' }}
        </el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="resultDialog" title="调整结果" width="550px">
      <el-alert type="success" :closable="false" show-icon :title="adjustResult?.message" />
      <div class="result-detail mt-4">
        <el-descriptions :column="1" border size="small">
          <el-descriptions-item label="盘盈入库单号">
            <span style="color:#409eff" v-if="adjustResult?.surplus_order_no">{{ adjustResult.surplus_order_no }}</span>
            <span v-else style="color:#909399">无盘盈项</span>
          </el-descriptions-item>
          <el-descriptions-item label="盘亏出库单号">
            <span style="color:#409eff" v-if="adjustResult?.loss_order_no">{{ adjustResult.loss_order_no }}</span>
            <span v-else style="color:#909399">无盘亏项</span>
          </el-descriptions-item>
          <el-descriptions-item label="调整总项数">{{ adjustResult?.adjusted_count || 0 }} 项</el-descriptions-item>
        </el-descriptions>
      </div>
      <div class="result-tip mt-4">
        <p>💡 可在【入库管理】和【出库管理】页面查看生成的调整单据及详情。</p>
      </div>
      <template #footer>
        <el-button type="primary" @click="closeResultDialog">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch, nextTick } from 'vue'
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
const diffTableRef = ref(null)

const adjustDialog = ref(false)
const conflictInfo = ref(null)
const adjustPreview = ref(null)
const adjusting = ref(false)

const resultDialog = ref(false)
const adjustResult = ref(null)

const hasUnconfirmedDiff = computed(() => {
  return items.value.some(i => i.status === 'checked' && i.diff_qty !== 0)
})

const hasConfirmedDiff = computed(() => {
  return items.value.some(i => i.status === 'diff_confirmed')
})

const diffPreview = computed(() => {
  if (!currentItem.value) return 0
  return (recordForm.value.actual_qty || 0) - (currentItem.value.system_qty || 0)
})

const diffSurplusCount = computed(() => {
  return diffItems.value.filter(i => i.diff_qty > 0 && i.status === 'checked').length
})
const diffLossCount = computed(() => {
  return diffItems.value.filter(i => i.diff_qty < 0 && i.status === 'checked').length
})
const diffSurplusQty = computed(() => {
  return diffItems.value.filter(i => i.diff_qty > 0 && i.status === 'checked').reduce((s, i) => s + i.diff_qty, 0)
})
const diffLossQty = computed(() => {
  return diffItems.value.filter(i => i.diff_qty < 0 && i.status === 'checked').reduce((s, i) => s + i.diff_qty, 0)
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

function getRecordDiff(qty) {
  return qty - (currentItem.value?.system_qty || 0)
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
    await ElMessageBox.confirm('确定完成盘点吗？完成后将无法修改录入数据。', '提示', { type: 'warning' })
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
    const res = await request.post(`/cycle-count/item/${currentItem.value.id}/record`, recordForm.value)
    ElMessage.success(`${currentItem.value.check_count > 0 ? '复盘记录已提交' : '录入成功'}${recordForm.value.actual_qty !== currentItem.value.system_qty ? '，检测到差异' : ''}`)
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

async function selectFinalRecord(row) {
  try {
    await ElMessageBox.confirm(`确定采纳该记录（实盘数量：${row.actual_qty}）为最终盘点结果？`, '确认', { type: 'warning' })
    await request.post(`/cycle-count/item/${currentItem.value.id}/select-final`, { record_id: row.id })
    ElMessage.success('已更新最终盘点结果')
    loadInfo()
    loadItems()
    recordsDialog.value = false
  } catch (e) {
    // 取消时不提示
  }
}

async function openDiffPanel() {
  const all = await request.get(`/cycle-count/${countId}/items`, { params: { only_diff: true } })
  diffItems.value = all.filter(i => i.status === 'checked' || i.status === 'diff_confirmed')
  selectedDiffIds.value = []
  await nextTick()
  if (diffTableRef.value) {
    diffTableRef.value.clearSelection()
  }
  showDiffPanel.value = true
}

function onDiffSelect(rows) {
  selectedDiffIds.value = rows.map(r => r.id)
}

function onDiffSelectAll(selection) {
  selectedDiffIds.value = selection.map(r => r.id)
}

async function selectAllDiffItems() {
  await nextTick()
  if (diffTableRef.value) {
    const unchecked = diffItems.value.filter(i => i.status === 'checked')
    unchecked.forEach(i => {
      diffTableRef.value.toggleRowSelection(i, true)
    })
  }
}

async function confirmDiff() {
  if (selectedDiffIds.value.length === 0) {
    ElMessage.warning('请至少勾选一项需要确认的差异')
    return
  }
  try {
    await ElMessageBox.confirm(
      `确认 ${selectedDiffIds.value.length} 项差异？确认后盘盈项将生成【调整入库单】，盘亏项将生成【盘亏出库单】。`,
      '确认差异',
      { type: 'warning', confirmButtonText: '确认差异', cancelButtonText: '取消' }
    )
    const res = await request.post(`/cycle-count/${countId}/confirm-diff`, { item_ids: selectedDiffIds.value })
    ElMessage.success(res.message || `已确认 ${selectedDiffIds.value.length} 项差异`)
    showDiffPanel.value = false
    loadInfo()
    loadItems()
  } catch (e) {
    // 取消时不提示
  }
}

async function openAdjustDialog() {
  conflictInfo.value = await request.get(`/cycle-count/${countId}/conflict-check`)
  const confirmed = items.value.filter(i => i.status === 'diff_confirmed')
  adjustPreview.value = {
    surplus_count: confirmed.filter(i => i.diff_qty > 0).length,
    loss_count: confirmed.filter(i => i.diff_qty < 0).length,
    surplus_qty: confirmed.filter(i => i.diff_qty > 0).reduce((s, i) => s + i.diff_qty, 0),
    loss_qty: confirmed.filter(i => i.diff_qty < 0).reduce((s, i) => s + i.diff_qty, 0),
  }
  adjustDialog.value = true
}

async function doAdjust() {
  try {
    await ElMessageBox.confirm(
      `确认执行库存调整？\n此操作将自动创建出入库单并修改实际库存数量，操作不可撤销！`,
      '⚠️ 危险操作',
      {
        type: 'error',
        confirmButtonText: '确认调整',
        cancelButtonText: '取消',
        confirmButtonClass: 'el-button--danger',
      }
    )
    adjusting.value = true
    adjustResult.value = await request.post(`/cycle-count/${countId}/adjust`)
    adjustDialog.value = false
    resultDialog.value = true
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

function closeResultDialog() {
  resultDialog.value = false
  adjustResult.value = null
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
.diff-stats .el-tag {
  font-size: 13px;
}
.adjust-preview h4 {
  margin: 0 0 12px;
  font-size: 14px;
  color: #303133;
}
.adjust-note {
  background: #f5f7fa;
  padding: 12px 16px;
  border-radius: 4px;
  font-size: 13px;
  color: #606266;
}
.adjust-note p {
  margin: 6px 0;
}
.conflict-warning {
  animation: pulse 1.5s ease-in-out infinite;
}
@keyframes pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.75; }
}
.result-detail h4 {
  margin: 0 0 12px;
}
.result-tip {
  font-size: 13px;
  color: #909399;
  padding: 8px 12px;
  background: #f0f9eb;
  border-radius: 4px;
}
.result-tip p {
  margin: 0;
}
.mb-4 { margin-bottom: 16px; }
.mt-4 { margin-top: 16px; }
.ml-1 { margin-left: 6px; }
</style>
