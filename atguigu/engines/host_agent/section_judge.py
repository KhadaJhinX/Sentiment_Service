import json

from langchain_core.prompts import PromptTemplate

from atguigu.engines.common.llm import LLMClient
from atguigu.engines.contract.judgement import SectionJudgement
from atguigu.engines.host_agent.models import AgentSectionPair
from atguigu.engines.prompts.host import (
    HOST_SECTION_JUDGE_SYSTEM_PROMPT,
    HOST_SECTION_JUDGE_USER_PROMPT,
)


class HostSectionJudge:
    """调用Host LLM对Insight与Media的同章节输出进行研判"""

    # 类属性：在模块导入时按host角色读取配置并创建客户端
    # 所有实例共享同一个客户端（初始化有读取.env的副作用）
    llm_client: LLMClient = LLMClient.from_role("host")

    async def judge_section(self, section_pair: AgentSectionPair) -> SectionJudgement:
        """生成单章节结构化研判"""
        # 1.把双Agent的章节正文组装成一段JSON证据文本
        judgement_evidence = self._build_judgement_context(section_pair)
        # 2.填充用户提示词模板（模板中只有judgement_evidence一个变量）
        prompt = PromptTemplate.from_template(HOST_SECTION_JUDGE_USER_PROMPT).format(
            judgement_evidence=judgement_evidence
        )
        # 3.结构化输出：由json_schema约束模型必须返回SectionJudgement的字段
        judgement = await self.llm_client.generate_object(
            HOST_SECTION_JUDGE_SYSTEM_PROMPT,
            prompt,
            SectionJudgement,
        )
        # 4.用配对信息强制回填section_key，避免模型漏填或者填错章节标识
        # model_copy不做重新校验，其余字段沿用模型返回值
        return judgement.model_copy(update={"section_key": section_pair.section_key})

    def _build_judgement_context(
        self,
        section_pair: AgentSectionPair,
    ) -> str:
        """组装当前双Agent的同章节输出"""
        # 章节元信息用于让模型知道当前在研判哪一章
        # 两份正文各截断到3000字符，控制提示词长度、避免超出模型上下文
        judgement_context = {
            "section": {
                "key": section_pair.section_key,
                "title": section_pair.title,
            },
            "insight": {"body": section_pair.insight.body[:3000]},
            "media": {"body": section_pair.media.body[:3000]},
        }
        # ensure_ascii=False保留中文原文，避免出现\uXXXX转义
        return json.dumps(judgement_context, ensure_ascii=False)
