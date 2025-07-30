#!/usr/bin/env python3
"""
测试OCR服务的完整功能
"""

import asyncio
import sys
import os

# 添加项目路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'app'))

from app.services.ocr import OCRService
from app.config import settings

async def test_ocr_service():
    """测试OCR服务"""
    print(f"测试OCR服务配置:")
    print(f"Base URL: {settings.llm.base_url}")
    print(f"API Key: {settings.llm.api_key[:10]}...")
    print(f"Vision Model: {settings.llm.vision_model}")
    print(f"Text Model: {settings.llm.text_model}")
    print("\n" + "="*50 + "\n")
    
    try:
        # 初始化OCR服务
        ocr_service = OCRService()
        print("✓ OCR服务初始化成功")
        
        # 测试模型判断
        is_vision = ocr_service._is_vision_model()
        print(f"当前模型是否为视觉模型: {is_vision}")
        print(f"将使用的处理路径: {'视觉API' if is_vision else '文本提取+文本API'}")
        
        # 测试文本API调用（模拟从PDF提取的文本）
        print("\n测试文本API调用...")
        test_text = "发票号码: 12345678\n开票日期: 2024-01-01\n购买方: 测试公司\n金额: 1000.00元"
        
        result = await ocr_service._call_text_api(test_text)
        print(f"✓ 文本API调用成功")
        print(f"结果类型: {type(result)}")
        if isinstance(result, dict):
            print(f"提取的发票信息:")
            for key, value in result.items():
                print(f"  {key}: {value}")
        else:
            print(f"结果: {result}")
        
    except Exception as e:
        print(f"✗ 错误: {str(e)}")
        print(f"错误类型: {type(e).__name__}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_ocr_service())