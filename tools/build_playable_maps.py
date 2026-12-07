"""Rebuild the four supported worlds with reviewed region inputs, without login."""
import argparse
from build_world import MAPS, build
from map_registered_regions import PROFILE


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', help='Optional isolated output; default is configured web cache')
    args = parser.parse_args(argv)
    for map_id in MAPS:
        build(map_id, output_dir=args.output_dir, region_profile=PROFILE)


if __name__ == '__main__':
    main()
