#!/bin/bash
# Re-run against the archived code, even after the current branch changes.
set -euo pipefail
cd "$(dirname "$0")"
src=$PWD
cd ../../../..
rev=889a142027bb1c142293758a13a895bdc0dbe8df
export GOENV=off GOWORK=off GOPROXY=off GOPATH="$PWD/var/s1/go" GOCACHE="$PWD/var/v010/balance-buildcache"
mkdir -p "$PWD/var/v010"
tmp=$(mktemp -d "$PWD/var/v010/balance.XXXXXXXX")
trap 'rm -rf -- "$tmp"' EXIT
git archive "$rev" server/go.mod server/go.sum server/internal server/content/inventory | tar -x -C "$tmp"
cp "$src/baseline_test.go.txt" "$tmp/server/internal/session/v09_baseline_test.go"
cd "$tmp/server"
go version
echo "$rev"
go test -count=1 -v ./internal/session ./internal/combat ./internal/quests ./internal/growth ./internal/economy \
  -run '^Test(V09|CampaignEconomy|HuntDropBoundaries|HuntPartyAndRespawn|Contribution|QuestMaterialLimits|AwardRotationAndPersonalProtection|FullExpedition|PartyAndPetConservation|TierSuppliesAndCrystals)'
