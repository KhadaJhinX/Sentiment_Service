from typing import Any

from loguru import logger

from atguigu.engines.common.report import save_report
from atguigu.engines.common.research_graph_runtime import ResearchNode
from atguigu.engines.contract.agent_role import display_agent_name
from atguigu.engines.contract.research_graph_state import ResearchGraphState


class ReportPersistenceNode(ResearchNode):
    """将Agent独立报告落盘并注册到研究运行"""

    async def __call__(self, state: ResearchGraphState[Any]) -> dict[str, Any]:
        """将研究状态中的独立报告保存到文件"""
        agent_name = display_agent_name(self.context.role)
        # 获取报告内容
        final_report = state["final_report"]
        # 调用函数持久化报告到磁盘
        md_path = save_report(
            self.context.output_dir,  # 报告输出的目录
            "report.md",  # 报告文件名
            final_report,  # 报告内容
        )
        # 打印报告生成的位置！
        logger.info(f"[{agent_name}]报告落盘完成：{md_path}")
        return {}
