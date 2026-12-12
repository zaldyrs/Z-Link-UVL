#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
out=$(mktemp -d)
trap 'rm -f "$out/test" "$out"/{a,b}/{imports.txt,libzlink_ui_review.a}; rmdir "$out"/{a,b} "$out"' EXIT
mkdir "$out"/{a,b}
cc -std=c99 -Wall -Wextra -Werror -fsanitize=undefined -fno-sanitize-recover=all -Inative \
  native/{zstock,zfactory,ztyt_stream,zapp,zui,zui_draw,zsat_reader,zsat_navigation,zsat_service,zgps,zaprs,zchannel}.c \
  tests/test_zstock.c -lm -o "$out/test"
"$out/test"
for build in a b; do bash native/build_ui_library.sh "$out/$build"; done
cmp "$out"/{a,b}/libzlink_ui_review.a
cmp "$out"/{a,b}/imports.txt
echo 'PASS snapshot tests and two identical ARM application archives'
bash tests/mod05_frames.sh
