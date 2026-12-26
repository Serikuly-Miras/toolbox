#!/bin/sh
set -eu
conf="$HOME/.config/toolbox/s3"
set -a
. "$conf/restic.env"
set +a
export RESTIC_PASSWORD_FILE="$conf/restic.pass"
export GODEBUG="${GODEBUG:+$GODEBUG,}http2client=0"
exec restic -o s3.connections="${S3_CONNECTIONS:-64}" "$@"
