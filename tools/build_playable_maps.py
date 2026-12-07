"""Rebuild selected supported worlds with reviewed region inputs, without login."""
import argparse
from build_world import MAPS, build
from map_registered_regions import PROFILE


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', help='Optional isolated output; default is configured web cache')
    parser.add_argument('--map', choices=MAPS, help='Build only this map; omitted builds all registered maps')
    args = parser.parse_args(argv)
    for map_id in ([args.map] if args.map else MAPS):
        build(map_id, output_dir=args.output_dir, region_profile=PROFILE)


if __name__ == '__main__':
    main()
