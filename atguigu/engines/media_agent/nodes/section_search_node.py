import asyncio
from itertools import zip_longest
from typing import Any

from loguru import logger

from atguigu.engines.common.research_graph_runtime import (
    ResearchNode,
    ResearchRunContext,
)
from atguigu.engines.contract.agent_role import display_agent_name
from atguigu.engines.contract.evidence import EvidenceRecord
from atguigu.engines.media_agent.state import MediaSectionState, MediaState
from atguigu.engines.media_agent.web_search.retrieval_service import (
    MediaRetrievalService,
)


class SearchNode(ResearchNode):
    """遍历章节组合关键词检索并聚合去重证据"""

    def __init__(self, context: ResearchRunContext) -> None:
        """初始化检索节点及媒体检索服务"""
        super().__init__(context)
        self._retrieval_service = MediaRetrievalService()  # 来自于Anspire

    async def __call__(self, state: MediaState) -> dict[str, Any]:
        """遍历章节执行检索并去重产出证据池"""
        # agent_name="公域检索智能体专家"
        agent_name = display_agent_name(self.context.role)
        # 公域检索智能体专家开始执行公域信息搜索
        logger.info(f"{agent_name}开始执行公域信息搜索")
        # 用户舆情话题
        query = self.context.query
        # 第一个节点就给这个属性赋值了，return {"sections":sections}
        sections: list[MediaSectionState] = state.get("sections")
        # 暂时声明两个变量
        section_evidence_records = []
        section_queries: list[str] = []
        # 循环遍历章节信息数据
        for section in sections:
            # 获取每个章节对应的检索工具
            tool = section.get("search_tool")
            # 获取每个章节对应的中文短语
            keywords = section.get("search_keywords")
            # 将查询问题与短语组合成列表
            queries = [f"{query}{keyword}".strip() for keyword in keywords]
            # 获取查询结果web_call
            query_results = await asyncio.gather(
                *(
                    self._retrieval_service.retrieve_evidence(tool, search_query)
                    for search_query in queries
                ),
            )
            # query_results通过Anspire获取到的证据集合
            section_records: list[EvidenceRecord] = _merge_query_results(query_results)
            # 将结果集添加到列表中
            section_evidence_records.append(section_records)
            # 将查询的关键词添加到列表中
            section_queries.append(
                "\n".join([f"{search_query}" for search_query in queries])
            )
        logger.info(f"{agent_name}执行公域信息搜索完成")
        return {
            "section_evidence_records": section_evidence_records,
            "section_queries": section_queries,
        }


def _merge_query_results(
    query_results: list[list[EvidenceRecord]],
) -> list[EvidenceRecord]:
    """各查询内按相关分降序排列，再轮询合并并按证据ID去重"""
    # 声明变量记录证据记录
    selected: list[EvidenceRecord] = []
    # 避免有重复数据产生
    seen_ids: set[str] = set()
    # 循环遍历当前结果集，按照分数降序排列
    ranked_results = [
        sorted(
            records,
            key=lambda record: record.retrieval.channel_scores.get("web_call"),
            reverse=True,
        )
        for records in query_results
    ]
    # 循环遍历当前结果集
    for ranked_records in zip_longest(*ranked_results):
        for record in ranked_records:
            if record is None or record.id in seen_ids:
                continue
            # 将当前这个证据ID添加到set集合
            seen_ids.add(record.id)
            # 添加当前记录到被选中的列表中
            selected.append(record)
    # 将被选中的证据列表按照分析进行降序排列
    reranker = sorted(
        selected[:10],
        key=lambda record: record.retrieval.channel_scores.get("web_call"),
        reverse=True,
    )
    # 返回证据记录
    return reranker


if __name__ == "__main__":
    list1 = [1, 2, 3, 4]
    list2 = ["a", "b", "c"]
    list3 = [list1, list2]
    for x in zip_longest(*list3):
        print(x)
