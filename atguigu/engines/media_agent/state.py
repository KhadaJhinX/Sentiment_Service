from atguigu.engines.contract.evidence import EvidenceRecord
from atguigu.engines.contract.research_graph_state import (
    ResearchGraphState,
    SectionState,
)
from atguigu.engines.media_agent.web_search.search_results import SearchTool


class MediaSectionState(SectionState):
    """带公域搜索策略的研究章节状态"""

    # 检索工具
    search_tool: SearchTool
    # 1-3中文补充词语
    search_keywords: list[str]


class MediaState(ResearchGraphState[MediaSectionState], total=False):
    """媒体智能体LangGraph全局状态定义"""

    section_evidence_records: list[list[EvidenceRecord]]  # 从第二个节点赋值
    section_queries: list[str]  # 从第二个节点赋值
