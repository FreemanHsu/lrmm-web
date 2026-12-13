"""Rebuild selected supported worlds with reviewed region inputs, without login."""
import argparse
from build_world import ALL_MAP_IDS, MAPS, build
from map_registered_regions import PROFILE, FRONTIER_IDS


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', help='Optional isolated output; default is configured web cache')
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--map', choices=ALL_MAP_IDS, help='Build only this map')
    group.add_argument('--frontier', action='store_true', help='Build only expansion maps')
    args = parser.parse_args(argv)
    map_ids = FRONTIER_IDS if args.frontier else MAPS
    if args.map:
        map_ids = (args.map,)
    for map_id in map_ids:
        build(map_id, output_dir=args.output_dir, region_profile=PROFILE)


if __name__ == '__main__':
    main()
