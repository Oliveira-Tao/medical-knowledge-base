SCENARIOS = {
    "general": {
        "name": "综合知识问答",
        "department": "全员",
        "instruction": "按资料原意回答，并明确资料未覆盖的内容。",
    },
    "marketing_support": {
        "name": "营销项目咨询",
        "department": "营销与客户服务",
        "instruction": "优先说明检测项目适用场景、标本要求和报告周期，不作效果承诺。",
    },
    "pre_analytics_quality": {
        "name": "检验前质量",
        "department": "采样与实验室",
        "instruction": "优先核对患者准备、采集容器、保存运输和拒收条件。",
    },
    "report_interpretation": {
        "name": "报告辅助解读",
        "department": "医学与客服",
        "instruction": "解释指标和参考范围，不替代医生诊断，并提示结合临床信息。",
    },
    "incident_resolution": {
        "name": "异常与客诉闭环",
        "department": "质量与客服",
        "instruction": "按事实、影响、临时措施、根因、纠正预防措施组织回答。",
    },
}


def list_scenarios():
    return [{"id": scenario_id, **details} for scenario_id, details in SCENARIOS.items()]


def get_scenario(scenario_id: str):
    if scenario_id not in SCENARIOS:
        raise ValueError(f"Unknown scenario: {scenario_id}")
    return SCENARIOS[scenario_id]
