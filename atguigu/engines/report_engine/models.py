from dataclasses import dataclass
from enum import Enum

from atguigu.engines.contract.judgement import SectionJudgement


@dataclass(slots=True)
class ReportInput:
    """综合报告生成所需的输入"""

    # 生成报告的ID
    generation_id: str
    # 任务ID
    task_id: str
    # 话题
    query: str
    # 私域报告
    insight_report: str
    # 公域报告
    media_report: str
    # 主持人的研判结论
    host_judgements: list[SectionJudgement]


@dataclass(slots=True)
class ReportOutput:
    """综合报告生成后的输出，最终会生成两种格式：.html，.md"""

    # 报告内存
    html_content: str
    # HTML生成报告的路径
    report_filepath: str
    # HTML生成报告的名称
    report_filename: str
    # MD生成报告的路径
    markdown_filepath: str
    # MD生成报告的名称
    markdown_filename: str


class ReportGenerationStatus(str, Enum):
    """综合报告生成状态"""

    RUNNING = "running"
    COMPLETED = "completed"
    ERROR = "error"


@dataclass(slots=True)
class ReportGeneration:
    """单次综合报告生成过程"""

    report_input: ReportInput
    report_output: ReportOutput | None = None
    status: ReportGenerationStatus = ReportGenerationStatus.RUNNING
    error_message: str = ""

    @property
    def generation_id(self) -> str:
        """获取本次报告生成标识"""
        return self.report_input.generation_id

    @property
    def task_id(self) -> str:
        """获取关联的研究任务标识"""
        return self.report_input.task_id

    def complete(self, report_output: ReportOutput):
        """记录报告输出并标记生成完成"""
        self.report_output = report_output
        self.status = ReportGenerationStatus.COMPLETED

    def fail(self, message: str):
        """记录错误并标记生成失败"""
        self.error_message = message
        self.status = ReportGenerationStatus.ERROR
