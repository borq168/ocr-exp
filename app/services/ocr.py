"""
OCR服务 - 调用云端大模型API进行发票识别
支持阿里云灵积、百度千帆、腾讯混元等多种服务
"""

import asyncio
import base64
import io
import json
from typing import Any, Dict, Optional

import fitz  # PyMuPDF
import httpx
import pytesseract
from openai import AsyncOpenAI
from PIL import Image

from ..config import settings
from ..logging_config import get_logger
from ..models import RecognitionStatus

logger = get_logger("ocr_service")


class OCRService:
    def __init__(self):
        self.base_url = settings.llm.base_url
        self.api_key = settings.llm.api_key
        self.vision_model = settings.llm.vision_model
        self.timeout = settings.llm.timeout
        self.max_retries = settings.llm.max_retries
        self.temperature = settings.llm.temperature
        self.max_tokens = settings.llm.max_tokens

        # 初始化OpenAI客户端
        self.client = AsyncOpenAI(
            api_key=self.api_key,
            base_url=self.base_url,
            timeout=self.timeout,
            max_retries=self.max_retries,
        )
        logger.info(f"OCR服务初始化完成: {self.base_url}")
        logger.info(f"OCR服务配置: {self.vision_model}")
        logger.info(f"OCR api key: {self.api_key}")

    async def extract_invoice_data(
        self, file_url: str
    ) -> tuple[Dict[str, Any], RecognitionStatus]:
        """
        从发票图片/PDF中提取结构化数据
        返回: (发票数据, 识别状态)
        """
        try:
            logger.info(f"开始OCR识别: {file_url}")

            # 下载文件
            async with httpx.AsyncClient() as client:
                response = await client.get(file_url, timeout=30.0)
                file_content = response.content

            # 检查是否为多模态模型
            if self._is_vision_model():
                # 对于视觉模型，需要确保输入是图片格式
                if file_url.lower().endswith(".pdf"):
                    # PDF需要转换为图片
                    file_content = self._convert_pdf_to_image(file_content)
                
                file_base64 = base64.b64encode(file_content).decode("utf-8")
                result = await self._call_vision_api(file_content, file_base64)
            else:
                # 使用文本模型，需要先提取文本
                extracted_text = await self._extract_text_from_file(
                    file_content, file_url
                )
                result = await self._call_text_api(extracted_text)

            logger.info("OCR识别完成")
            status = self._determine_recognition_status(result)
            return result, status

        except Exception as e:
            logger.error(f"OCR识别失败: {e}")
            # 返回默认结构，避免程序崩溃
            return self._get_default_invoice_structure(), RecognitionStatus.FAILED

    def _is_vision_model(self) -> bool:
        """判断是否为多模态视觉模型"""
        vision_keywords = ["vision", "vl", "visual", "multimodal", "gpt-4v", "qwen-vl"]
        model_name = self.vision_model.lower()
        return any(keyword in model_name for keyword in vision_keywords)

    async def _extract_text_from_file(self, file_content: bytes, file_url: str) -> str:
        """从文件中提取文本内容"""
        try:
            # 判断文件类型
            if file_url.lower().endswith(".pdf"):
                return self._extract_text_from_pdf(file_content)
            else:
                return self._extract_text_from_image(file_content)
        except Exception as e:
            logger.error(f"文本提取失败: {e}")
            raise Exception(f"文本提取失败: {str(e)}")

    def _extract_text_from_pdf(self, pdf_content: bytes) -> str:
        """从PDF中提取文本"""
        try:
            doc = fitz.open(stream=pdf_content, filetype="pdf")
            text = ""
            for page in doc:
                text += page.get_text()
            doc.close()
            return text.strip()
        except Exception as e:
            logger.error(f"PDF文本提取失败: {e}")
            raise Exception(f"PDF文本提取失败: {str(e)}")

    def _extract_text_from_image(self, image_content: bytes) -> str:
        """从图片中提取文本（使用OCR）"""
        try:
            image = Image.open(io.BytesIO(image_content))
            text = pytesseract.image_to_string(image, lang="chi_sim+eng")
            return text.strip()
        except Exception as e:
            logger.error(f"图片OCR失败: {e}")
            raise Exception(f"图片OCR失败: {str(e)}")

    def _convert_pdf_to_image(self, pdf_content: bytes) -> bytes:
        """将PDF转换为图片"""
        try:
            doc = fitz.open(stream=pdf_content, filetype="pdf")
            # 取第一页转换为图片
            page = doc[0]
            # 设置缩放比例以获得更好的图片质量
            mat = fitz.Matrix(2.0, 2.0)  # 2倍缩放
            pix = page.get_pixmap(matrix=mat)
            img_data = pix.tobytes("png")
            doc.close()
            logger.info("PDF已转换为PNG图片用于视觉API处理")
            return img_data
        except Exception as e:
            logger.error(f"PDF转图片失败: {e}")
            raise Exception(f"PDF转图片失败: {str(e)}")

    def _detect_image_format(self, file_content: bytes) -> str:
        """检测图片格式，仅返回image/类型的MIME类型"""
        try:
            # 此时PDF已经转换为图片，不需要特殊处理
            image = Image.open(io.BytesIO(file_content))
            format_map = {
                'JPEG': 'image/jpeg',
                'PNG': 'image/png',
                'GIF': 'image/gif',
                'BMP': 'image/bmp',
                'WEBP': 'image/webp'
            }
            detected_format = format_map.get(image.format, 'image/jpeg')
            logger.info(f"检测到图片格式: {image.format} -> {detected_format}")
            return detected_format
        except Exception as e:
            logger.warning(f"无法检测图片格式: {e}，使用默认格式jpeg")
            return 'image/jpeg'

    async def _call_vision_api(
        self, file_content: bytes, file_base64: str
    ) -> Dict[str, Any]:
        """调用多模态视觉API"""
        system_prompt = self._get_system_prompt()
        image_format = self._detect_image_format(file_content)
        logger.info(f"检测到文件格式: {image_format}")

        for attempt in range(self.max_retries + 1):
            try:
                logger.info(f"尝试视觉API调用 (第{attempt + 1}次)")
                response = await self.client.chat.completions.create(
                    model=self.vision_model,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {
                            "role": "user",
                            "content": [
                                {
                                    "type": "image_url",
                                    "image_url": {
                                        "url": f"data:{image_format};base64,{file_base64}"
                                    },
                                },
                                {"type": "text", "text": "请提取这张发票的结构化信息"},
                            ],
                        },
                    ],
                    temperature=self.temperature,
                    max_tokens=self.max_tokens,
                )

                content = response.choices[0].message.content
                logger.info("视觉API调用成功")
                return self._parse_json_response(content)

            except Exception as e:
                logger.warning(f"视觉API调用失败 (第{attempt + 1}次): {str(e)}")
                if attempt == self.max_retries:
                    raise Exception(
                        f"视觉API调用失败 (已重试{self.max_retries}次): {str(e)}"
                    )
                # 等待一段时间后重试
                await asyncio.sleep(2**attempt)  # 指数退避

    async def _call_text_api(self, extracted_text: str) -> Dict[str, Any]:
        """调用文本API处理提取的文本"""
        system_prompt = self._get_system_prompt()
        user_prompt = f"""请从以下发票文本中提取结构化信息：

{extracted_text}

请严格按照JSON格式输出发票的结构化信息。"""

        for attempt in range(self.max_retries + 1):
            try:
                logger.info(f"尝试文本API调用 (第{attempt + 1}次)")
                response = await self.client.chat.completions.create(
                    model=settings.llm.text_model,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    temperature=self.temperature,
                    max_tokens=self.max_tokens,
                )

                content = response.choices[0].message.content
                logger.info("文本API调用成功")
                return self._parse_json_response(content)

            except Exception as e:
                logger.warning(f"文本API调用失败 (第{attempt + 1}次): {str(e)}")
                if attempt == self.max_retries:
                    raise Exception(
                        f"文本API调用失败 (已重试{self.max_retries}次): {str(e)}"
                    )
                # 等待一段时间后重试
                await asyncio.sleep(2**attempt)  # 指数退避

    def _get_system_prompt(self) -> str:
        """获取系统提示词"""
        return """你是一名专业的发票OCR助手。请从提供的发票信息中提取结构化信息，严格按照以下JSON格式输出：

{
  "invoice_title": "发票标题",
  "invoice_number": "发票号码",
  "issue_date": "开票日期(YYYY-MM-DD格式)",
  "buyer_info": {
    "name": "购买方名称",
    "tax_id": "纳税人识别号"
  },
  "seller_info": {
    "name": "销售方名称",
    "tax_id": "纳税人识别号"
  },
  "items": [
    {
      "name": "货物或应税劳务名称",
      "model": "规格型号",
      "unit": "单位",
      "quantity": 数量,
      "unit_price": 单价,
      "amount": 金额,
      "tax_rate": "税率",
      "tax_amount": 税额
    }
  ],
  "total_amount_exclusive_tax": 合计金额(不含税),
  "total_tax_amount": 合计税额,
  "total_amount_inclusive_tax": {
    "in_words": "价税合计(大写)",
    "in_figures": 价税合计数字
  },
  "remarks": "备注",
  "issuer": "开票人"
}

注意事项：
1. 严格按照JSON格式输出，不要添加其他说明文字
2. 数值字段请提取为数字类型，如果无法识别则填null
3. 日期格式统一为YYYY-MM-DD
4. 如果某些字段在发票中不存在，请填空字符串或null"""

    def _parse_json_response(self, content: str) -> Dict[str, Any]:
        """解析模型返回的JSON内容"""
        try:
            # 直接尝试解析JSON
            invoice_data = json.loads(content)
            return invoice_data
        except json.JSONDecodeError:
            # 如果解析失败，尝试提取JSON部分
            import re

            json_match = re.search(r"\{.*\}", content, re.DOTALL)
            if json_match:
                try:
                    invoice_data = json.loads(json_match.group())
                    return invoice_data
                except json.JSONDecodeError:
                    pass

            logger.warning(f"无法解析OCR结果: {content}")
            raise Exception("无法解析OCR结果")

    def _get_default_invoice_structure(self) -> Dict[str, Any]:
        """返回默认的发票结构"""
        return {
            "invoice_title": "发票识别失败",
            "invoice_number": "",
            "issue_date": "2024-01-01",
            "buyer_info": {"name": "", "tax_id": ""},
            "seller_info": {"name": "", "tax_id": ""},
            "items": [],
            "total_amount_exclusive_tax": 0,
            "total_tax_amount": 0,
            "total_amount_inclusive_tax": {"in_words": "", "in_figures": 0},
            "remarks": "OCR识别失败",
            "issuer": "",
        }

    def _determine_recognition_status(
        self, invoice_data: Dict[str, Any]
    ) -> RecognitionStatus:
        """
        根据提取的数据质量判断识别状态
        """
        # 必要字段列表
        required_fields = [
            "invoice_number",
            "issue_date",
            "buyer_info",
            "seller_info",
            "total_amount_inclusive_tax",
        ]

        # 重要字段列表
        important_fields = ["items"]

        try:
            # 检查是否为默认失败结构
            if (
                invoice_data.get("invoice_title") == "发票识别失败"
                or invoice_data.get("remarks") == "OCR识别失败"
            ):
                return RecognitionStatus.FAILED

            # 检查必要字段是否存在且非空
            missing_required = 0
            for field in required_fields:
                value = invoice_data.get(field)
                if not value or (isinstance(value, str) and not value.strip()):
                    missing_required += 1
                elif isinstance(value, dict):
                    # 对于对象字段，检查是否有有效内容
                    if field == "buyer_info" or field == "seller_info":
                        if not value.get("name") or not value.get("name").strip():
                            missing_required += 1
                    elif field == "total_amount_inclusive_tax":
                        if not value.get("in_figures") and value.get("in_figures") != 0:
                            missing_required += 1

            # 检查重要字段
            missing_important = 0
            for field in important_fields:
                value = invoice_data.get(field)
                if not value or (isinstance(value, list) and len(value) == 0):
                    missing_important += 1

            # 判断状态
            if missing_required == 0 and missing_important == 0:
                return RecognitionStatus.COMPLETE
            elif missing_required <= 1 or (
                missing_required == 0 and missing_important > 0
            ):
                return RecognitionStatus.INCOMPLETE
            else:
                return RecognitionStatus.FAILED

        except Exception as e:
            logger.warning(f"状态判断失败: {e}")
            return RecognitionStatus.INCOMPLETE
