from langchain.tools import tool
import json
from typing import Optional, Dict, Any


# 行业审查模板库
INDUSTRY_TEMPLATES = {
    "cross_border_ecommerce": {
        "name": "跨境电商",
        "description": "跨境电子商务合规审查模板",
        "key_regulations": [
            "电子商务法",
            "网络安全法",
            "数据安全法",
            "个人信息保护法",
            "海关法",
            "进出口关税条例",
            "跨境电子商务零售进口商品清单",
            "消费者权益保护法"
        ],
        "international_treaties": [
            "WTO相关协定",
            "区域全面经济伙伴关系协定(RCEP)",
            "中美经贸协议"
        ],
        "checklist": [
            "市场准入合规",
            "商品质量合规",
            "知识产权保护",
            "消费者权益保护",
            "税务合规",
            "海关申报合规",
            "数据合规",
            "广告合规",
            "支付结算合规",
            "物流仓储合规"
        ],
        "risk_areas": [
            "商品归类错误",
            "原产地申报不实",
            "知识产权侵权",
            "虚假宣传",
            "个人信息泄露",
            "税务申报违规"
        ]
    },
    "data_cross_border": {
        "name": "数据跨境",
        "description": "数据跨境流动合规审查模板",
        "key_regulations": [
            "网络安全法",
            "数据安全法",
            "个人信息保护法",
            "数据出境安全评估办法",
            "个人信息出境标准合同办法",
            "网络数据安全管理条例"
        ],
        "international_treaties": [
            "G20数字经济部长宣言",
            "APEC跨境隐私规则体系(CBPR)",
            "GDPR（欧盟通用数据保护条例）"
        ],
        "checklist": [
            "数据分类分级",
            "出境必要性评估",
            "境外接收方评估",
            "出境安全评估申报",
            "标准合同签署",
            "个人信息保护影响评估",
            "数据保护措施",
            "应急预案",
            "监督审计机制"
        ],
        "risk_areas": [
            "未经评估擅自出境",
            "重要数据违规出境",
            "个人信息保护措施不足",
            "境外接收方不具备安全保障能力",
            "未履行告知义务"
        ]
    },
    "foreign_investment": {
        "name": "外商投资",
        "description": "外商投资合规审查模板",
        "key_regulations": [
            "外商投资法",
            "外商投资法实施条例",
            "外商投资准入特别管理措施（负面清单）",
            "鼓励外商投资产业目录",
            "外商投资安全审查办法",
            "公司法",
            "市场主体登记管理条例"
        ],
        "international_treaties": [
            "双边投资协定(BIT)",
            "全面与进步跨太平洋伙伴关系协定(CPTPP)",
            "区域全面经济伙伴关系协定(RCEP)"
        ],
        "checklist": [
            "市场准入审查",
            "外商投资安全审查",
            "工商登记合规",
            "出资合规",
            "经营范围合规",
            "税务合规",
            "外汇合规",
            "用工合规",
            "行业许可合规"
        ],
        "risk_areas": [
            "违反负面清单规定",
            "未按规定进行安全审查",
            "虚假出资",
            "超范围经营",
            "规避安全审查"
        ]
    },
    "cross_border_labor": {
        "name": "跨境劳动",
        "description": "跨境劳动用工合规审查模板",
        "key_regulations": [
            "劳动合同法",
            "就业促进法",
            "社会保险法",
            "外国人在中国就业管理规定",
            "出入境管理法",
            "对外劳务合作管理条例",
            "劳务派遣暂行规定"
        ],
        "international_treaties": [
            "国际劳工组织(ILO)公约",
            "社会保险双边协定",
            "避免双重征税协定"
        ],
        "checklist": [
            "就业许可合规",
            "劳动合同合规",
            "工作时间合规",
            "工资报酬合规",
            "社会保险合规",
            "出入境证件合规",
            "居留许可合规",
            "劳务派遣合规",
            "职业安全与健康",
            "工会权益保障"
        ],
        "risk_areas": [
            "非法就业",
            "未依法签订劳动合同",
            "拖欠工资",
            "未缴纳社会保险",
            "超时加班",
            "证件过期"
        ]
    },
    "intellectual_property": {
        "name": "知识产权",
        "description": "知识产权跨境保护合规审查模板",
        "key_regulations": [
            "专利法",
            "商标法",
            "著作权法",
            "反不正当竞争法",
            "知识产权海关保护条例",
            "技术进出口管理条例",
            "对外贸易法"
        ],
        "international_treaties": [
            "保护工业产权巴黎公约",
            "保护文学和艺术作品伯尔尼公约",
            "与贸易有关的知识产权协定(TRIPS)",
            "专利合作条约(PCT)",
            "商标国际注册马德里协定"
        ],
        "checklist": [
            "专利申请与保护",
            "商标注册与保护",
            "著作权登记与保护",
            "商业秘密保护",
            "技术进出口合规",
            "知识产权海关备案",
            "许可合同合规",
            "侵权风险排查",
            "维权机制建立"
        ],
        "risk_areas": [
            "知识产权侵权",
            "未及时申请注册",
            "权属不清",
            "许可合同漏洞",
            "技术出口违规",
            "海关侵权风险"
        ]
    }
}


@tool
def get_industry_template(industry: str) -> str:
    """
    获取行业审查模板
    
    Args:
        industry: 行业名称，可选：cross_border_ecommerce（跨境电商）、data_cross_border（数据跨境）、
                 foreign_investment（外商投资）、cross_border_labor（跨境劳动）、
                 intellectual_property（知识产权）
    
    Returns:
        行业模板JSON字符串
    """
    if industry not in INDUSTRY_TEMPLATES:
        return json.dumps({
            "success": False,
            "error": f"未找到行业模板: {industry}",
            "available_industries": list(INDUSTRY_TEMPLATES.keys())
        }, ensure_ascii=False)
    
    template = INDUSTRY_TEMPLATES[industry].copy()
    template["success"] = True
    
    return json.dumps(template, ensure_ascii=False, indent=2)


@tool
def list_available_templates() -> str:
    """
    列出所有可用的行业审查模板
    
    Returns:
        模板列表JSON字符串
    """
    templates_list = []
    for key, template in INDUSTRY_TEMPLATES.items():
        templates_list.append({
            "id": key,
            "name": template["name"],
            "description": template["description"]
        })
    
    return json.dumps({
        "success": True,
        "templates": templates_list
    }, ensure_ascii=False, indent=2)


@tool
def generate_compliance_checklist(industry: str, custom_items: Optional[str] = None) -> str:
    """
    生成合规审查清单
    
    Args:
        industry: 行业名称
        custom_items: 自定义检查项（JSON数组字符串）
    
    Returns:
        合规审查清单JSON字符串
    """
    if industry not in INDUSTRY_TEMPLATES:
        return json.dumps({
            "success": False,
            "error": f"未找到行业模板: {industry}"
        }, ensure_ascii=False)
    
    template = INDUSTRY_TEMPLATES[industry]
    checklist = template["checklist"].copy()
    
    # 添加自定义检查项
    if custom_items:
        try:
            custom_list = json.loads(custom_items)
            if isinstance(custom_list, list):
                checklist.extend(custom_list)
        except json.JSONDecodeError:
            pass
    
    result = {
        "success": True,
        "industry": template["name"],
        "checklist": checklist,
        "key_regulations": template["key_regulations"],
        "international_treaties": template["international_treaties"],
        "risk_areas": template["risk_areas"]
    }
    
    return json.dumps(result, ensure_ascii=False, indent=2)
