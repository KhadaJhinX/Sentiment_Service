"""
新闻模块 — 新闻 API 获取和存储编排。
"""

from app.broad_topic.news.collector import NewsCollector
from app.broad_topic.news.fetcher import SOURCE_NAMES, NewApiFetcher


__all__ = ["NewsCollector", "NewApiFetcher", "SOURCE_NAMES"]
