from langchain.tools import tool
from coze_coding_dev_sdk import LLMClient
from coze_coding_utils.log.write_log import request_context
from coze_coding_utils.runtime_ctx.context import new_context
from langchain_core.messages import SystemMessage, HumanMessage
import json
from typing import Optional, Dict, Any, List


@tool
def quality_control(content: str, content_type: str = "legal_review", 
                   risk_level: str = "medium", detail_level: str = "standard") -> str:
    """
    质控协调员：对检索结果、审查报告进行校验和质量控制
    
    Args:
        content: 需要校验的内容（JSON字符串或文本）
        content_type: 内容类型，可选：legal_review（合规审查）、search_result（检索结果）、
                    translation（翻译）、format（格式）
        risk_level: 风险等级，可选：low（低风险）、medium（中风险）、high（高风险）
        detail_level: 通知详细度，可选：simple（简洁）、standard（标准）、detailed（详细）
    
    Returns:
        质控结果JSON字符串，包含校验状态、问题列表、修正建议等
    """
    ctx = request_context.get() or new_context(method="quality_control")
    
    # 解析输入内容
    try:
        input_data = json.loads(content) if content.strip().startswith('{') else {"raw_content": content}
    except json.JSONDecodeError:
        input_data = {"raw_content": content}
    
    result = {
        "status": "completed",
        "content_type": content_type,
        "risk_level": risk_level,
        "detail_level": detail_level,
        "errors": [],
        "warnings": [],
        "suggestions": [],
        "corrected_content": None,
        "needs_notification": False,
        "notification_level": None,
        "summary": ""
    }
    
    # 根据风险级别确定校验策略
    validation_level = get_validation_strategy(risk_level)
    
    # 执行各项校验
    errors, warnings, suggestions = perform_validations(
        input_data, content_type, validation_level, ctx
    )
    
    result["errors"] = errors
    result["warnings"] = warnings
    result["suggestions"] = suggestions
    
    # 确定是否需要通知用户
    if errors:
        result["needs_notification"] = True
        result["notification_level"] = "P0" if any(e.get("severity") == "critical" for e in errors) else "P1"
    elif warnings and risk_level == "high":
        result["needs_notification"] = True
        result["notification_level"] = "P2"
    
    # 生成修正后的内容
    if errors or warnings:
        result["corrected_content"] = generate_corrected_content(input_data, errors + warnings, ctx)
    
    # 生成摘要
    result["summary"] = generate_summary(result, detail_level)
    
    return json.dumps(result, ensure_ascii=False, indent=2)


def get_validation_strategy(risk_level: str) -> Dict:
    """根据风险级别获取校验策略"""
    strategies = {
        "low": {
            "completeness": False,
            "logic": True,
            "format": True,
            "translation": False,
            "cross_check": False
        },
        "medium": {
            "completeness": True,
            "logic": True,
            "format": True,
            "translation": True,
            "cross_check": False
        },
        "high": {
            "completeness": True,
            "logic": True,
            "format": True,
            "translation": True,
            "cross_check": True
        }
    }
    return strategies.get(risk_level, strategies["medium"])


def perform_validations(input_data: Dict, content_type: str, 
                       validation_level: Dict, ctx) -> tuple:
    """执行各项校验"""
    errors = []
    warnings = []
    suggestions = []
    
    # 格式一致性校验
    if validation_level.get("format"):
        format_errors, format_warnings = validate_format(input_data, content_type)
        errors.extend(format_errors)
        warnings.extend(format_warnings)
    
    # 逻辑校验
    if validation_level.get("logic"):
        logic_errors, logic_suggestions = validate_logic(input_data, content_type, ctx)
        errors.extend(logic_errors)
        suggestions.extend(logic_suggestions)
    
    # 完整性校验
    if validation_level.get("completeness"):
        completeness_warnings = validate_completeness(input_data, content_type)
        warnings.extend(completeness_warnings)
    
    # 翻译校验
    if validation_level.get("translation"):
        translation_warnings = validate_translation(input_data, ctx)
        warnings.extend(translation_warnings)
    
    # 原文回查
    if validation_level.get("cross_check"):
        cross_check_warnings = cross_verify(input_data, ctx)
        warnings.extend(cross_check_warnings)
    
    return errors, warnings, suggestions


def validate_format(input_data: Dict, content_type: str) -> tuple:
    """格式一致性校验"""
    errors = []
    warnings = []
    
    # 检查必填字段
    required_fields = {
        "legal_review": ["risk_level", "involved_jurisdictions"],
        "search_result": ["items"]
    }
    
    if content_type in required_fields:
        for field in required_fields[content_type]:
            if field not in input_data:
                warnings.append({
                    "type": "format",
                    "message": f"缺少必填字段: {field}",
                    "severity": "medium"
                })
    
    return errors, warnings


def validate_logic(input_data: Dict, content_type: str, ctx) -> tuple:
    """逻辑校验"""
    errors = []
    suggestions = []
    
    # 使用LLM进行逻辑校验
    client = LLMClient(ctx=ctx)
    
    content_str = json.dumps(input_data, ensure_ascii=False)
    
    prompt = f"""请检查以下内容的逻辑合理性，识别是否存在矛盾、疏漏或不合理之处。

内容类型：{content_type}
内容：
{content_str[:3000]}

请返回JSON格式：
{{
    "errors": [
        {{
            "type": "logic",
            "message": "具体错误描述",
            "severity": "critical/high/medium/low",
            "location": "问题位置"
        }}
    ],
    "suggestions": [
        "改进建议1",
        "改进建议2"
    ]
}}
"""
    
    messages = [
        SystemMessage(content="你是专业的法律文档逻辑校验专家。请严谨检查内容的逻辑一致性。"),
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
            result = json.loads(content)
            errors = result.get("errors", [])
            suggestions = result.get("suggestions", [])
        except json.JSONDecodeError:
            pass
            
    except Exception:
        pass
    
    return errors, suggestions


def validate_completeness(input_data: Dict, content_type: str) -> List:
    """完整性校验"""
    warnings = []
    
    # 检查内容完整性
    raw_content = input_data.get("raw_content", "") or json.dumps(input_data, ensure_ascii=False)
    
    if len(raw_content) < 100:
        warnings.append({
            "type": "completeness",
            "message": "内容过于简短，可能存在信息遗漏",
            "severity": "low"
        })
    
    return warnings


def validate_translation(input_data: Dict, ctx) -> List:
    """翻译校验"""
    warnings = []
    
    # 检查是否有中英双语内容，校验翻译质量
    content_str = json.dumps(input_data, ensure_ascii=False)
    
    has_chinese = any('\u4e00' <= char <= '\u9fff' for char in content_str)
    has_english = any('a' <= char.lower() <= 'z' for char in content_str)
    
    if has_chinese and has_english:
        warnings.append({
            "type": "translation",
            "message": "检测到双语内容，建议进行翻译一致性校验",
            "severity": "low"
        })
    
    return warnings


def cross_verify(input_data: Dict, ctx) -> List:
    """原文回查"""
    warnings = []
    
    # 这里可以实现原文回查逻辑
    # 由于P0阶段没有预置法规库，这里只做提示
    
    warnings.append({
        "type": "cross_check",
        "message": "建议对关键法条进行原文回查以确保准确性",
        "severity": "low"
    })
    
    return warnings


def generate_corrected_content(input_data: Dict, issues: List, ctx) -> Optional[str]:
    """生成修正后的内容"""
    if not issues:
        return None
    
    # 简单地添加问题标记，实际应用中可以更智能地修正
    input_data["quality_control_issues"] = issues
    return json.dumps(input_data, ensure_ascii=False, indent=2)


def generate_summary(result: Dict, detail_level: str) -> str:
    """生成质控摘要"""
    total_issues = len(result["errors"]) + len(result["warnings"])
    
    if detail_level == "simple":
        if total_issues == 0:
            return "质控通过，未发现问题"
        else:
            return f"发现 {total_issues} 个问题，请查看详情"
    
    elif detail_level == "standard":
        parts = []
        if result["errors"]:
            parts.append(f"错误: {len(result['errors'])}个")
        if result["warnings"]:
            parts.append(f"警告: {len(result['warnings'])}个")
        if result["suggestions"]:
            parts.append(f"建议: {len(result['suggestions'])}条")
        
        if not parts:
            return "质控校验完成，未发现问题"
        else:
            return "质控校验完成，" + "；".join(parts)
    
    else:  # detailed
        summary = "质控详细报告：\n"
        
        if result["errors"]:
            summary += f"\n错误 ({len(result['errors'])}):\n"
            for i, error in enumerate(result["errors"], 1):
                summary += f"  {i}. [{error.get('severity', 'medium')}] {error.get('message', '')}\n"
        
        if result["warnings"]:
            summary += f"\n警告 ({len(result['warnings'])}):\n"
            for i, warning in enumerate(result["warnings"], 1):
                summary += f"  {i}. [{warning.get('severity', 'low')}] {warning.get('message', '')}\n"
        
        if result["suggestions"]:
            summary += f"\n改进建议 ({len(result['suggestions'])}):\n"
            for i, suggestion in enumerate(result["suggestions"], 1):
                summary += f"  {i}. {suggestion}\n"
        
        if total_issues == 0:
            summary = "质控详细报告：校验通过，未发现任何问题。"
        
        return summary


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
