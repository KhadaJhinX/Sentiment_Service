from typing import Any

from loguru import logger

from atguigu.engines.common.research_graph_runtime import ResearchNode
from atguigu.engines.contract.agent_role import display_agent_name
from atguigu.engines.contract.evidence import EvidenceRecord, RetrievalMeta
from atguigu.engines.insight_agent.state import InsightState


class EvidenceRerankingNode(ResearchNode):
    """合并重复召回证据并计算统一重排分"""

    # 节点值是类的时候，默认会调用类的__call__函数
    async def __call__(self, state: InsightState) -> dict[str, Any]:
        """合并重复召回结果、计算排名分数并构建证据索引"""
        # 根据角色获取当前智能体名称
        agent_name = display_agent_name(self.context.role)
        logger.info(f"{agent_name}开始进行去重、重排序")
        # 是因为在第一个节点中已经将所有的证据记录存储到这个key中了
        # 所有的证据记录数据中：可能存在重复数据
        # 最终这个结果是去重并合并的结果集
        merged_records: list[EvidenceRecord] = _dedupe_and_merge(
            state.get("retrieved_records")
        )
        rerank_scores: dict[str, float] = _calculate_rerank_scores(merged_records)
        # 按重排序分数（rerank_scores）对合并后的记录进行降序排序
        ordered_records = sorted(
            merged_records,
            key=lambda record: rerank_scores.get(record.id),
            reverse=True,
        )
        logger.info(f"{agent_name}去重、重排序完成")
        return {
            "records_by_id": {record.id: record for record in ordered_records},
            "rerank_scores": rerank_scores,
        }


def _dedupe_and_merge(retrieved_records: list[EvidenceRecord]) -> list[EvidenceRecord]:
    """按证据标识去重并合并召回元数据"""
    # 定义一个字典key是document.doc_id，value=EvidenceRecord
    records_by_id: dict[str, EvidenceRecord] = {}
    # 从数据状态节点中循环遍历获取到证据对象
    for record in retrieved_records:
        # 根据文档ID获取到EvidenceRecord对象
        existing_record = records_by_id.get(record.id)
        # 如何对象是空，则说明字典中没有这个数据，就把这个证据添加到这个字典中
        if existing_record is None:
            # 如果EvidenceRecord对象在字典中不存在，就添加到字典中
            records_by_id[record.id] = record
            # 结束本次循环
            continue
        # 如果对象不是空，说明存在相同的证据对象，并对其进行合并
        records_by_id[record.id] = EvidenceRecord(
            document=existing_record.document,
            retrieval=RetrievalMeta(
                # 将两条记录的匹配查询列表合并后去重（set去重，再转回list）
                matched_queries=list(
                    set(
                        existing_record.retrieval.matched_queries
                        + record.retrieval.matched_queries
                    )
                ),
                # 将两条记录的渠道分数字典合并（后者覆盖前者的同名key）
                channel_scores={
                    **existing_record.retrieval.channel_scores,
                    **record.retrieval.channel_scores,
                },
            ),
        )
    # 返回最终数据
    return list(records_by_id.values())


def _calculate_rerank_scores(merged_records: list[EvidenceRecord]) -> dict[str, float]:
    """结合召回得分与热度计算统一重排分"""
    # 获取到每一条证据记录的最大热度评分
    max_hot_score = max(record.document.hotness_score for record in merged_records)
    return {
        record.id: _retrieval_score(record) * 0.6
        + (record.document.hotness_score / max_hot_score) * 0.4
        for record in merged_records
    }


def _retrieval_score(record: EvidenceRecord) -> float:
    """按渠道权重加权召回得分"""
    # 获取到当前证据记录的得分
    channel_scores = record.retrieval.channel_scores
    score = (
        channel_scores.get("vector_call", 0.0) * 0.5
        + channel_scores.get("db_call", 0.0) * 0.5
    )
    return score
