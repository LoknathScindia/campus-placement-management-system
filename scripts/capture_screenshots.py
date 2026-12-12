"""Capture a truthful subset of CPMS screenshots from a live seeded application.

This script never creates mock images. It signs into the running site and captures
only pages it can reach. Complete the stateful application/outcome workflow in the
browser before capturing the remaining files listed in docs/SCREENSHOTS.md.
"""
import argparse
from pathlib import Path

from playwright.sync_api import sync_playwright


PASSWORD = "DemoPass!2026"


def sign_in(page, base_url, email):
    page.context.clear_cookies()
    page.goto(f"{base_url}/auth/login", wait_until="networkidle")
    page.locator("input[name=email]").fill(email)
    page.locator("input[name=password]").fill(PASSWORD)
    page.get_by_role("button", name="Sign in").click()
    page.wait_for_load_state("networkidle")


def capture(page, directory, filename):
    page.screenshot(path=str(directory / filename), full_page=True)
    print(f"Captured {filename}: {page.url}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base-url", default="http://localhost:5000")
    parser.add_argument("--output", default="screenshots")
    args = parser.parse_args()
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(viewport={"width": 1440, "height": 1000})
        page.goto(f"{args.base_url}/auth/login", wait_until="networkidle")
        capture(page, output, "01-login-page.png")

        sign_in(page, args.base_url, "eligible.student@cpms.local")
        capture(page, output, "02-student-dashboard.png")
        page.goto(f"{args.base_url}/student/profile", wait_until="networkidle")
        capture(page, output, "03-student-profile.png")
        page.goto(f"{args.base_url}/student/drives", wait_until="networkidle")
        capture(page, output, "04-recruitment-drives.png")
        first_drive = page.locator("a", has_text="View details").first
        if first_drive.count():
            first_drive.click()
            page.wait_for_load_state("networkidle")
            capture(page, output, "05-eligibility-details.png")

        sign_in(page, args.base_url, "officer.demo@cpms.local")
        capture(page, output, "10-placement-officer-dashboard.png")
        page.goto(f"{args.base_url}/officer/students", wait_until="networkidle")
        capture(page, output, "11-student-verification.png")
        page.goto(f"{args.base_url}/officer/drives/new", wait_until="networkidle")
        capture(page, output, "12-create-recruitment-drive.png")
        page.goto(f"{args.base_url}/sdg", wait_until="networkidle")
        capture(page, output, "22-sdg-mapping.png")

        sign_in(page, args.base_url, "recruiter.technova@cpms.local")
        capture(page, output, "15-recruiter-dashboard.png")
        browser.close()

    print("Capture the stateful workflow screenshots manually after following docs/DEMO_GUIDE.md.")


if __name__ == "__main__":
    main()
