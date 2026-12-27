"""Check exact offline downloads in headless Edge."""
from playwright.sync_api import sync_playwright
from catalogue import ROOT,records


def main(**kwargs):
    for folder,_ in records(ROOT,kwargs.get("filter","")):
        inspect(folder/"assembly")


def inspect(assembly):
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="msedge",headless=True)
        page = browser.new_page(offline=True,viewport={"width":1160,"height":850},has_touch=True)
        errors = []
        page.on("pageerror",lambda error:errors.append(str(error)))
        page.goto((assembly/"assembly_instructions.html").as_uri())
        assert page.locator("#jump").input_value()=="page-01"
        assert page.locator(".print-page").count()==8
        for label,name in (("Save PDF","assembly_instructions.pdf"),("Parts CSV","parts.csv")):
            with page.expect_download() as pending:
                page.get_by_role("button",name=label).click()
            assert pending.value.path().read_bytes()==(assembly/name).read_bytes()
        page.locator("#jump").select_option("page-03")
        assert page.locator("#links a").count()==6
        page.goto((assembly/"assembly_instructions.html").as_uri()+"#step-3")
        page.wait_for_function("document.querySelector('#jump').value==='page-04'")
        page.locator("#page").evaluate("img=>img.decode()")
        page.set_viewport_size({"width":390,"height":844})
        page.locator("#zoom").click()
        assert page.locator("#viewer").evaluate("v=>v.scrollWidth>v.clientWidth")
        page.locator("#zoom").click()
        page.keyboard.press("ArrowRight")
        assert page.locator("#jump").input_value()=="page-05"
        page.emulate_media(media="print")
        assert page.locator(".print-page").first.is_visible() and not page.locator("nav").is_visible()
        assert not errors,errors
        browser.close()
    print("PDF, CSV, six links, mobile zoom, navigation and print mode passed.")


if __name__=="__main__":
    main()
