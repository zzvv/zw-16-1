from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
from app.core.database import get_db
from app.models.models import (
    CycleCount, CycleCountItem, CycleCountRecord,
    Inventory, WarehouseArea, StockLog,
    InboundOrder, OutboundOrder, InboundItem, OutboundItem,
    CycleCountStatus, CycleCountItemStatus,
)
from app.schemas.schemas import (
    CycleCountOut, CycleCountCreate,
    CycleCountItemOut, CycleCountRecordInput,
    CycleCountDiffConfirm, ConflictInfo,
)
from app.routers.auth import get_current_user

router = APIRouter()

def gen_count_no(db: Session) -> str:
    now = datetime.now()
    count = db.query(CycleCount).filter(
        CycleCount.created_at >= now.replace(hour=0, minute=0, second=0)
    ).count()
    return f"PD{now.strftime('%Y%m%d')}{str(count + 1).zfill(4)}"

def _collect_inventory(db: Session, scope_type: str, scope_value: Optional[str],
                       location_ids: Optional[List[int]], sku_ids: Optional[List[int]]) -> List:
    q = db.query(Inventory).filter(Inventory.quantity > 0)
    if scope_type == "zone" and scope_value:
        q = q.join(WarehouseArea).filter(WarehouseArea.zone == scope_value)
    elif scope_type == "location" and location_ids:
        q = q.filter(Inventory.location_id.in_(location_ids))
    elif scope_type == "sku" and sku_ids:
        q = q.filter(Inventory.sku_id.in_(sku_ids))
    return q.all()

@router.get("", response_model=List[CycleCountOut])
def list_cycle_counts(
    skip: int = 0, limit: int = 50,
    status: Optional[str] = None,
    scope_type: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    q = db.query(CycleCount).order_by(CycleCount.created_at.desc())
    if status:
        q = q.filter(CycleCount.status == status)
    if scope_type:
        q = q.filter(CycleCount.scope_type == scope_type)
    return q.offset(skip).limit(limit).all()

@router.get("/{count_id}", response_model=CycleCountOut)
def get_cycle_count(count_id: int, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    cc = db.query(CycleCount).filter(CycleCount.id == count_id).first()
    if not cc:
        raise HTTPException(status_code=404, detail="盘点任务不存在")
    return cc

@router.post("", response_model=CycleCountOut)
def create_cycle_count(data: CycleCountCreate, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    inv_list = _collect_inventory(db, data.scope_type, data.scope_value, data.location_ids, data.sku_ids)
    if not inv_list:
        raise HTTPException(status_code=400, detail="所选范围内无库存数据")

    cc = CycleCount(
        count_no=gen_count_no(db),
        count_type=data.count_type,
        scope_type=data.scope_type,
        scope_value=data.scope_value,
        status=CycleCountStatus.DRAFT,
        total_items=len(inv_list),
        checked_items=0,
        diff_items=0,
        adjusted_items=0,
        operator_id=current_user.id,
        remark=data.remark,
    )
    db.add(cc)
    db.flush()

    for inv in inv_list:
        item = CycleCountItem(
            count_id=cc.id,
            location_id=inv.location_id,
            sku_id=inv.sku_id,
            batch_no=inv.batch_no,
            system_qty=inv.quantity,
            actual_qty=0,
            diff_qty=0,
            check_count=0,
            status=CycleCountItemStatus.PENDING,
        )
        db.add(item)

    db.commit()
    db.refresh(cc)
    return cc

@router.post("/{count_id}/start", response_model=CycleCountOut)
def start_cycle_count(count_id: int, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    cc = db.query(CycleCount).filter(CycleCount.id == count_id).first()
    if not cc:
        raise HTTPException(status_code=404, detail="盘点任务不存在")
    if cc.status not in (CycleCountStatus.DRAFT, CycleCountStatus.PAUSED):
        raise HTTPException(status_code=400, detail="当前状态不允许开始盘点")
    cc.status = CycleCountStatus.IN_PROGRESS
    cc.started_at = datetime.now()
    cc.operator_id = current_user.id
    db.commit()
    db.refresh(cc)
    return cc

@router.post("/{count_id}/pause", response_model=CycleCountOut)
def pause_cycle_count(count_id: int, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    cc = db.query(CycleCount).filter(CycleCount.id == count_id).first()
    if not cc:
        raise HTTPException(status_code=404, detail="盘点任务不存在")
    if cc.status != CycleCountStatus.IN_PROGRESS:
        raise HTTPException(status_code=400, detail="只有进行中的盘点可以暂停")
    cc.status = CycleCountStatus.PAUSED
    cc.paused_at = datetime.now()
    db.commit()
    db.refresh(cc)
    return cc

@router.post("/{count_id}/resume", response_model=CycleCountOut)
def resume_cycle_count(count_id: int, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    cc = db.query(CycleCount).filter(CycleCount.id == count_id).first()
    if not cc:
        raise HTTPException(status_code=404, detail="盘点任务不存在")
    if cc.status != CycleCountStatus.PAUSED:
        raise HTTPException(status_code=400, detail="只有暂停的盘点可以恢复")
    cc.status = CycleCountStatus.IN_PROGRESS
    db.commit()
    db.refresh(cc)
    return cc

@router.post("/{count_id}/complete", response_model=CycleCountOut)
def complete_cycle_count(count_id: int, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    cc = db.query(CycleCount).filter(CycleCount.id == count_id).first()
    if not cc:
        raise HTTPException(status_code=404, detail="盘点任务不存在")
    if cc.status != CycleCountStatus.IN_PROGRESS:
        raise HTTPException(status_code=400, detail="只有进行中的盘点可以完成")
    unchecked = db.query(CycleCountItem).filter(
        CycleCountItem.count_id == count_id,
        CycleCountItem.status == CycleCountItemStatus.PENDING,
    ).count()
    if unchecked > 0:
        raise HTTPException(status_code=400, detail=f"还有 {unchecked} 项未盘点，请完成后再提交")
    cc.status = CycleCountStatus.COMPLETED
    cc.completed_at = datetime.now()
    db.commit()
    db.refresh(cc)
    return cc

@router.post("/{count_id}/cancel", response_model=CycleCountOut)
def cancel_cycle_count(count_id: int, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    cc = db.query(CycleCount).filter(CycleCount.id == count_id).first()
    if not cc:
        raise HTTPException(status_code=404, detail="盘点任务不存在")
    if cc.status in (CycleCountStatus.COMPLETED, CycleCountStatus.CANCELLED):
        raise HTTPException(status_code=400, detail="当前状态不允许取消")
    cc.status = CycleCountStatus.CANCELLED
    cc.completed_at = datetime.now()
    db.commit()
    db.refresh(cc)
    return cc

@router.get("/{count_id}/items", response_model=List[CycleCountItemOut])
def list_cycle_count_items(
    count_id: int,
    status: Optional[str] = None,
    only_diff: bool = False,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    cc = db.query(CycleCount).filter(CycleCount.id == count_id).first()
    if not cc:
        raise HTTPException(status_code=404, detail="盘点任务不存在")
    q = db.query(CycleCountItem).filter(CycleCountItem.count_id == count_id)
    if status:
        q = q.filter(CycleCountItem.status == status)
    if only_diff:
        q = q.filter(CycleCountItem.diff_qty != 0)
    return q.order_by(CycleCountItem.id.asc()).all()

@router.post("/item/{item_id}/record")
def record_count(item_id: int, data: CycleCountRecordInput,
                 db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    item = db.query(CycleCountItem).filter(CycleCountItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="盘点明细不存在")
    cc = db.query(CycleCount).filter(CycleCount.id == item.count_id).first()
    if cc.status != CycleCountStatus.IN_PROGRESS:
        raise HTTPException(status_code=400, detail="盘点任务未在进行中")

    record = CycleCountRecord(
        item_id=item.id,
        actual_qty=data.actual_qty,
        operator_id=current_user.id,
        remark=data.remark,
    )
    db.add(record)

    was_pending = item.status == CycleCountItemStatus.PENDING
    had_diff = item.diff_qty != 0

    item.check_count += 1
    item.actual_qty = data.actual_qty
    item.diff_qty = data.actual_qty - item.system_qty
    item.last_check_at = datetime.now()
    item.status = CycleCountItemStatus.CHECKED
    item.remark = data.remark

    db.flush()

    checked_count = db.query(CycleCountItem).filter(
        CycleCountItem.count_id == item.count_id,
        CycleCountItem.status != CycleCountItemStatus.PENDING,
    ).count()
    diff_count = db.query(CycleCountItem).filter(
        CycleCountItem.count_id == item.count_id,
        CycleCountItem.diff_qty != 0,
        CycleCountItem.status != CycleCountItemStatus.PENDING,
    ).count()

    cc.checked_items = checked_count
    cc.diff_items = diff_count

    db.commit()
    return {"message": "盘点记录已保存", "item_id": item.id}

@router.post("/{count_id}/confirm-diff")
def confirm_diffs(count_id: int, data: CycleCountDiffConfirm,
                  db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    cc = db.query(CycleCount).filter(CycleCount.id == count_id).first()
    if not cc:
        raise HTTPException(status_code=404, detail="盘点任务不存在")
    if cc.status != CycleCountStatus.COMPLETED:
        raise HTTPException(status_code=400, detail="只有已完成的盘点可以确认差异")

    for item_id in data.item_ids:
        item = db.query(CycleCountItem).filter(
            CycleCountItem.id == item_id,
            CycleCountItem.count_id == count_id,
        ).first()
        if not item:
            continue
        if item.diff_qty == 0:
            continue
        if item.status == CycleCountItemStatus.CHECKED:
            item.status = CycleCountItemStatus.DIFF_CONFIRMED

    db.commit()
    return {"message": "差异已确认"}

@router.get("/{count_id}/conflict-check", response_model=ConflictInfo)
def check_conflicts(count_id: int, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    cc = db.query(CycleCount).filter(CycleCount.id == count_id).first()
    if not cc:
        raise HTTPException(status_code=404, detail="盘点任务不存在")

    item_locations = db.query(CycleCountItem.location_id).filter(
        CycleCountItem.count_id == count_id,
        CycleCountItem.diff_qty != 0,
        CycleCountItem.status == CycleCountItemStatus.DIFF_CONFIRMED,
    ).distinct().all()
    location_ids = [r[0] for r in item_locations]

    pending_in = 0
    pending_out = 0

    if location_ids:
        pending_in = db.query(InboundItem).join(InboundOrder).filter(
            InboundItem.location_id.in_(location_ids),
            InboundOrder.status == "pending",
        ).count()
        pending_out = db.query(OutboundItem).join(OutboundOrder).filter(
            OutboundItem.location_id.in_(location_ids),
            OutboundOrder.status == "pending",
        ).count()

    has_conflict = (pending_in + pending_out) > 0
    msg = "无并发冲突，可以安全调整"
    if has_conflict:
        msg = f"检测到并发冲突：待处理入库{pending_in}项，待处理出库{pending_out}项，请谨慎操作"

    return ConflictInfo(
        has_conflict=has_conflict,
        pending_inbounds=pending_in,
        pending_outbounds=pending_out,
        message=msg,
    )

@router.post("/{count_id}/adjust")
def adjust_inventory(count_id: int, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    cc = db.query(CycleCount).filter(CycleCount.id == count_id).first()
    if not cc:
        raise HTTPException(status_code=404, detail="盘点任务不存在")
    if cc.status != CycleCountStatus.COMPLETED:
        raise HTTPException(status_code=400, detail="只有已完成的盘点可以调整库存")

    items = db.query(CycleCountItem).filter(
        CycleCountItem.count_id == count_id,
        CycleCountItem.diff_qty != 0,
        CycleCountItem.status == CycleCountItemStatus.DIFF_CONFIRMED,
    ).all()

    if not items:
        raise HTTPException(status_code=400, detail="没有需要调整的差异项")

    adjust_count = 0
    for item in items:
        inv = db.query(Inventory).filter(
            Inventory.sku_id == item.sku_id,
            Inventory.location_id == item.location_id,
            Inventory.batch_no == item.batch_no,
        ).first()
        if not inv:
            continue

        before_qty = inv.quantity
        inv.quantity = item.actual_qty
        inv.available_qty = inv.available_qty + item.diff_qty
        if inv.available_qty < 0:
            inv.available_qty = 0

        log = StockLog(
            sku_id=item.sku_id,
            location_id=item.location_id,
            batch_no=item.batch_no,
            change_qty=item.diff_qty,
            before_qty=before_qty,
            after_qty=item.actual_qty,
            biz_type="cycle_count_adjust",
            biz_no=cc.count_no,
            operator_id=current_user.id,
        )
        db.add(log)

        item.status = CycleCountItemStatus.ADJUSTED
        adjust_count += 1

    cc.adjusted_items = adjust_count
    db.commit()
    return {"message": f"已完成 {adjust_count} 项库存调整", "adjusted_count": adjust_count}
