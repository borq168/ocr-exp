"""
问答服务 - 基于发票集的交互式问答
支持多种大模型API调用
"""
import httpx
import json
import numpy as np
from typing import List, Dict, Any
from openai import AsyncOpenAI
from sqlmodel import Session, select
from ..database import engine
from ..models import Invoice, QAResponse
from ..config import settings
from ..logging_config import get_logger

logger = get_logger("qa_service")


class QAService:
    def __init__(self):
        self.base_url = settings.llm.base_url
        self.api_key = settings.llm.api_key
        self.text_model = settings.llm.text_model
        self.timeout = settings.llm.timeout
        self.temperature = settings.llm.temperature
        self.max_tokens = settings.llm.max_tokens
        
        # 初始化OpenAI客户端
        self.client = AsyncOpenAI(
            api_key=self.api_key,
            base_url=self.base_url,
            timeout=self.timeout
        )
        
    async def answer_question(self, set_id: int, question: str) -> QAResponse:
        """回答关于发票集的问题"""
        try:
            logger.info(f"处理问答请求: {question[:50]}...")
            
            with Session(engine) as session:
                # 获取发票集数据
                statement = select(Invoice).where(Invoice.set_id == set_id)
                invoices = session.exec(statement).all()
                
                if not invoices:
                    return QAResponse(
                        answer="该发票集中没有发票数据",
                        sources=[]
                    )
                
                # 准备发票数据用于问答
                invoice_data = []
                for invoice in invoices:
                    invoice_data.append({
                        "id": invoice.id,
                        "invoice_number": invoice.invoice_number,
                        "issue_date": invoice.issue_date.strftime("%Y-%m-%d"),
                        "buyer_name": invoice.buyer_name,
                        "seller_name": invoice.seller_name,
                        "amount_tax_incl": invoice.amount_tax_incl,
                        "total_amount_exclusive_tax": invoice.raw_json.get("total_amount_exclusive_tax", 0),
                        "items": invoice.raw_json.get("items", []),
                        "remarks": invoice.raw_json.get("remarks", ""),
                        "issuer": invoice.raw_json.get("issuer", "")
                    })
                
                # 简单相关性检索（基于关键词匹配）
                relevant_invoices = self._retrieve_relevant_invoices(
                    invoice_data, question
                )
                
                # 限制上下文长度，取前10张最相关的发票
                top_invoices = relevant_invoices[:10]
                
                # 构造问答提示词
                system_prompt = """你是一名专业的发票审计问答助手。请基于提供的发票数据回答用户的问题。

注意事项：
1. 仅根据提供的发票数据回答问题
2. 如果数据中没有相关信息，请明确说明"未找到相关信息"
3. 回答要准确、具体，提供具体的数字和事实依据
4. 可以进行简单的统计分析和计算
5. 回答要简洁明了，避免冗长的解释

发票数据格式说明：
- id: 发票ID
- invoice_number: 发票号码
- issue_date: 开票日期
- buyer_name: 购买方名称
- seller_name: 销售方名称
- amount: 价税合计金额
- items: 发票项目列表
- remarks: 备注信息"""
                
                user_prompt = f"""问题：{question}

相关发票数据：
{json.dumps(top_invoices, ensure_ascii=False, indent=2)}

请基于上述发票数据回答问题。"""
                
                # 调用OpenAI兼容格式API
                answer = await self._call_openai_text_api(system_prompt, user_prompt)
                
                # 提取引用的发票ID
                source_ids = [inv["id"] for inv in top_invoices]
                
                logger.info("问答处理完成")
                return QAResponse(
                    answer=answer,
                    sources=source_ids
                )
                        
        except Exception as e:
            logger.error(f"问答服务执行失败: {e}")
            return QAResponse(
                answer="问答处理出现错误，请稍后重试",
                sources=[]
            )
    
    
    async def _call_openai_text_api(self, system_prompt: str, user_prompt: str) -> str:
        """调用OpenAI兼容格式文本API"""
        try:
            response = await self.client.chat.completions.create(
                model=self.text_model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=self.temperature,
                max_tokens=self.max_tokens
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            raise Exception(f"OpenAI API调用失败: {str(e)}")
    
    
    def _retrieve_relevant_invoices(
        self, 
        invoices: List[Dict[str, Any]], 
        question: str
    ) -> List[Dict[str, Any]]:
        """简单的相关性检索（基于关键词匹配）"""
        try:
            # 提取问题中的关键词
            question_lower = question.lower()
            keywords = []
            
            # 商户名称相关
            seller_names = set()
            for invoice in invoices:
                if invoice["seller_name"]:
                    seller_names.add(invoice["seller_name"].lower())
            
            for seller in seller_names:
                if seller in question_lower:
                    keywords.append(("seller_name", seller))
            
            # 金额相关关键词
            amount_keywords = ["金额", "价格", "总额", "费用", "元", "钱"]
            if any(kw in question_lower for kw in amount_keywords):
                keywords.append(("amount", ""))
            
            # 日期相关关键词
            date_keywords = ["日期", "时间", "年", "月", "日", "今天", "昨天"]
            if any(kw in question_lower for kw in date_keywords):
                keywords.append(("date", ""))
            
            # 数量相关关键词
            count_keywords = ["多少", "几张", "数量", "总数", "个数"]
            if any(kw in question_lower for kw in count_keywords):
                keywords.append(("count", ""))
            
            # 如果没有找到特定关键词，返回所有发票
            if not keywords:
                return invoices
            
            # 计算相关性分数
            scored_invoices = []
            for invoice in invoices:
                score = 0
                
                for keyword_type, keyword_value in keywords:
                    if keyword_type == "seller_name":
                        if keyword_value in invoice["seller_name"].lower():
                            score += 2
                    elif keyword_type == "amount":
                        score += 1  # 所有发票都有金额信息
                    elif keyword_type == "date":
                        score += 1  # 所有发票都有日期信息
                    elif keyword_type == "count":
                        score += 1  # 计数相关，所有发票都相关
                
                scored_invoices.append((invoice, score))
            
            # 按分数排序
            scored_invoices.sort(key=lambda x: x[1], reverse=True)
            
            # 返回排序后的发票列表
            return [invoice for invoice, score in scored_invoices]
            
        except Exception as e:
            logger.warning(f"相关性检索失败: {e}")
            return invoices  # 出错时返回所有发票