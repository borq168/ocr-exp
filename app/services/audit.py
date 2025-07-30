"""
审计服务 - 发票审计规则引擎
"""

import json
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

import httpx
from sqlmodel import Session, select

from ..config import settings
from ..database import engine
from ..logging_config import get_logger
from ..models import AuditTask, Invoice, Severity

logger = get_logger(__name__)


class AuditService:
    def __init__(self):
        self.base_url = settings.llm.base_url

        # 内置审计规则
        self.builtin_rules = {
            "连号": self._check_consecutive_numbers,
            "同日同商户": self._check_same_day_same_seller,
            "金额异常": self._check_amount_anomaly,
            "退补票": self._check_refund_supplement,
        }

    async def run_audit(self, task_id: int) -> List[Dict[str, Any]]:
        """执行审计任务"""
        results = []

        try:
            with Session(engine) as session:
                # 获取任务信息
                task = session.get(AuditTask, task_id)
                if not task:
                    logger.error(f"审计任务 {task_id} 不存在")
                    return results

                # 获取发票集中的所有发票
                statement = select(Invoice).where(Invoice.set_id == task.set_id)
                invoices = session.exec(statement).all()

                if not invoices:
                    logger.warning(f"发票集 {task.set_id} 中没有发票")
                    return results

                logger.info(f"开始执行审计任务 {task_id}，共 {len(invoices)} 张发票")

                rules_config = task.rules_json
                builtin_rules = rules_config.get("builtin_rules", [])
                custom_nl = rules_config.get("custom_nl", "")

                # 执行内置规则
                for rule_name in builtin_rules:
                    if rule_name in self.builtin_rules:
                        logger.info(f"执行规则: {rule_name}")
                        try:
                            rule_results = await self.builtin_rules[rule_name](
                                invoices, task_id
                            )
                            results.extend(rule_results)
                            logger.info(
                                f"规则 {rule_name} 执行完成，发现 {len(rule_results)} 个问题"
                            )
                        except Exception as e:
                            logger.error(f"规则 {rule_name} 执行失败: {e}")
                            raise

                # 执行自然语言规则
                if custom_nl.strip():
                    logger.info("执行自然语言规则")
                    try:
                        nl_results = await self._execute_natural_language_rule(
                            invoices, custom_nl, task_id
                        )
                        results.extend(nl_results)
                        logger.info(
                            f"自然语言规则执行完成，发现 {len(nl_results)} 个问题"
                        )
                    except Exception as e:
                        logger.error(f"自然语言规则执行失败: {e}")
                        raise

                logger.info(
                    f"审计任务 {task_id} 执行完成，共发现 {len(results)} 个问题"
                )
        except Exception as e:
            logger.error(f"审计任务 {task_id} 执行失败: {e}")
            raise

        return results

    async def _check_consecutive_numbers(
        self, invoices: List[Invoice], task_id: int
    ) -> List[Dict[str, Any]]:
        """检查连号发票"""
        results = []

        logger.info(f"开始检查连号发票，共 {len(invoices)} 张发票")

        try:
            # 按发票号码排序
            logger.info("开始排序发票")
            sorted_invoices = sorted(
                invoices,
                key=lambda x: (
                    int(x.invoice_number)
                    if x.invoice_number and x.invoice_number.isdigit()
                    else 0
                ),
            )
            logger.info("发票排序完成")

            for i in range(len(sorted_invoices) - 1):
                current = sorted_invoices[i]
                next_invoice = sorted_invoices[i + 1]

                # 检查是否为连续号码
                if (
                    current.invoice_number
                    and current.invoice_number.isdigit()
                    and next_invoice.invoice_number
                    and next_invoice.invoice_number.isdigit()
                ):

                    current_num = int(current.invoice_number)
                    next_num = int(next_invoice.invoice_number)

                    if next_num == current_num + 1:
                        results.append(
                            {
                                "task_id": task_id,
                                "invoice_id": next_invoice.id,
                                "rule_name": "连号",
                                "severity": Severity.WARN,
                                "detail": f"发票号码 {next_invoice.invoice_number} 与上一张发票 {current.invoice_number} 连号",
                                "evidence_url": None,
                            }
                        )

            logger.info(f"连号检查完成，发现 {len(results)} 个问题")
        except Exception as e:
            logger.error(f"连号检查失败: {e}")
            raise

        return results

    async def _check_same_day_same_seller(
        self, invoices: List[Invoice], task_id: int
    ) -> List[Dict[str, Any]]:
        """检查同日同商户多票"""
        results = []

        # 按日期和商户分组
        groups = {}
        for invoice in invoices:
            if invoice.issue_date is not None and invoice.seller_name is not None:
                key = (invoice.issue_date.date(), invoice.seller_name)
                if key not in groups:
                    groups[key] = []
                groups[key].append(invoice)

        # 检查每组是否有多张发票
        for (date, seller), group_invoices in groups.items():
            if len(group_invoices) > 1:
                for invoice in group_invoices:
                    results.append(
                        {
                            "task_id": task_id,
                            "invoice_id": invoice.id,
                            "rule_name": "同日同商户",
                            "severity": Severity.WARN,
                            "detail": f"同一天({date})同一商户({seller})存在{len(group_invoices)}张发票",
                            "evidence_url": None,
                        }
                    )

        return results

    async def _check_amount_anomaly(
        self, invoices: List[Invoice], task_id: int
    ) -> List[Dict[str, Any]]:
        """检查金额异常"""
        results = []

        logger.info(f"开始检查金额异常，共 {len(invoices)} 张发票")

        if len(invoices) < 2:
            logger.info("发票数量少于2张，跳过金额异常检查")
            return results

        try:
            # 计算金额统计信息
            logger.info("计算金额统计信息")
            amounts = [
                invoice.amount_tax_incl
                for invoice in invoices
                if invoice.amount_tax_incl is not None and invoice.amount_tax_incl > 0
            ]
            if not amounts:
                logger.info("没有有效金额数据，跳过金额异常检查")
                return results

            avg_amount = sum(amounts) / len(amounts)
            logger.info(f"平均金额: {avg_amount}")

            # 简单异常检测：超过平均值3倍的认为异常
            threshold = avg_amount * 3
            logger.info(f"异常阈值: {threshold}")

            for invoice in invoices:
                if (
                    invoice.amount_tax_incl is not None
                    and invoice.amount_tax_incl > threshold
                ):
                    results.append(
                        {
                            "task_id": task_id,
                            "invoice_id": invoice.id,
                            "rule_name": "金额异常",
                            "severity": Severity.ERROR,
                            "detail": f"发票金额 {invoice.amount_tax_incl} 超过平均值3倍(阈值: {threshold:.2f})",
                            "evidence_url": None,
                        }
                    )

            logger.info(f"金额异常检查完成，发现 {len(results)} 个问题")
        except Exception as e:
            logger.error(f"金额异常检查失败: {e}")
            raise

        return results

    async def _check_refund_supplement(
        self, invoices: List[Invoice], task_id: int
    ) -> List[Dict[str, Any]]:
        """检查退补票"""
        results = []

        logger.info(f"开始检查退补票，共 {len(invoices)} 张发票")

        try:
            for invoice in invoices:
                # 检查是否有负金额项目
                items = invoice.raw_json.get("items", [])
                has_negative = any(
                    (item.get("amount") is not None and item.get("amount") < 0)
                    or (
                        item.get("unit_price") is not None
                        and item.get("unit_price") < 0
                    )
                    for item in items
                )

                if has_negative:
                    results.append(
                        {
                            "task_id": task_id,
                            "invoice_id": invoice.id,
                            "rule_name": "退补票",
                            "severity": Severity.INFO,
                            "detail": "发票包含负金额项目，可能为退票或补票",
                            "evidence_url": None,
                        }
                    )

            logger.info(f"退补票检查完成，发现 {len(results)} 个问题")
        except Exception as e:
            logger.error(f"退补票检查失败: {e}")
            raise

        return results

    async def _execute_natural_language_rule(
        self, invoices: List[Invoice], rule_text: str, task_id: int
    ) -> List[Dict[str, Any]]:
        """执行自然语言审计规则"""
        results = []

        try:
            # 准备发票数据
            invoice_data = []
            for invoice in invoices:
                invoice_data.append(
                    {
                        "id": invoice.id,
                        "invoice_number": invoice.invoice_number,
                        "issue_date": invoice.issue_date.strftime("%Y-%m-%d"),
                        "buyer_name": invoice.buyer_name,
                        "seller_name": invoice.seller_name,
                        "amount": invoice.amount_tax_incl,
                        "items": invoice.raw_json.get("items", []),
                    }
                )

            # 构造提示词
            system_prompt = f"""你是一名专业的发票审计助手。请根据以下审计规则分析发票数据：

审计规则：{rule_text}

请分析提供的发票数据，找出符合规则的异常发票。

对于每个异常发票，请按以下JSON格式输出：
{{
  "invoice_id": 发票ID,
  "severity": "info|warn|error",
  "detail": "详细说明异常原因"
}}

如果没有发现异常，请输出空数组 []。
只输出JSON格式的结果，不要包含其他说明文字。"""

            user_prompt = (
                f"发票数据：\n{json.dumps(invoice_data, ensure_ascii=False, indent=2)}"
            )

            # 调用OpenAI兼容格式API
            content = await self._call_openai_text_api(system_prompt, user_prompt)

            # 解析结果
            try:
                audit_results = json.loads(content)
                if isinstance(audit_results, list):
                    for item in audit_results:
                        results.append(
                            {
                                "task_id": task_id,
                                "invoice_id": item["invoice_id"],
                                "rule_name": "自然语言规则",
                                "severity": item["severity"],
                                "detail": item["detail"],
                                "evidence_url": None,
                            }
                        )
            except json.JSONDecodeError:
                logger.warning(f"自然语言规则结果解析失败: {content}")

        except Exception as e:
            logger.error(f"自然语言规则执行失败: {e}")

        return results

    async def _call_openai_text_api(self, system_prompt: str, user_prompt: str) -> str:
        """调用OpenAI兼容格式文本API"""
        payload = {
            "model": settings.llm.text_model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": settings.llm.temperature,
            "max_tokens": settings.llm.max_tokens,
        }

        headers = {
            "Authorization": f"Bearer {settings.llm.api_key}",
            "Content-Type": "application/json",
        }

        async with httpx.AsyncClient(timeout=settings.llm.timeout) as client:
            response = await client.post(
                f"{self.base_url}/chat/completions", json=payload, headers=headers
            )

            if response.status_code == 200:
                result = response.json()
                return result["choices"][0]["message"]["content"]
            else:
                raise Exception(
                    f"OpenAI API调用失败: {response.status_code} - {response.text}"
                )
