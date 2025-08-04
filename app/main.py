"""
FastAPI主应用程序
"""

import asyncio
import hashlib
import json
import zipfile
from datetime import datetime
from io import BytesIO
from typing import List, Optional
from urllib.parse import quote
from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from sqlalchemy import func
from sqlmodel import Session, select

from .config import settings
from .database import create_db_and_tables, engine, get_session, migrate_database
from .models import (
    AuditResult,
    AuditResultRead,
    AuditTask,
    AuditTaskCreate,
    AuditTaskRead,
    Invoice,
    InvoiceRead,
    InvoiceSet,
    InvoiceSetCreate,
    InvoiceSetRead,
    QARequest,
    QAResponse,
    RecognitionStatus,
    TaskStatus,
)
from .services.audit import AuditService
from .services.ocr import OCRService
from .services.qa import QAService
from .services.storage import StorageService

# 创建FastAPI应用
app = FastAPI(
    title=settings.app_name,
    description="基于大模型的发票OCR与审计系统",
    version="1.0.0",
)

# CORS中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 初始化服务
storage_service = StorageService()
ocr_service = OCRService()
audit_service = AuditService()
qa_service = QAService()


@app.on_event("startup")
async def startup():
    """应用启动事件"""
    create_db_and_tables()
    migrate_database()
    print(f"🚀 {settings.app_name} 启动成功")


async def calculate_file_hash(file: UploadFile) -> str:
    """计算文件的MD5哈希值"""
    hasher = hashlib.md5()

    # 读取文件内容
    content = await file.read()
    hasher.update(content)

    # 重置文件指针到开始位置
    await file.seek(0)

    return hasher.hexdigest()


def check_duplicate_files(
    session: Session, set_id: int, file_hashes: List[str]
) -> List[str]:
    """检查重复文件，返回重复的文件哈希列表"""
    if not file_hashes:
        return []

    # 查询当前发票集中是否存在相同哈希的文件
    statement = select(Invoice.file_hash).where(
        Invoice.set_id == set_id, Invoice.file_hash.in_(file_hashes)
    )
    existing_hashes = session.exec(statement).all()
    return [hash_val for hash_val in existing_hashes if hash_val]


@app.get("/")
async def root():
    """根路径"""
    return {"message": f"欢迎使用{settings.app_name}"}


# 发票集API
@app.post("/invoice_sets", response_model=InvoiceSetRead)
async def create_invoice_set(
    invoice_set: InvoiceSetCreate, session: Session = Depends(get_session)
):
    """创建发票集"""
    db_invoice_set = InvoiceSet(**invoice_set.dict())
    session.add(db_invoice_set)
    session.commit()
    session.refresh(db_invoice_set)
    return db_invoice_set


@app.get("/invoice_sets", response_model=List[InvoiceSetRead])
async def get_invoice_sets(
    skip: int = 0, limit: int = 100, session: Session = Depends(get_session)
):
    """获取发票集列表"""
    statement = select(InvoiceSet).offset(skip).limit(limit)
    invoice_sets = session.exec(statement).all()
    return invoice_sets


@app.get("/invoice_sets/{set_id}", response_model=InvoiceSetRead)
async def get_invoice_set(set_id: int, session: Session = Depends(get_session)):
    """获取单个发票集"""
    invoice_set = session.get(InvoiceSet, set_id)
    if not invoice_set:
        raise HTTPException(status_code=404, detail="发票集不存在")
    return invoice_set


@app.get("/invoice_sets/{set_id}/download")
async def download_invoice_set(set_id: int, session: Session = Depends(get_session)):
    """下载发票集中的所有发票文件（ZIP格式）"""
    # 验证发票集存在
    invoice_set = session.get(InvoiceSet, set_id)
    if not invoice_set:
        raise HTTPException(status_code=404, detail="发票集不存在")
    
    # 获取发票集中的所有发票
    statement = select(Invoice).where(Invoice.set_id == set_id)
    invoices = session.exec(statement).all()
    
    if not invoices:
        raise HTTPException(status_code=400, detail="发票集中没有发票文件")
    
    # 创建ZIP文件
    zip_buffer = BytesIO()
    
    with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
        for invoice in invoices:
            try:
                # 从文件URL提取object_name
                if not invoice.file_url:
                    continue
                    
                url_parts = invoice.file_url.split(f"/{storage_service.bucket_name}/", 1)
                if len(url_parts) != 2:
                    continue
                    
                object_name = url_parts[1]
                
                # 获取文件内容
                file_content = storage_service.get_file_content(object_name)
                
                # 生成文件名（避免重复）
                filename = object_name.split('/')[-1] if '/' in object_name else object_name
                # 如果发票号不为空，使用发票号作为前缀
                if invoice.invoice_number:
                    name, ext = filename.rsplit('.', 1) if '.' in filename else (filename, '')
                    filename = f"{invoice.invoice_number}_{name}.{ext}" if ext else f"{invoice.invoice_number}_{name}"
                
                # 添加到ZIP文件
                zip_file.writestr(filename, file_content)
                
            except Exception as e:
                print(f"处理发票文件时出错 {invoice.id}: {e}")
                continue
    
    zip_buffer.seek(0)
    
    # 生成下载文件名
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    download_filename = f"{invoice_set.name}_{timestamp}.zip"
    
    # 对文件名进行URL编码以支持中文
    encoded_filename = quote(download_filename.encode('utf-8'))
    
    # 返回ZIP文件流
    return StreamingResponse(
        BytesIO(zip_buffer.read()),
        media_type="application/zip",
        headers={
            "Content-Disposition": f"attachment; filename*=UTF-8''{encoded_filename}"
        }
    )


# 发票上传API
@app.post("/invoices/upload")
async def upload_invoices(
    set_id: int = Form(...),
    files: List[UploadFile] = File(...),
    session: Session = Depends(get_session),
):
    """批量上传发票文件"""
    # 验证发票集存在
    invoice_set = session.get(InvoiceSet, set_id)
    if not invoice_set:
        raise HTTPException(status_code=404, detail="发票集不存在")

    # 验证文件格式
    for file in files:
        if not file.filename:
            raise HTTPException(status_code=400, detail="文件名不能为空")

        ext = file.filename.split(".")[-1].lower()
        if ext not in settings.upload.allowed_extensions:
            raise HTTPException(status_code=400, detail=f"不支持的文件格式: {ext}")

    # 计算文件哈希值并检查重复
    file_info = {}
    duplicate_files = []
    valid_files = []

    for file in files:
        try:
            file_hash = await calculate_file_hash(file)
            file_info[file.filename] = file_hash

            # 检查当前批次中是否有重复
            if file_hash in [
                info for info in file_info.values() if info != file_info[file.filename]
            ]:
                duplicate_files.append(file.filename)
                continue

            valid_files.append((file, file_hash))
        except Exception as e:
            print(f"计算文件哈希失败 {file.filename}: {e}")
            continue

    # 检查与数据库中现有文件的重复
    if valid_files:
        existing_hashes = check_duplicate_files(
            session, set_id, [file_hash for _, file_hash in valid_files]
        )

        # 过滤掉重复的文件
        final_valid_files = []
        for file, file_hash in valid_files:
            if file_hash in existing_hashes:
                duplicate_files.append(file.filename)
            else:
                final_valid_files.append((file, file_hash))

        valid_files = final_valid_files

    # 如果没有有效文件需要上传
    if not valid_files:
        if duplicate_files:
            return {
                "message": "所有文件都已存在，未上传任何文件",
                "duplicates": duplicate_files,
                "uploaded_count": 0,
                "set_id": set_id,
            }
        else:
            raise HTTPException(status_code=400, detail="没有有效的文件可上传")

    # 更新发票集状态为处理中（允许已完成的发票集继续上传新发票）
    if invoice_set.status != TaskStatus.RUNNING:
        invoice_set.status = TaskStatus.RUNNING
        session.add(invoice_set)
        session.commit()

    # 异步处理文件
    asyncio.create_task(process_uploaded_files(set_id, valid_files))

    response_message = f"已开始处理 {len(valid_files)} 个文件"
    if duplicate_files:
        response_message += f"，跳过 {len(duplicate_files)} 个重复文件"

    return {
        "message": response_message,
        "uploaded_count": len(valid_files),
        "duplicates": duplicate_files,
        "set_id": set_id,
    }


async def process_uploaded_files(set_id: int, files: List[tuple]):
    """异步处理上传的文件"""
    invoice_ids = []
    try:
        # 第一步：上传文件并立即入库，显示在前端
        with Session(engine) as session:
            invoice_set = session.get(InvoiceSet, set_id)
            if not invoice_set:
                raise HTTPException(status_code=404, detail="发票集不存在")

            for file, file_hash in files:
                # 上传到存储
                file_url = await storage_service.upload_file(
                    file, f"invoices/{set_id}/"
                )

                # 立即保存到数据库，识别状态为处理中
                invoice = Invoice(
                    set_id=set_id,
                    invoice_number="",  # 等待OCR识别
                    issue_date=datetime.now(),  # 临时日期，等待OCR识别
                    buyer_name="",  # 等待OCR识别
                    seller_name="",  # 等待OCR识别
                    amount_tax_incl=0,  # 等待OCR识别
                    raw_json={},  # 等待OCR识别
                    file_url=file_url,
                    file_hash=file_hash,  # 保存文件哈希
                    recognition_status=RecognitionStatus.INCOMPLETE,  # 标记为未完成识别
                )
                session.add(invoice)
                session.flush()  # 立即写入数据库但不提交事务
                invoice_ids.append(invoice.id)

            # 更新发票集状态和数量
            current_count = len(
                session.exec(select(Invoice).where(Invoice.set_id == set_id)).all()
            )
            invoice_set.total_invoices = current_count
            session.add(invoice_set)
            session.commit()  # 确保发票入库，前端可以看到

        # 第二步：异步进行OCR识别（使用独立的任务避免长时间持有连接）
        asyncio.create_task(process_ocr_for_invoices(invoice_ids))

    except Exception as e:
        print(f"处理文件时出错: {e}")
        # 使用独立的会话处理错误
        try:
            with Session(engine) as session:
                invoice_set = session.get(InvoiceSet, set_id)
                if invoice_set:
                    invoice_set.status = TaskStatus.FAILED
                    session.add(invoice_set)
                    session.commit()
        except Exception as db_error:
            print(f"更新发票集状态失败: {db_error}")


async def process_ocr_for_invoices(invoice_ids: List[int]):
    """异步进行OCR识别处理"""
    import time

    async def update_invoice_with_retry(
        invoice_id: int,
        ocr_result: dict,
        recognition_status: RecognitionStatus,
        max_retries: int = 3,
    ):
        """带重试机制的发票更新"""
        for attempt in range(max_retries):
            try:
                with Session(engine) as session:
                    invoice = session.get(Invoice, invoice_id)
                    if not invoice:
                        return False

                    # 更新发票数据
                    invoice.invoice_number = ocr_result.get("invoice_number", "")
                    try:
                        invoice.issue_date = datetime.strptime(
                            ocr_result.get("issue_date", "2024-01-01"), "%Y-%m-%d"
                        )
                    except ValueError:
                        invoice.issue_date = datetime.now()

                    invoice.buyer_name = ocr_result.get("buyer_info", {}).get(
                        "name", ""
                    )
                    invoice.seller_name = ocr_result.get("seller_info", {}).get(
                        "name", ""
                    )
                    invoice.amount_tax_incl = ocr_result.get(
                        "total_amount_inclusive_tax", {}
                    ).get("in_figures", 0)
                    invoice.raw_json = ocr_result
                    invoice.recognition_status = recognition_status

                    session.add(invoice)
                    session.commit()
                    return True

            except Exception as e:
                print(
                    f"更新发票 {invoice_id} 失败 (尝试 {attempt + 1}/{max_retries}): {e}"
                )
                if attempt < max_retries - 1:
                    await asyncio.sleep(1 * (attempt + 1))  # 指数退避
                else:
                    return False
        return False

    try:
        # 逐个处理发票，避免长时间持有数据库连接
        set_id = None
        for invoice_id in invoice_ids:
            try:
                # 获取发票信息
                with Session(engine) as session:
                    invoice = session.get(Invoice, invoice_id)
                    if not invoice:
                        continue
                    file_url = invoice.file_url
                    set_id = invoice.set_id

                # OCR识别（在数据库连接外进行）
                ocr_result, recognition_status = await ocr_service.extract_invoice_data(
                    file_url
                )

                # 更新发票数据（带重试机制）
                success = await update_invoice_with_retry(
                    invoice_id, ocr_result, recognition_status
                )
                if not success:
                    print(f"发票 {invoice_id} 更新失败，标记为失败状态")
                    await update_invoice_with_retry(
                        invoice_id, {}, RecognitionStatus.FAILED
                    )

            except Exception as e:
                print(f"处理发票 {invoice_id} 时出错: {e}")
                await update_invoice_with_retry(
                    invoice_id, {}, RecognitionStatus.FAILED
                )

        # 检查并更新发票集状态
        if set_id:
            await update_invoice_set_status(set_id)

    except Exception as e:
        print(f"OCR识别批处理时出错: {e}")


async def update_invoice_set_status(set_id: int, max_retries: int = 3):
    """更新发票集状态"""
    for attempt in range(max_retries):
        try:
            with Session(engine) as session:
                invoice_set = session.get(InvoiceSet, set_id)
                if not invoice_set:
                    return

                # 检查是否所有发票都已完成识别
                incomplete_count = len(
                    session.exec(
                        select(Invoice)
                        .where(Invoice.set_id == set_id)
                        .where(
                            Invoice.recognition_status == RecognitionStatus.INCOMPLETE
                        )
                    ).all()
                )

                if incomplete_count == 0:
                    invoice_set.status = TaskStatus.DONE
                    session.add(invoice_set)
                    session.commit()
                return

        except Exception as e:
            print(f"更新发票集状态失败 (尝试 {attempt + 1}/{max_retries}): {e}")
            if attempt < max_retries - 1:
                await asyncio.sleep(1 * (attempt + 1))


@app.get("/invoice_sets/{set_id}/invoices", response_model=List[InvoiceRead])
async def get_invoices_by_set(set_id: int, session: Session = Depends(get_session)):
    """获取发票集中的所有发票"""
    statement = select(Invoice).where(Invoice.set_id == set_id)
    invoices = session.exec(statement).all()
    return invoices


@app.get("/invoices/{invoice_id}", response_model=InvoiceRead)
async def get_invoice(invoice_id: int, session: Session = Depends(get_session)):
    """获取单个发票详情"""
    invoice = session.get(Invoice, invoice_id)
    if not invoice:
        raise HTTPException(status_code=404, detail="发票不存在")
    return invoice


@app.delete("/invoices/{invoice_id}")
async def delete_invoice(invoice_id: int, session: Session = Depends(get_session)):
    """删除单个发票"""
    # 验证发票存在
    invoice = session.get(Invoice, invoice_id)
    if not invoice:
        raise HTTPException(status_code=404, detail="发票不存在")

    # 从MinIO删除文件
    if invoice.file_url:
        try:
            # 从URL提取object_name (格式: http://endpoint/bucket/object_name)
            url_parts = invoice.file_url.split(f"/{storage_service.bucket_name}/", 1)
            if len(url_parts) == 2:
                object_name = url_parts[1]
                storage_service.delete_file(object_name)
        except Exception as e:
            print(f"删除MinIO文件失败: {e}")
            # 继续删除数据库记录，即使文件删除失败

    # 从数据库删除记录
    session.delete(invoice)
    session.commit()

    return {"message": "发票删除成功", "invoice_id": invoice_id}


# 审计任务API
@app.post("/audit_tasks", response_model=AuditTaskRead)
async def create_audit_task(
    audit_task: AuditTaskCreate, session: Session = Depends(get_session)
):
    """创建审计任务"""
    # 验证发票集存在
    invoice_set = session.get(InvoiceSet, audit_task.set_id)
    if not invoice_set:
        raise HTTPException(status_code=404, detail="发票集不存在")

    # 创建任务
    rules_json = {"builtin_rules": audit_task.rules, "custom_nl": audit_task.custom_nl}

    db_audit_task = AuditTask(
        set_id=audit_task.set_id, rules_json=rules_json, started_at=datetime.now()
    )
    session.add(db_audit_task)
    session.commit()
    session.refresh(db_audit_task)

    # 异步执行审计
    asyncio.create_task(run_audit_task(db_audit_task.id))

    return db_audit_task


@app.get("/invoice_sets/{set_id}/audit_tasks", response_model=List[AuditTaskRead])
async def get_audit_tasks_by_set(set_id: int, session: Session = Depends(get_session)):
    """获取发票集的审计任务列表"""
    statement = select(AuditTask).where(AuditTask.set_id == set_id)
    tasks = session.exec(statement).all()
    return tasks


@app.get("/audit_tasks/{task_id}", response_model=AuditTaskRead)
async def get_audit_task(task_id: int, session: Session = Depends(get_session)):
    """获取单个审计任务详情"""
    task = session.get(AuditTask, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="审计任务不存在")
    return task


async def run_audit_task(task_id: int):
    """异步执行审计任务"""
    try:
        with Session(engine) as session:
            task = session.get(AuditTask, task_id)
            task.status = TaskStatus.RUNNING
            session.add(task)
            session.commit()

            # 执行审计
            results = await audit_service.run_audit(task_id)

            # 保存结果
            for result in results:
                db_result = AuditResult(**result)
                session.add(db_result)

            task.status = TaskStatus.DONE
            task.ended_at = datetime.now()
            task.progress = 1.0
            session.add(task)
            session.commit()

    except Exception as e:
        print(f"审计任务执行失败: {e}")
        with Session(engine) as session:
            task = session.get(AuditTask, task_id)
            task.status = TaskStatus.FAILED
            session.add(task)
            session.commit()


@app.get("/audit_tasks/{task_id}/results", response_model=List[AuditResultRead])
async def get_audit_results(task_id: int, session: Session = Depends(get_session)):
    """获取审计结果"""
    statement = select(AuditResult).where(AuditResult.task_id == task_id)
    results = session.exec(statement).all()
    return results


@app.get("/invoice_sets/{set_id}/audit_results")
async def get_audit_results_by_set(
    set_id: int, session: Session = Depends(get_session)
):
    """获取发票集的所有审计结果及统计"""
    # 验证发票集存在
    invoice_set = session.get(InvoiceSet, set_id)
    if not invoice_set:
        raise HTTPException(status_code=404, detail="发票集不存在")

    # 获取所有审计任务
    tasks_statement = select(AuditTask).where(AuditTask.set_id == set_id)
    tasks = session.exec(tasks_statement).all()

    # 获取所有审计结果
    all_results = []
    for task in tasks:
        results_statement = select(AuditResult).where(AuditResult.task_id == task.id)
        results = session.exec(results_statement).all()
        for result in results:
            all_results.append(
                {
                    "id": result.id,
                    "task_id": result.task_id,
                    "invoice_id": result.invoice_id,
                    "rule_name": result.rule_name,
                    "severity": result.severity,
                    "detail": result.detail,
                    "evidence_url": result.evidence_url,
                }
            )

    # 统计审计结果
    severity_counts = {"info": 0, "warn": 0, "error": 0}
    rule_counts = {}
    invoice_issues = {}

    for result in all_results:
        # 按严重程度统计
        severity_counts[result["severity"]] += 1

        # 按规则统计
        rule_name = result["rule_name"]
        if rule_name not in rule_counts:
            rule_counts[rule_name] = {"total": 0, "info": 0, "warn": 0, "error": 0}
        rule_counts[rule_name]["total"] += 1
        rule_counts[rule_name][result["severity"]] += 1

        # 按发票统计
        invoice_id = result["invoice_id"]
        if invoice_id not in invoice_issues:
            invoice_issues[invoice_id] = {"total": 0, "info": 0, "warn": 0, "error": 0}
        invoice_issues[invoice_id]["total"] += 1
        invoice_issues[invoice_id][result["severity"]] += 1

    return {
        "results": all_results,
        "summary": {
            "total_issues": len(all_results),
            "severity_counts": severity_counts,
            "rule_counts": rule_counts,
            "affected_invoices": len(invoice_issues),
            "invoice_issues": invoice_issues,
        },
        "tasks": [
            {
                "id": task.id,
                "started_at": task.started_at,
                "ended_at": task.ended_at,
                "status": task.status,
                "rules_json": task.rules_json,
            }
            for task in tasks
        ],
    }


# 问答API
@app.post("/qa", response_model=QAResponse)
async def qa_endpoint(request: QARequest, session: Session = Depends(get_session)):
    """发票集问答"""
    # 验证发票集存在
    invoice_set = session.get(InvoiceSet, request.set_id)
    if not invoice_set:
        raise HTTPException(status_code=404, detail="发票集不存在")

    # 调用问答服务
    response = await qa_service.answer_question(request.set_id, request.question)
    return response


# OCR重新识别API
@app.post("/invoice_sets/{set_id}/reprocess")
async def reprocess_invoice_set(set_id: int, session: Session = Depends(get_session)):
    """重新识别整个发票集"""
    # 验证发票集存在
    invoice_set = session.get(InvoiceSet, set_id)
    if not invoice_set:
        raise HTTPException(status_code=404, detail="发票集不存在")

    # 获取发票集中的所有发票
    statement = select(Invoice).where(Invoice.set_id == set_id)
    invoices = session.exec(statement).all()

    if not invoices:
        raise HTTPException(status_code=400, detail="发票集中没有发票")

    # 更新发票集状态为处理中
    invoice_set.status = TaskStatus.RUNNING
    session.add(invoice_set)
    session.commit()

    # 异步重新处理发票
    asyncio.create_task(
        reprocess_invoices_task(set_id, [invoice.id for invoice in invoices])
    )

    return {
        "message": f"已开始重新识别发票集，共 {len(invoices)} 张发票",
        "set_id": set_id,
    }


@app.post("/invoices/{invoice_id}/reprocess")
async def reprocess_single_invoice(
    invoice_id: int, session: Session = Depends(get_session)
):
    """重新识别单个发票"""
    # 验证发票存在
    invoice = session.get(Invoice, invoice_id)
    if not invoice:
        raise HTTPException(status_code=404, detail="发票不存在")

    # 异步重新处理单个发票
    asyncio.create_task(reprocess_invoices_task(invoice.set_id, [invoice_id]))

    return {"message": "已开始重新识别发票", "invoice_id": invoice_id}


async def reprocess_invoices_task(set_id: int, invoice_ids: List[int]):
    """异步重新处理发票任务"""
    try:
        with Session(engine) as session:
            for invoice_id in invoice_ids:
                invoice = session.get(Invoice, invoice_id)
                if not invoice:
                    continue

                # 使用现有文件URL重新进行OCR识别
                ocr_result, recognition_status = await ocr_service.extract_invoice_data(
                    invoice.file_url
                )

                # 更新发票数据
                invoice.invoice_number = ocr_result.get("invoice_number", "")
                invoice.issue_date = datetime.strptime(
                    ocr_result.get("issue_date", "2024-01-01"), "%Y-%m-%d"
                )
                invoice.buyer_name = ocr_result.get("buyer_info", {}).get("name", "")
                invoice.seller_name = ocr_result.get("seller_info", {}).get("name", "")
                invoice.amount_tax_incl = ocr_result.get(
                    "total_amount_inclusive_tax", {}
                ).get("in_figures", 0)
                invoice.raw_json = ocr_result
                invoice.recognition_status = recognition_status

                session.add(invoice)

            # 更新发票集状态为完成
            invoice_set = session.get(InvoiceSet, set_id)
            invoice_set.status = TaskStatus.DONE
            session.add(invoice_set)
            session.commit()

    except Exception as e:
        print(f"重新处理发票时出错: {e}")
        with Session(engine) as session:
            invoice_set = session.get(InvoiceSet, set_id)
            invoice_set.status = TaskStatus.FAILED
            session.add(invoice_set)
            session.commit()


# 发票识别状态管理API
@app.put("/invoices/{invoice_id}/recognition_status")
async def update_recognition_status(
    invoice_id: int, status: RecognitionStatus, session: Session = Depends(get_session)
):
    """更新发票识别状态"""
    # 验证发票存在
    invoice = session.get(Invoice, invoice_id)
    if not invoice:
        raise HTTPException(status_code=404, detail="发票不存在")

    # 更新状态
    invoice.recognition_status = status
    session.add(invoice)
    session.commit()

    return {"message": "识别状态已更新", "invoice_id": invoice_id, "status": status}


@app.get("/invoice_sets/{set_id}/recognition_summary")
async def get_recognition_summary(set_id: int, session: Session = Depends(get_session)):
    """获取发票集识别状态统计"""
    # 验证发票集存在
    invoice_set = session.get(InvoiceSet, set_id)
    if not invoice_set:
        raise HTTPException(status_code=404, detail="发票集不存在")

    # 统计各状态的发票数量
    statement = (
        select(Invoice.recognition_status, func.count(Invoice.id))
        .where(Invoice.set_id == set_id)
        .group_by(Invoice.recognition_status)
    )
    results = session.exec(statement).all()

    summary = {"complete": 0, "incomplete": 0, "failed": 0, "total": 0}

    for status, count in results:
        if status == RecognitionStatus.COMPLETE:
            summary["complete"] = count
        elif status == RecognitionStatus.INCOMPLETE:
            summary["incomplete"] = count
        elif status == RecognitionStatus.FAILED:
            summary["failed"] = count
        summary["total"] += count

    return summary


# 健康检查
@app.get("/health")
async def health_check():
    """健康检查接口"""
    return {"status": "healthy", "timestamp": datetime.now()}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000, reload=settings.debug)
