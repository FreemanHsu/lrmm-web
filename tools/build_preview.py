"""Rebuild all current preview assets; keep the browser UI and original files intact."""
from build_animations import build as build_animations
from build_world import ALL_MAP_IDS, build as build_world
from map_registered_regions import PROFILE as REGION_PROFILE
from render_scene import render
from build_gameplay_assets import build as build_gameplay

if __name__ == '__main__':
    build_animations()
    for map_id in ALL_MAP_IDS:
        build_world(map_id, region_profile=REGION_PROFILE)
    build_gameplay()
    from build_supported_avatars import build as build_avatars
    build_avatars()
    from build_supported_effects import build as build_effects
    build_effects()
    from build_core_icons import build_core_icons
    from decode import CLIENT, OUT, PROJECT
    from build_panel_icons import build as build_panel_icons, install as install_panel_icons
    install_panel_icons(PROJECT, build_panel_icons(CLIENT), check=False)
    from build_native_hud import build as build_native_hud, install as install_native_hud
    install_native_hud(PROJECT, build_native_hud(CLIENT), check=False)
    from build_field_audio import build as build_field_audio
    build_field_audio(CLIENT, OUT/'field-audio')
    from build_native_entry import build as build_native_entry, install as install_native_entry
    install_native_entry(PROJECT, build_native_entry(CLIENT), check=False)
    build_core_icons(CLIENT, OUT/'core-icons')
    from build_npc_assets import build_npc_assets
    build_npc_assets(CLIENT, OUT)
    from build_npc_marked_assets import build_npc_marked_assets
    build_npc_marked_assets(CLIENT, OUT)
    from build_selfheal_assets import build_selfheal_assets
    build_selfheal_assets(CLIENT, OUT/'selfheal')
    from build_evasion_assets import build_evasion_assets
    build_evasion_assets(CLIENT, OUT/'evasion')
    from build_counter_assets import build_counter_assets
    build_counter_assets(CLIENT, OUT/'counter')
    from build_owner_shield_assets import build as build_owner_shield
    build_owner_shield(CLIENT, OUT/'owner-shield')
    from build_world_map_assets import build as build_world_map
    build_world_map(CLIENT, OUT/'world-map')
    from build_minimap_assets import build as build_minimap
    build_minimap(CLIENT)
    from build_quest_journal import build as build_quest_journal
    build_quest_journal(CLIENT)
    from build_drop_notice_assets import build as build_drop_notice
    build_drop_notice(CLIENT, OUT/'drop-notice')
    from build_map_bgm_assets import build as build_map_bgm
    build_map_bgm(CLIENT, OUT/'map-bgm')
    from build_forest_attached_effect import build_forest_attached_effect
    build_forest_attached_effect(CLIENT, OUT/'forest-effect')
    from build_fireball_assets import build_fireball_assets
    build_fireball_assets(CLIENT, OUT/'fireball')
    from build_low_fireball_assets import build_low_fireball_assets
    build_low_fireball_assets(CLIENT, OUT/'fireball-low')
    from build_stun_assets import build_stun_assets
    build_stun_assets(CLIENT, OUT/'stun')
    from build_area_stun_assets import build_area_stun_assets
    build_area_stun_assets(CLIENT, OUT/'area-stun')
    from build_area_heal_assets import build_area_heal_assets
    build_area_heal_assets(CLIENT, OUT/'area-heal')
    from build_area_damage_assets import build_area_damage_assets
    build_area_damage_assets(CLIENT, OUT/'area-damage')
    from build_pet_target_assets import build_pet_target_cache
    build_pet_target_cache(CLIENT)
    from build_pet_family_assets import build_pet_family_cache
    build_pet_family_cache(CLIENT)
    from build_pet543_assets import build_pet543_cache
    build_pet543_cache(CLIENT)
    from build_ranch_effects import build as build_ranch_effects
    build_ranch_effects(CLIENT, OUT/'ranch-effects')
    from build_chat_emotes import build as build_chat_emotes
    build_chat_emotes(CLIENT, OUT/'chat-emotes')
    from build_character_creation_preview import build_character_creation_preview
    from build_character_name_policy import build_policy
    build_character_creation_preview(CLIENT, OUT/'character-creation')
    build_policy(OUT/'character-name-policy', CLIENT)
    render()
    from stage_evidence import stage
    stage()
    # Calibrated replay data is a stable, reviewed fixture, not a required Windows capture.
    import json
    replay=(PROJECT/'tests/fixtures/runtime-calibration.json').read_text()
    (OUT/'runtime-calibration.json').write_text(replay)
    (OUT/'runtime-calibration.js').write_text('window.RUNTIME_CALIBRATION='+replay+';\n')
