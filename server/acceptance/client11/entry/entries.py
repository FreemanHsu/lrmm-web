"""Check the served entry and its loading order without a running game service."""
from html.parser import HTMLParser

REQUIRED = (
    'frontier-index.js', 'remake-frontier.js', 'map-bgm/map-bgm-assets.js',
    'map-bgm-ui.js', 'minimap/maps.js', 'minimap-ui.js', 'world-scene.js',
    'gameplay-assets.js', 'battle-hud.js', 'remake-collection.js', 'remake-economy.js',
    'remake-pets.js', 'remake-assist.js', 'remake-adventure.js', 'remake-game.js',
    'remake-world.js', 'navigation.js', 'avatar-assets.js', 'avatar.js', 'effects.js',
    'character-selection-ui.js', 'map-object-renderer.js', 'remake-social.js',
    'remake-party.js', 'remake-trade.js', 'remake-guild.js', 'remake-community.js',
    'remake-connection.js', 'remake.js', 'world-player.js',
)
STYLES = (
    'battle-hud.css', 'remake.css', 'remake-social.css', 'remake-party.css',
    'remake-trade.css', 'remake-guild.css',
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
