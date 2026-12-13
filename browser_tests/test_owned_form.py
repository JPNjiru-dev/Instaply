"""Real Chromium checks against an intercepted, synthetic application form.

Run separately: python -m pytest -q browser_tests
No employer, model, mail or hosted database is contacted.
"""
import pytest
from playwright.async_api import async_playwright
from instaply.actions import execute_decisions
from instaply.adapters.greenhouse import GreenhouseAdapter
from instaply.autofill.engine import resolve_field
from instaply.autofill.models import UserProfile

HTML = """<form id="application_form">
<label for="first_name">First name</label><input id="first_name" name="first_name" required>
<label for="email">Email</label><input id="email" name="email" type="email" required>
<button type="submit">Submit application</button></form>
<script>document.querySelector('form').onsubmit = event => {
 event.preventDefault(); document.body.innerHTML = '<h1>Thank you for applying</h1>';
};</script>"""


@pytest.mark.asyncio
@pytest.mark.parametrize("mode", ["draft", "review_required", "approved"])
async def test_owned_form_draft_review_and_confirmed_submission(mode):
    unexpected = []
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch()
        context = await browser.new_context(service_workers="block")

        async def intercept(route):
            if route.request.url == "https://owned.invalid/application":
                await route.fulfill(status=200, content_type="text/html", body=HTML)
            else:
                unexpected.append(route.request.url)
                await route.abort()

        await context.route("**/*", intercept)
        page = await context.new_page()
        await page.goto("https://owned.invalid/application")
        candidates = GreenhouseAdapter().parse_form(await page.content())
        profile = UserProfile(user_id="synthetic", first_name="Jane", last_name="Doe",
                              full_name="Jane Doe", email="jane@example.com")
        decisions = [resolve_field(candidate, profile) for candidate in candidates]
        assert {candidate.id_attr for candidate in candidates} >= {"first_name", "email"}
        if mode == "review_required":
            for decision in decisions:
                decision.required_review = True
        report = await execute_decisions(page, decisions, candidates, dry_run=mode == "draft")
        assert not unexpected
        assert all(outcome.ok for outcome in report.outcomes)
        if mode == "approved":
            assert report.submitted
            assert "Thank you for applying" in await page.locator("body").inner_text()
        else:
            assert not report.submitted
            assert await page.locator("#first_name").input_value() == "Jane"
            assert await page.locator("#email").input_value() == "jane@example.com"
            assert await page.locator("button[type=submit]").count() == 1
        await browser.close()
