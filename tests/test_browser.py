import os

import pytest


@pytest.mark.skipif(not os.environ.get("CPMS_BROWSER_BASE_URL"), reason="Set CPMS_BROWSER_BASE_URL after starting the live application.")
def test_login_page_with_playwright():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page()
        page.goto(os.environ["CPMS_BROWSER_BASE_URL"] + "/auth/login")
        assert page.get_by_role("heading", name="Sign in to CPMS").is_visible()
        browser.close()
