from langchain.tools import tool
from coze_coding_dev_sdk import LLMClient
from coze_coding_utils.log.write_log import request_context
from coze_coding_utils.runtime_ctx.context import new_context
from langchain_core.messages import SystemMessage, HumanMessage
from pypdf import PdfReader
import docx2python
import json
from typing import Optional, Dict, Any
import base64
import os


@tool
def document_analysis(document_url: Optional[str] = None, document_text: Optional[str] = None, 
                     document_type: str = "text", ocr_needed: bool = False) -> str:
    """
    文档分析工具：支持PDF/Word/图片OCR文档解析和内容分析
    
    Args:
        document_url: 文档URL（图片或PDF的在线地址）
        document_text: 直接提供的文本内容
        document_type: 文档类型，可选：text（纯文本）、pdf（PDF）、word（Word文档）、image（图片）
        ocr_needed: 是否需要OCR识别
    
    Returns:
        分析结果JSON字符串，包含提取的文本、OCR精度标注、分析摘要等
    """
    ctx = request_context.get() or new_context(method="document_analysis")
    
    result = {
        "success": False,
        "document_type": document_type,
        "ocr_needed": ocr_needed,
        "ocr_accuracy": None,
        "extracted_text": "",
        "format_loss": [],
        "summary": "",
        "key_points": []
    }
    
    try:
        extracted_text = ""
        
        # 处理不同类型的输入
        if document_text:
            extracted_text = document_text
            result["ocr_accuracy"] = 1.0  # 直接文本无需OCR
            
        elif document_url and ocr_needed:
            # 使用LLM进行OCR识别
            extracted_text, ocr_accuracy = perform_ocr(document_url, ctx)
            result["ocr_accuracy"] = ocr_accuracy
            if ocr_accuracy < 0.8:
                result["format_loss"].append("OCR精度较低，可能存在识别错误")
            
        elif document_url:
            # 尝试直接解析URL内容
            extracted_text = f"文档URL: {document_url}\n\n(请提供文档内容或使用OCR功能)"
        
        # 分析提取的文本
        if extracted_text:
            result["extracted_text"] = extracted_text
            result["success"] = True
            
            # 使用LLM进行文档分析
            analysis_result = analyze_document_content(extracted_text, ctx)
            result.update(analysis_result)
        
    except Exception as e:
        result["success"] = False
        result["error"] = str(e)
    
    return json.dumps(result, ensure_ascii=False, indent=2)


def perform_ocr(image_url: str, ctx) -> tuple:
    """使用LLM进行OCR识别"""
    client = LLMClient(ctx=ctx)
    
    messages = [
        SystemMessage(content="你是专业的OCR识别助手。请准确提取图片中的所有文本内容，保持原始格式。"
                            "同时评估识别精度，返回JSON格式：{\"text\": \"提取的文本\", \"accuracy\": 0.0-1.0}"),
        HumanMessage(content=[
            {"type": "text", "text": "请提取这张图片中的所有文本内容，并评估识别精度。"},
            {"type": "image_url", "image_url": {"url": image_url}}
        ])
    ]
    
    try:
        response = client.invoke(
            messages=messages,
            model="doubao-seed-2-0-pro-260215",
            temperature=0.1
        )
        
        content = get_text_content(response.content)
        
        # 尝试解析JSON
        try:
            result = json.loads(content)
            return result.get("text", content), result.get("accuracy", 0.8)
        except json.JSONDecodeError:
            # 如果不是JSON，直接返回文本
            return content, 0.7
            
    except Exception as e:
        return f"OCR识别失败: {str(e)}", 0.0


def analyze_document_content(text: str, ctx) -> Dict:
    """分析文档内容"""
    client = LLMClient(ctx=ctx)
    
    prompt = f"""请分析以下文档内容，生成摘要和关键点。

文档内容：
{text[:4000]}...

请以JSON格式返回：
{{
    "summary": "文档摘要（200字以内）",
    "key_points": ["关键点1", "关键点2", "关键点3"],
    "document_type": "合同/协议/通知/规定/其他",
    "language": "zh/en"
}}
"""
    
    messages = [
        SystemMessage(content="你是专业的文档分析专家。请准确分析文档内容，返回结构化结果。"),
        HumanMessage(content=prompt)
    ]
    
    try:
        response = client.invoke(
            messages=messages,
            model="doubao-seed-2-0-pro-260215",
            temperature=0.3
        )
        
        content = get_text_content(response.content)
        
        try:
            return json.loads(content)
        except json.JSONDecodeError:
            return {
                "summary": content[:200],
                "key_points": [],
                "document_type": "unknown",
                "language": "zh"
            }
            
    except Exception as e:
        return {
            "summary": f"分析失败: {str(e)}",
            "key_points": [],
            "document_type": "unknown",
            "language": "zh"
        }


def get_text_content(content):
    """安全获取文本内容"""
    if isinstance(content, str):
        return content
    elif isinstance(content, list):
        if content and isinstance(content[0], str):
            return " ".join(content)
        else:
            return " ".join(item.get("text", "") for item in content if isinstance(item, dict) and item.get("type") == "text")
    return str(content)


@tool
def pdf_to_text(pdf_path: str) -> str:
    """
    将PDF文件转换为文本
    
    Args:
        pdf_path: PDF文件路径
    
    Returns:
        提取的文本内容
    """
    ctx = request_context.get() or new_context(method="pdf_to_text")
    
    try:
        reader = PdfReader(pdf_path)
        text = ""
        for page in reader.pages:
            text += page.extract_text() + "\n"
        
        return json.dumps({
            "success": True,
            "text": text,
            "num_pages": len(reader.pages)
        }, ensure_ascii=False)
    except Exception as e:
        return json.dumps({
            "success": False,
            "error": str(e)
        }, ensure_ascii=False)


@tool
def word_to_text(word_path: str) -> str:
    """
    将Word文档转换为文本
    
    Args:
        word_path: Word文档路径
    
    Returns:
        提取的文本内容
    """
    ctx = request_context.get() or new_context(method="word_to_text")
    
    try:
        result = docx2python.docx2python(word_path)
        text = result.text
        
        return json.dumps({
            "success": True,
            "text": text
        }, ensure_ascii=False)
    except Exception as e:
        return json.dumps({
            "success": False,
            "error": str(e)
        }, ensure_ascii=False)
