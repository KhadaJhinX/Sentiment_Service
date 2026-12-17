import asyncio
import uuid
from dataclasses import dataclass
from typing import Coroutine


# 定义研究任务需要的属性
@dataclass(slots=True)
class ResearchTask:
    """单次研究任务的数据记录"""

    task_id: str
    query: str


class ResearchTaskManager:
    """
    创建任务函数create_task()，提交任务函数submit_task()
    """

    # 创建这个对象的时候，必须要给init函数的属性赋值
    def __init__(self):
        # 1.存储研究任务
        self.research_tasks: dict[str, ResearchTask] = {}
        # 2.存储异步任务，set集合不重复
        self.async_tasks: set[asyncio.Task] = set()

    def create_task(self, query: str) -> ResearchTask:
        # 1.创建研究任务
        research_task: ResearchTask = ResearchTask(
            query=query, task_id=str(uuid.uuid4())
        )
        # 2.存储研究任务
        self.research_tasks[research_task.task_id] = research_task
        # 3.返回研究对象
        return research_task

    def submit_task(self, coro: Coroutine):
        # 1.创建异步任务
        task = asyncio.create_task(coro)
        # 2.存储异步任务
        self.async_tasks.add(task)
        # 3.异步任务执行完成之后，从容器中删除任务
        task.add_done_callback(self.async_tasks.discard)

    # 取消任务
    async def cancel_tasks(self):
        # 获取正在运行的任务
        running_tasks = [task for task in self.async_tasks if not task.done()]
        # 循环遍历正在运行的任务
        for running_task in running_tasks:
            running_task.cancel()
        # 第二个参数表示，不会因为有一个任务异常，导致后面任务不执行
        return await asyncio.gather(*running_tasks, return_exceptions=True)

    # 根据task_id获取任务
    def get_research_task(self, task_id: str) -> ResearchTask:
        # 1.根据task_id获取研究对象
        return self.research_tasks[task_id]


# 创建对象
research_task_manager = ResearchTaskManager()
