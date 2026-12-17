"""Insight与Media研究图共享的状态契约"""

from typing import Generic, TypeVar

from typing_extensions import TypedDict


class SectionState(TypedDict, total=False):
    """完成规划后在研究图中持续传递的章节状态section_definitions.py定义好了"""

    section_key: str  # 章节key
    title: str  # 章节的标题
    body: str  # 章节的内容


# 自定义对象
SectionStateT = TypeVar("SectionStateT", bound=SectionState)


# T = TypeVar("T")
class ResearchGraphState(TypedDict, Generic[SectionStateT], total=False):
    """
    研究图全流程共享的运行标识、章节与报告状态
    Generic[SectionStateT]：
    1.类定义时的继承列表
    2.当前类是一个泛型容器，内部结构依赖于SectionStateT
    type[SectionStateT]：
    1.函数参数、返回值或变量的类型标注
    2.这个值是一个符合SectionStateT约束的类本身
    """

    sections: list[
        SectionStateT
    ]  # 章节列表，本质结构：list[{"section_key": ..., "title": ..., "body": ...}]
    cursor: int  # 章节处理游标
    final_report: str  # 最终报告
