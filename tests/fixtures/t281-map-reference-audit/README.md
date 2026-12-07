# T281 synthetic reference fixture

The `data/` files are generated solely by `make_fixture.py`: one 2×2 XMP cell grid,
one object using action 0/step 0/direction 0, a one-layer INA, one 1×1 AN frame,
and one tile frame. They contain no copied client bytes, credentials, or server state.

The unit suite uses the same builders in a temporary directory to generate missing,
negative/out-of-range frame, unsupported name/layer/header/secondary/tail, and
truncation cases. Production source resources are not needed. AN/tile auditing
checks container structure only, not the synthetic RLE's rendered pixels.
