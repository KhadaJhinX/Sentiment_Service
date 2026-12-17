# -*- coding: utf-8 -*-

from media_platform.weibo.core import WeiboCrawler
import pytest


class FakeWeiboClient:
    def __init__(self):
        self.requested_pages = []

    async def get_note_by_keyword(self, keyword, page, search_type):
        self.requested_pages.append((keyword, page, search_type))
        return {
            "cards": [
                {
                    "card_type": 9,
                    "mblog": {
                        "id": str(index),
                        "user": {},
                    },
                }
                for index in range(30)
            ]
        }


@pytest.mark.asyncio
async def test_search_limit_below_page_size_is_enforced(monkeypatch):
    crawler = WeiboCrawler()
    crawler.wb_client = FakeWeiboClient()
    saved_note_ids = []

    monkeypatch.setattr("config.KEYWORDS", "测试关键词")
    monkeypatch.setattr("config.CRAWLER_MAX_NOTES_COUNT", 5)
    monkeypatch.setattr("config.START_PAGE", 1)
    monkeypatch.setattr("config.WEIBO_SEARCH_TYPE", "default")
    monkeypatch.setattr("config.ENABLE_WEIBO_FULL_TEXT", False)

    async def save_note(note):
        saved_note_ids.append(note["mblog"]["id"])

    async def do_nothing(*_args, **_kwargs):
        return None

    monkeypatch.setattr(
        "media_platform.weibo.core.weibo_store.update_weibo_note",
        save_note,
    )
    monkeypatch.setattr(crawler, "get_note_images", do_nothing)
    monkeypatch.setattr(crawler, "batch_get_notes_comments", do_nothing)
    monkeypatch.setattr(
        "media_platform.weibo.core.asyncio.sleep",
        do_nothing,
    )

    await crawler.search()

    assert saved_note_ids == ["0", "1", "2", "3", "4"]
    assert len(crawler.wb_client.requested_pages) == 1
