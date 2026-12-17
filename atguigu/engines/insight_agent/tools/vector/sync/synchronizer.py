"""Milvus知识库同步器：从MySQL全量拉取并写入Milvus集合"""

import asyncio

from loguru import logger

from atguigu.engines.contract.evidence import EvidenceDocument
from atguigu.engines.insight_agent.tools.db_connection import connection_manager
from atguigu.engines.insight_agent.tools.vector.repository import VectorSearchRepository
from atguigu.engines.insight_agent.tools.vector.sync.reader import DocumentRecordReader


class DocumentRecordSynchronizer:
    """的知识库同步器"""

    def __init__(self) -> None:
        """初始化向量仓储与源文档读取器"""
        self._vector_repository = VectorSearchRepository()
        self._source_reader = DocumentRecordReader()

    async def full_sync(self, drop_existing: bool = False) -> int:
        """全量同步MySQL文档到Milvus，返回入库文档数"""
        all_documents: list[
            EvidenceDocument
        ] = await self._source_reader.read_all_documents()
        # 创建集合
        self._vector_repository.ensure_collection(drop_existing=drop_existing)
        # 将MySQL中的所有数据向量化到Milvus中
        count = await asyncio.to_thread(
            self._vector_repository.upsert_documents,
            all_documents,
        )
        return count


async def main():
    """执行Milvus知识库全量同步测试"""
    logger.info("开始启动Milvus知识库全量同步测试...")
    synchronizer = DocumentRecordSynchronizer()
    try:
        count = await synchronizer.full_sync(drop_existing=True)
        logger.success(f"知识库全量同步测试完成，共插入{count}条记录")
    finally:
        await connection_manager.dispose_engine()


if __name__ == "__main__":
    asyncio.run(main())
