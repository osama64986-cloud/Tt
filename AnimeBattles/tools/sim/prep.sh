#!/bin/bash
# usage: prep.sh <AnimeBattles dir> [sim dir]  -> regenerates main.mjs from BP/scripts/main.js
AB=${1:-/home/user/Tt/AnimeBattles}; SIM=${2:-$(cd "$(dirname "$0")" && pwd)}
sed 's#"@minecraft/server"#"./mock.mjs"#' $AB/BP/scripts/main.js > $SIM/main.mjs
echo "export { FIGHTERS, state };" >> $SIM/main.mjs
# ALLWARN=1 when running: every warning (not only the first per tag) with the main.js line it came from
sed -i 's/  if (warned.has(tag)) return;/  if (!process.env.ALLWARN \&\& warned.has(tag)) return;/' $SIM/main.mjs
sed -i 's/console.warn(`\[AnimeBattles\] ${tag}: ${e}`);/console.warn(`[AnimeBattles] ${tag}: ${e}${process.env.ALLWARN \&\& e \&\& e.stack ? " @ " + e.stack.split("\\n").slice(1, 3).join(" < ").replace(\/file:[^ ]*main.mjs:\/g, "L") : ""}`);/' $SIM/main.mjs
