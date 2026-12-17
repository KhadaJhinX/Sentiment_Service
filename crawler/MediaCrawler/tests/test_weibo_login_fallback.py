# -*- coding: utf-8 -*-

import os

import httpx
from media_platform.weibo.client import WeiboClient
from media_platform.weibo.login import WeiboLogin
from playwright.async_api import async_playwright
import pytest


class DummyBrowserContext:
    def __init__(self):
        self.clear_count = 0

    async def clear_cookies(self):
        self.clear_count += 1

    async def cookies(self):
        return []


class DummyPage:
    def __init__(self):
        self.context = DummyBrowserContext()
        self.visited_urls = []

    async def goto(self, url, **_kwargs):
        self.visited_urls.append(url)


class FakeHttpClient:
    def __init__(self):
        self.request_count = 0

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_args):
        return None

    async def request(self, method, url, **_kwargs):
        self.request_count += 1
        request = httpx.Request(method, url)
        return httpx.Response(418, request=request)


@pytest.mark.asyncio
async def test_http_418_clears_stale_session_and_opens_login(monkeypatch):
    page = DummyPage()
    fake_http_client = FakeHttpClient()
    monkeypatch.setattr(
        "media_platform.weibo.client.make_async_client",
        lambda **_kwargs: fake_http_client,
    )

    client = WeiboClient(
        headers={"Cookie": "stale=session"},
        playwright_page=page,
        cookie_dict={"stale": "session"},
    )

    assert await client.pong() is False
    assert fake_http_client.request_count == 1
    assert page.context.clear_count == 1
    assert client.headers["Cookie"] == ""
    assert client.cookie_dict == {}

    monkeypatch.setattr("config.LOGIN_TYPE", "qrcode")
    login = WeiboLogin(
        login_type="qrcode",
        browser_context=page.context,
        context_page=page,
    )

    async def login_succeeded(_previous_session):
        return True

    async def open_qrcode_page():
        await page.goto(login.weibo_sso_login_url)

    login.open_qrcode_login_page = open_qrcode_page
    login.check_login_state = login_succeeded
    await login.begin()

    assert page.visited_urls == [login.weibo_sso_login_url]


@pytest.mark.asyncio
@pytest.mark.skipif(
    os.getenv("RUN_WEIBO_LIVE_TEST") != "1",
    reason="requires live access to the Weibo login page",
)
async def test_live_weibo_qrcode_is_rendered():
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch(
            channel="chrome",
            headless=True,
        )
        context = await browser.new_context()
        page = await context.new_page()
        login = WeiboLogin(
            login_type="qrcode",
            browser_context=context,
            context_page=page,
        )

        await login.open_qrcode_login_page()

        qrcode = page.locator("img.w-full.h-full")
        assert await qrcode.count() == 1
        assert await qrcode.evaluate("(image) => image.naturalWidth") > 0
        await browser.close()
