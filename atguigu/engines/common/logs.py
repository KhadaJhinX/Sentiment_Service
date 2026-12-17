from contextlib import contextmanager
from pathlib import Path

from loguru import logger

from atguigu.engines.contract.settings import get_settings


# 定义一个函数：为每个不同的智能体生成对应的日志文件
# 这个装饰器就提供了__enter__，__exit__这两个函数！
@contextmanager
def router_logs_by_role(role: str):
    # 1.从settings中获取
    settings = get_settings()
    # 2.获取日志输出的路径
    log_dir = Path(settings.LOG_DIR)
    # 3.添加输入日志的样式
    # contextualize在块内给每条日志记录写入extra["role"]
    # 下面的filter正是靠这个字段判断该记录是否属于当前角色
    # 注意：yield必须放在with内部，否则块内日志不带role，会被filter全部丢弃
    # with，系统上下文管理：要求必须有__enter__，__exit__这两个函数！
    with logger.contextualize(role=role):
        handler_id = logger.add(
            str(log_dir / f"{role}.log"),
            # {extra[role]}取自上面contextualize注入的字段
            format="{time:YYYY-MM-DD HH:mm:ss}|{level}|[{extra[role]}]{name}-{message}",
            level="INFO",
            encoding="utf-8",
            # 单文件超过1MB自动轮转
            rotation="1MB",
            # 只接收role匹配的记录，防止不同角色的日志串写到同一个文件
            filter=lambda record: record["extra"].get("role") == role,
        )
        try:
            # 生成器：本质是迭代器，iter()和next()
            yield
        finally:
            # 使用完成之后要删除日志样式
            logger.remove(handler_id)


if __name__ == "__main__":
    # 日志生成的路径在哪
    with router_logs_by_role(role="host"):
        logger.info("zzzz")
