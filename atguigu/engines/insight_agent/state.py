from atguigu.engines.contract.evidence import EvidenceRecord
from atguigu.engines.contract.research_graph_state import (
    ResearchGraphState,
    SectionState,
)


# total：在实例化的时候，并不会要求将类中的属性都赋值
class InsightState(ResearchGraphState[SectionState], total=False):
    """全局状态：证据处理结果、章节列表与游标"""

    retrieved_records: list[EvidenceRecord]
    rerank_scores: dict[str, float]
    records_by_id: dict[str, EvidenceRecord]
    section_record_ids: dict[str, list[str]]
    section_evidence_records: list[list[EvidenceRecord]]
