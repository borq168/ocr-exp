"""
发票OCR与审计系统数据模型
基于SQLModel的数据库模型定义
"""
from datetime import datetime
from typing import List, Optional, Dict, Any
from sqlmodel import SQLModel, Field, Column, JSON, Relationship
from pydantic import BaseModel
from enum import Enum


class TaskStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running" 
    DONE = "done"
    FAILED = "failed"


class Severity(str, Enum):
    INFO = "info"
    WARN = "warn"
    ERROR = "error"


class RecognitionStatus(str, Enum):
    COMPLETE = "complete"      # 信息完整
    INCOMPLETE = "incomplete"  # 信息不完整
    FAILED = "failed"         # 识别失败


# 基础模型
class InvoiceSetBase(SQLModel):
    name: str = Field(index=True)
    total_invoices: int = Field(default=0)
    status: TaskStatus = Field(default=TaskStatus.PENDING)


class InvoiceSet(InvoiceSetBase, table=True):
    """发票集"""
    id: Optional[int] = Field(default=None, primary_key=True)
    created_at: datetime = Field(default_factory=datetime.now)
    
    # 关系
    invoices: List["Invoice"] = Relationship(back_populates="invoice_set")
    audit_tasks: List["AuditTask"] = Relationship(back_populates="invoice_set")


class InvoiceBase(SQLModel):
    set_id: int = Field(foreign_key="invoiceset.id")
    invoice_number: str = Field(index=True)
    issue_date: datetime
    buyer_name: str
    seller_name: str = Field(index=True) 
    amount_tax_incl: float
    raw_json: Dict[str, Any] = Field(sa_column=Column(JSON))
    file_url: str
    file_hash: Optional[str] = Field(index=True)  # 文件哈希值用于去重
    recognition_status: RecognitionStatus = Field(default=RecognitionStatus.COMPLETE)


class Invoice(InvoiceBase, table=True):
    """发票"""
    id: Optional[int] = Field(default=None, primary_key=True)
    
    # 关系
    invoice_set: Optional[InvoiceSet] = Relationship(back_populates="invoices")
    items: List["InvoiceItem"] = Relationship(back_populates="invoice")
    audit_results: List["AuditResult"] = Relationship(back_populates="invoice")


class InvoiceItemBase(SQLModel):
    invoice_id: int = Field(foreign_key="invoice.id")
    name: str
    quantity: Optional[float] = None
    unit_price: float
    amount: float


class InvoiceItem(InvoiceItemBase, table=True):
    """发票项目"""
    id: Optional[int] = Field(default=None, primary_key=True)
    
    # 关系
    invoice: Optional[Invoice] = Relationship(back_populates="items")


class AuditTaskBase(SQLModel):
    set_id: int = Field(foreign_key="invoiceset.id")
    rules_json: Dict[str, Any] = Field(sa_column=Column(JSON))
    status: TaskStatus = Field(default=TaskStatus.PENDING)
    progress: float = Field(default=0.0)


class AuditTask(AuditTaskBase, table=True):
    """审计任务"""
    id: Optional[int] = Field(default=None, primary_key=True)
    started_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None
    
    # 关系
    invoice_set: Optional[InvoiceSet] = Relationship(back_populates="audit_tasks")
    results: List["AuditResult"] = Relationship(back_populates="audit_task")


class AuditResultBase(SQLModel):
    task_id: int = Field(foreign_key="audittask.id")
    invoice_id: int = Field(foreign_key="invoice.id")
    rule_name: str
    severity: Severity
    detail: str
    evidence_url: Optional[str] = None


class AuditResult(AuditResultBase, table=True):
    """审计结果"""
    id: Optional[int] = Field(default=None, primary_key=True)
    
    # 关系
    audit_task: Optional[AuditTask] = Relationship(back_populates="results")
    invoice: Optional[Invoice] = Relationship(back_populates="audit_results")


# API响应模型
class InvoiceSetRead(InvoiceSetBase):
    id: int
    created_at: datetime


class InvoiceRead(InvoiceBase):
    id: int


class AuditTaskRead(AuditTaskBase):
    id: int
    started_at: Optional[datetime]
    ended_at: Optional[datetime]


class AuditResultRead(AuditResultBase):
    id: int


# 请求模型
class InvoiceSetCreate(SQLModel):
    name: str


class AuditTaskCreate(SQLModel):
    set_id: int
    rules: List[str] = []  # 内置规则名称
    custom_nl: str = ""    # 自然语言规则


class QARequest(BaseModel):
    set_id: int
    question: str


class QAResponse(BaseModel):
    answer: str
    sources: List[int] = []  # 相关发票ID列表