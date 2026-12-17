from collections import defaultdict
from functools import lru_cache
from typing import Any

import numpy as np
from loguru import logger

from atguigu.engines.common.research_graph_runtime import ResearchNode
from atguigu.engines.contract.agent_role import display_agent_name
from atguigu.engines.contract.evidence import EvidenceRecord
from atguigu.engines.contract.section_definitions import (
    SECTION_DEFINITIONS,
    get_insight_routing_rules,
)
from atguigu.engines.contract.settings import get_settings
from atguigu.engines.insight_agent.state import InsightState


class SectionEvidenceRoutingNode(ResearchNode):
    """将重排证据按规则或语义相似度路由到固定章节"""

    async def __call__(self, state: InsightState) -> dict[str, Any]:
        """根据配置选择规则或者语义方式路由证据"""
        agent_name = display_agent_name(self.context.role)
        logger.info(f"{agent_name}开始为章节选择证据")
        # 根据证据对象列表list[EvidenceRecord]
        records = list(state.get("records_by_id").values())
        # 判断是否启用语义路由
        if _is_semantic_enabled(records):
            # 矩阵点击获取到的结果
            section_record_ids = _route_by_semantics(records)
        else:
            # 关键词路由dict[str,list(str)]，key=章节key，value=证据记录的ID列表
            section_record_ids = _route_by_rules(records)
        logger.info(f"{agent_name}章节候选证据完成")
        return {"section_record_ids": section_record_ids}


def _is_semantic_enabled(records):
    """判断当前证据是否启用语义路由"""
    settings = get_settings()
    return (
        bool(records)
        and settings.INSIGHT_SEMANTIC_ROUTING_ENABLED
        and bool(settings.INSIGHT_SEMANTIC_ROUTING_MODEL)
    )


def _route_by_rules(records: list[EvidenceRecord]) -> dict[str, list[str]]:
    """按关键词规则将证据路由到首个匹配章节"""
    # 声明一个字典对象
    section_record_ids: dict[str, list[str]] = defaultdict(list)
    rules = get_insight_routing_rules()
    # 循环遍历所有的证据记录
    for record in records:
        text = f"{' '.join(record.retrieval.matched_queries)} {record.document.content}"
        # next函数keyword在text中就不找了，找不到就返回None
        # 关键字只要在证据内容中出现
        section_key = next(
            (
                section_key
                for section_key, keywords in rules.items()  # key=章节key,value=keyword
                if any(keyword in text for keyword in keywords)
            ),
            None,
        )
        if section_key is not None:
            section_record_ids[section_key].append(record.id)
    return section_record_ids


def _route_by_semantics(records: list[EvidenceRecord]):
    """逐条计算与固定章节向量的相似度，并路由到最相似章节"""
    # 获取每个记录的问题与内容matched_queries="高考，难不难，高考难不难"
    contents = [
        (
            f"{' '.join(record.retrieval.matched_queries)} {record.document.content}"
        ).strip()
        for record in records
    ]
    # 获取到模型，进行向量化
    record_vectors = _get_embedding_model().encode(
        contents,
        # 对每个输出的向量做L2归一化，让向量的欧几里得范数（长度）变成1
        # 不归一化时，长文本/高频词的向量模长往往更大，会干扰“语义相似度”的判断。归一化后只比较方向，不考虑长度
        normalize_embeddings=True,
    )
    # 获取5个章节的key与向量
    section_keys, section_vectors = _get_section_vectors()
    # 计算每条记录向量与每个章节向量的相似度（点积）
    # 因为向量都已归一化，所以点积==余弦相似度
    similarities = np.dot(record_vectors, section_vectors.T)
    # 对每条记录，沿“章节”维度取相似度最大的下标
    best_indices = np.argmax(similarities, axis=1)
    section_record_ids: dict[str, list[str]] = defaultdict(list)
    # 遍历每条记录及其最匹配的章节下标，把记录id归入对应章节
    for record, best_idx in zip(records, best_indices):
        # 取出该记录最匹配的章节key
        section_key = section_keys[best_idx]
        # 把记录id追加到该章节下
        section_record_ids[section_key].append(record.id)
    # 返回：章节key->属于该章节的记录id列表
    return section_record_ids


@lru_cache
def _get_embedding_model():
    """惰性加载章节语义路由使用的嵌入模型"""
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(
        str(get_settings().INSIGHT_SEMANTIC_ROUTING_MODEL),
        device="cpu",  # 强制使用CPU，避免GPU兼容性问题)
    )


@lru_cache
def _get_section_vectors():
    """缓存固定章节关键词的归一化向量"""
    # 获取到对应的字典数据
    rules = get_insight_routing_rules()
    section_texts = [
        f"{SECTION_DEFINITIONS[section_key].title}: {' '.join(keywords)}"
        for section_key, keywords in rules.items()
    ]
    # 对title与keywords进行向量化处理
    section_vectors = _get_embedding_model().encode(
        section_texts, normalize_embeddings=True
    )
    section_keys = list(rules.keys())
    # 返回章节的key与章节计算的向量
    return section_keys, section_vectors
