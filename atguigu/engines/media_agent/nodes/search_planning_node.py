import json
from typing import Any

from langchain_core.prompts import PromptTemplate
from loguru import logger

from atguigu.engines.common.research_graph_runtime import ResearchNode
from atguigu.engines.contract.agent_role import display_agent_name
from atguigu.engines.contract.section_definitions import (
    SECTION_DEFINITIONS,
    get_section_definitions_for_role,
)
from atguigu.engines.media_agent.search_plan import MediaSearchPlanOutput
from atguigu.engines.media_agent.state import MediaSectionState, MediaState
from atguigu.engines.media_agent.web_search.search_results import (
    SEARCH_TOOL_DESCRIPTIONS,
)
from atguigu.engines.prompts.media import (
    MEDIA_SEARCH_PLAN_SYSTEM_PROMPT,
    MEDIA_SEARCH_PLAN_USER_PROMPT,
)


class SearchPlanningNode(ResearchNode):
    """为固定Media章节生成搜索工具与关键词"""

    async def __call__(self, state: MediaState) -> dict[str, Any]:
        """调用LLM生成搜索策略，并与固定章节定义合并为运行状态"""
        # 获取当前智能体角色名称，agent_name=公域检索智能体专家
        agent_name = display_agent_name(self.context.role)
        logger.info(f"[{agent_name}]开始执行公域信息搜索")
        # 根据用户的舆情话题生成搜索计划
        planned: MediaSearchPlanOutput = await self._generate_search_plan(
            self.context.query
        )
        # 主要是为每个章节选择 搜索工具与检索的关键词
        sections: list[MediaSectionState] = [
            MediaSectionState(
                section_key=section_definition.key,
                title=section_definition.title,
                search_tool=planed_section.search_tool,
                search_keywords=[
                    keyword.strip() for keyword in planed_section.search_keywords
                ],
            )
            for section_definition, planed_section in zip(
                SECTION_DEFINITIONS.values(), planned.sections
            )
        ]
        logger.info(f"[{agent_name}]执行公域信息搜索完成")
        return {"sections": sections}

    async def _generate_search_plan(self, research_topic: str) -> MediaSearchPlanOutput:
        """组装搜索规划提示词并调用LLM返回结构化计划"""
        # research_topic=舆情话题（高考）
        search_tools = [
            {"name": tool, "description": description}
            for tool, description in SEARCH_TOOL_DESCRIPTIONS.items()
        ]
        # 构建用户提示词
        prompt = PromptTemplate.from_template(MEDIA_SEARCH_PLAN_USER_PROMPT).format(
            research_topic=research_topic,
            section_contexts=json.dumps(
                get_section_definitions_for_role(
                    "media"
                ),  # 为每个章节生成key，title，指导意见
                ensure_ascii=False,
                indent=2,
            ),
            search_tools=json.dumps(
                search_tools,
                ensure_ascii=False,
                indent=2,
            ),
        )
        # 调用大模型生成结果
        return await self.context.llm_client.generate_object(
            MEDIA_SEARCH_PLAN_SYSTEM_PROMPT,  # 系统提示词
            prompt,  # 用户提示词
            MediaSearchPlanOutput,  # 结构化对象，生成JSON的时候，需要按照这个实体类来生成！
        )
