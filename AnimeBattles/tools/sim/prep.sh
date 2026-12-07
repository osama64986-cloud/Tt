#!/bin/bash
# usage: prep.sh <AnimeBattles dir> [sim dir]  -> regenerates main.mjs from BP/scripts/main.js
AB=${1:-/home/user/Tt/AnimeBattles}; SIM=${2:-$(cd "$(dirname "$0")" && pwd)}
sed 's#"@minecraft/server"#"./mock.mjs"#' $AB/BP/scripts/main.js > $SIM/main.mjs
echo "export { FIGHTERS, state };" >> $SIM/main.mjs
