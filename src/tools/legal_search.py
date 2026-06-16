from langchain.tools import tool
from coze_coding_dev_sdk import SearchClient
from coze_coding_utils.log.write_log import request_context
from coze_coding_utils.runtime_ctx.context import new_context
import json
from typing import Optional, List, Dict, Any


@tool
def legal_search(query: str, search_type: str = "all", jurisdiction: Optional[str] = None, language: str = "zh") -> str:
    """
    法律检索引擎：支持多库并行检索（国内法规/境外法规/国际条约/企业规章/判例）
    
    Args:
        query: 检索关键词或法条号、法规名
        search_type: 检索类型，可选值：all（全部）、domestic（国内法规）、foreign（境外法规）、
                    international（国际条约）、enterprise（企业规章）、case（判例）
        jurisdiction: 法域限定，如：中国、美国、欧盟等
        language: 语言，可选：zh（中文）、en（英文）
    
    Returns:
        标准化的法规信息卡JSON字符串
    """
    ctx = request_context.get() or new_context(method="legal_search")
    
    # 构建检索查询
    search_queries = []
    
    if search_type == "all":
        search_queries.append(f"{query} 法律法规")
        search_queries.append(f"{query} 法律条文")
        search_queries.append(f"{query} 司法解释")
    elif search_type == "domestic":
        search_queries.append(f"{query} 中国法律法规")
        search_queries.append(f"{query} 中国法律条文")
    elif search_type == "foreign":
        search_queries.append(f"{query} {jurisdiction or 'foreign'} laws regulations")
    elif search_type == "international":
        search_queries.append(f"{query} 国际条约 公约")
    elif search_type == "enterprise":
        search_queries.append(f"{query} 企业规章制度")
    elif search_type == "case":
        search_queries.append(f"{query} 指导案例 公报案例 典型案例")
    
    client = SearchClient(ctx=ctx)
    
    results = {
        "query": query,
        "search_type": search_type,
        "jurisdiction": jurisdiction,
        "language": language,
        "items": []
    }
    
    for search_query in search_queries[:2]:  # 限制查询数量，避免超时
        try:
            response = client.web_search(
                query=search_query,
                count=5,
                need_summary=True
            )
            
            if response.web_items:
                for item in response.web_items:
                    # 构建法规信息卡
                    info_card = {
                        "id": item.id,
                        "title": item.title,
                        "url": item.url,
                        "site_name": item.site_name,
                        "snippet": item.snippet,
                        "summary": item.summary if hasattr(item, 'summary') else None,
                        "confidence": calculate_confidence(item),
                        "timeliness": "unknown",  # 需要进一步分析
                        "effect_level": "unknown",  # 需要进一步分析
                        "authority": item.auth_info_des if hasattr(item, 'auth_info_des') else None,
                        "publish_time": item.publish_time if hasattr(item, 'publish_time') else None,
                        "source_type": classify_source_type(item.site_name or "", item.title or "")
                    }
                    results["items"].append(info_card)
        except Exception as e:
            continue
    
    # 对结果进行去重和排序
    results["items"] = deduplicate_and_sort(results["items"])
    
    return json.dumps(results, ensure_ascii=False, indent=2)


def calculate_confidence(item) -> float:
    """计算置信度"""
    confidence = 0.5  # 基础置信度
    
    # 权威网站加分
    authority_sites = [
        "gov.cn", "court.gov.cn", "npc.gov.cn",
        "supremecourt.gov", "justice.gov", "europa.eu"
    ]
    if item.url:
        for site in authority_sites:
            if site in item.url:
                confidence += 0.3
                break
    
    # 摘要质量加分
    if hasattr(item, 'summary') and item.summary:
        confidence += 0.1
    
    return min(confidence, 1.0)


def classify_source_type(site_name: str, title: str) -> str:
    """分类来源类型"""
    title_lower = title.lower()
    site_lower = site_name.lower()
    
    if any(keyword in title_lower for keyword in ["判例", "案例", "判决", "case", "judgment"]):
        return "case"
    elif any(keyword in title_lower for keyword in ["条约", "公约", "协定", "treaty", "convention"]):
        return "international"
    elif any(keyword in site_lower for keyword in ["gov", "court", "npc"]):
        return "domestic"
    elif any(keyword in title_lower for keyword in ["规定", "制度", "章程", "规章"]):
        return "enterprise"
    else:
        return "general"


def deduplicate_and_sort(items: List[Dict]) -> List[Dict]:
    """去重和排序"""
    seen_urls = set()
    unique_items = []
    
    for item in items:
        url = item.get("url", "")
        if url and url not in seen_urls:
            seen_urls.add(url)
            unique_items.append(item)
    
    # 按置信度排序
    unique_items.sort(key=lambda x: x.get("confidence", 0), reverse=True)
    
    return unique_items[:10]  # 返回前10个结果
