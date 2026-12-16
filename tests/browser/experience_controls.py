"""Open the same visible windows that players use in the field."""
SOURCE='tests/browser/experience_controls.py'


def front(page, panel):
    window=page.locator('#'+panel)
    if window.is_hidden() or window.get_attribute('data-front') is None:
        target=page.locator(f'#play-tools [aria-controls="{panel}"]')
        service=page.locator(f'#service-actions [aria-controls="{panel}"]')
        if service.count():
            front(page,'system-panel')
            target=service
        target.click()
    page.locator('#'+panel+'[data-front]').wait_for(state='visible')


def close(page, panel):
    window=page.locator('#'+panel)
    if window.is_visible():
        if panel=='skills-panel':
            # Skills use a dedicated fold control. The toolbar also folds
            # a background skills window instead of raising it.
            selector = '#skills-toggle' if window.get_attribute('data-front') is None else '#skills-fold'
            page.locator(selector).click()
            window.wait_for(state='hidden')
            return
        front(page,panel)
        window.locator(f'[data-panel-close="{panel}"]').click()
        window.wait_for(state='hidden')


def focus_source(page):
    front(page,'system-panel')
    control=page.locator('#quickbar-source')
    control.scroll_into_view_if_needed()
    control.focus()
    assert control.evaluate('el=>document.activeElement===el')


def direct_mode(page, enabled):
    front(page,'system-panel')
    help_panel=page.locator('#play-help')
    if help_panel.get_attribute('open') is None:
        help_panel.locator('summary').click()
    page.locator('#direct-scene').set_checked(enabled)
    help_panel.locator('summary').click()
    close(page,'system-panel')
