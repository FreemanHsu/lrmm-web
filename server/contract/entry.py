"""Check the served entry and its loading order without a running game service."""
from html.parser import HTMLParser

REQUIRED = (
    'src/world/frontier.js', 'remake-frontier.js', 'map-bgm/map-bgm-assets.js',
    'src/ui/music.js', 'minimap/maps.js', 'src/ui/minimap.js', 'map-motion.js', 'src/world/scene.js',
    'gameplay-assets.js', 'src/ui/battle-hud.js', 'src/gameplay/collection.js', 'src/gameplay/economy.js',
    'src/gameplay/pets.js', 'src/gameplay/assist.js', 'src/gameplay/journal.js', 'src/gameplay/adventure.js',
    'src/gameplay/itinerary.js', 'src/gameplay/story.js', 'src/gameplay/npc.js', 'src/gameplay/field.js', 'src/gameplay/panel.js',
    'npc-assets.js', 'src/world/npcs.js', 'src/world/view.js', 'src/world/navigation.js', 'avatar-assets.js', 'gear-motion.js', 'src/world/avatar.js', 'src/world/effects.js',
    'src/ui/character-selection.js', 'src/world/objects.js', 'src/social/chat.js',
    'src/social/party.js', 'src/social/trade.js', 'src/social/guild.js', 'src/social/community.js',
    'src/core/connection.js', 'src/ui/windows.js', 'src/ui/shortcuts.js', 'src/ui/guide.js', 'src/ui/dock.js', 'src/ui/entry.js', 'src/main.js',
)
STYLES = (
    'styles/battle-hud.css', 'styles/game.css', 'styles/social.css', 'styles/party.css',
    'styles/trade.css', 'styles/guild.css', 'styles/windows.css', 'styles/classic.css', 'styles/npc.css', 'styles/story.css',
)


class Sources(HTMLParser):
    def __init__(self):
        super().__init__()
        self.scripts = []
        self.styles = []

    def handle_starttag(self, tag, attrs):
        if tag == 'script':
            src = dict(attrs).get('src')
            assert attrs == [('src', src), ('defer', None)], attrs
            self.scripts.append(src)
        elif tag == 'link' and dict(attrs).get('rel') == 'stylesheet':
            href = dict(attrs).get('href')
            assert attrs == [('rel', 'stylesheet'), ('href', href)], attrs
            self.styles.append(href)


def verify(html):
    page = Sources()
    page.feed(html)
    page.close()
    assert tuple(page.scripts) == REQUIRED, page.scripts
    assert tuple(page.styles) == STYLES, page.styles
    return page.scripts
