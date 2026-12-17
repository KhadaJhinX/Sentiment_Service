# -*- coding: utf-8 -*-

from media_platform.douyin.core import DouYinCrawler
from media_platform.douyin.login import DouYinLogin
from playwright.async_api import TimeoutError as PlaywrightTimeoutError
import pytest


class FakeDouyinClient:
    def __init__(self):
        self.request_count = 0

    async def search_info_by_keyword(self, **_kwargs):
        self.request_count += 1
        return {
            "data": [{"aweme_info": {"aweme_id": str(index)}} for index in range(30)],
            "extra": {"logid": "test-log-id"},
        }


@pytest.mark.asyncio
async def test_search_limit_below_page_size_is_enforced(monkeypatch):
    crawler = DouYinCrawler()
    crawler.dy_client = FakeDouyinClient()
    saved_aweme_ids = []

    monkeypatch.setattr("config.KEYWORDS", "测试关键词")
    monkeypatch.setattr("config.CRAWLER_MAX_NOTES_COUNT", 5)
    monkeypatch.setattr("config.START_PAGE", 1)
    monkeypatch.setattr("config.PUBLISH_TIME_TYPE", 0)

    async def save_aweme(aweme_item):
        saved_aweme_ids.append(aweme_item["aweme_id"])

    async def do_nothing(*_args, **_kwargs):
        return None

    monkeypatch.setattr(
        "media_platform.douyin.core.douyin_store.update_douyin_aweme",
        save_aweme,
    )
    monkeypatch.setattr(crawler, "get_aweme_media", do_nothing)
    monkeypatch.setattr(crawler, "batch_get_note_comments", do_nothing)
    monkeypatch.setattr(
        "media_platform.douyin.core.asyncio.sleep",
        do_nothing,
    )

    await crawler.search()

    assert saved_aweme_ids == ["0", "1", "2", "3", "4"]
    assert crawler.dy_client.request_count == 1


@pytest.mark.asyncio
async def test_login_navigation_continues_after_partial_page_load():
    class TimeoutPage:
        url = "https://www.douyin.com/jingxuan"

        async def goto(self, *_args, **_kwargs):
            raise PlaywrightTimeoutError("background requests still loading")

    login = DouYinLogin(
        login_type="qrcode",
        browser_context=object(),
        context_page=TimeoutPage(),
    )

    await login.open_douyin_page()
