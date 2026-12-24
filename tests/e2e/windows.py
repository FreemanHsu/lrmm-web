"""Open game controls through visible launchers, including nested windows."""

PARENTS = {'equipment': 'bag', 'shop': 'bag', 'storage': 'bag', 'collection': 'pets'}
# Service and social buttons toggle their content directly instead of using aria-controls.
TOGGLES = {
    'shop': '#shop-open', 'storage': '#storage-open', 'chat': '#social-toggle',
    'party': '#party-toggle', 'trade': '#trade-toggle', 'guild': '#guild-toggle',
    'minimap': '#minimap-toggle',
}


def dismiss(page, *, keep=(), only=()):
    """Close front to back. Closing the bag also closes its service windows."""
    names = page.locator('[data-window]:visible').evaluate_all(
        'els=>els.sort((a,b)=>Number(b.style.zIndex)-Number(a.style.zIndex)).map(e=>e.dataset.window)')
    for name in names:
        if name in keep or (only and name not in only):
            continue
        window = page.locator('#window-' + name)
        if window.is_visible():
            window.locator(':scope > header button[aria-label^="关闭"]').click()
            window.wait_for(state='hidden')


def panels(page, *names):
    """Show only the requested windows and their launchers, or close all."""
    if not page.locator('#window-role').count():
        return False
    parents = [PARENTS[name] for name in names if name in PARENTS]
    wanted = dict.fromkeys([*parents, *names])
    dismiss(page, keep=wanted)
    for name in wanted:
        window = page.locator('#window-' + name)
        if window.is_hidden():
            launcher = TOGGLES.get(name, f'[aria-controls="window-{name}"]')
            page.locator(launcher + ':visible').first.click()
            window.wait_for()
        fold = window.locator(':scope > header button[aria-expanded=false]')
        if fold.count():
            fold.click()
    return True


def expose(page, selector):
    target = page.locator(selector).first
    if target.is_visible() or not page.locator('#window-role').count():
        return
    name = target.evaluate("el=>el.closest('[data-window]')?.dataset.window")
    if name:
        panels(page, name)
        target.wait_for()
