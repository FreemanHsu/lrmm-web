"""Observe one frame without dispatching events or changing target identity."""
import re


def observe_patrol(page, kind):
    view = page.wait_for_function("""kind => {
        const rows = Array.from(document.querySelectorAll('#monster-list option[data-kind]'))
            .filter(option => option.dataset.kind === kind)
            .map(option => [option.value, option.textContent]);
        return rows.length ? rows : false;
    }""", arg=str(kind), timeout=16000)
    try:
        rows = view.json_value()
        assert rows and all(key and label for key, label in rows), (kind, rows)
        return rows
    finally:
        view.dispose()


def select_target(page, kind, instance, candidates, record):
    if not candidates and instance is None:
        # The last patrol can leave the viewport between the two reads.
        # No selection or attack has been sent. Read one nonempty frame.
        candidates = observe_patrol(page, kind)
        record('patrol visible again', kind=kind, count=len(candidates))
    enemy = instance or min(candidates, key=lambda row:int(re.search(r'(\d+) 格',row[1])[1]))[0]
    assert any(key == enemy for key,_ in candidates), (enemy, candidates)
    return enemy
