#!/bin/sh
# Download the vendor datasheets this design was checked against (not redistributed in this repo).
# Text copies for grepping: pdftotext -layout <file>.pdf
set -e
cd "$(dirname "$0")"
get() { curl -fL -o "$1" "$2"; }
get cs43131-datasheet.pdf https://www.cirrus.com/docs/ds/cs43131-datasheet.pdf
get esp32-s3_datasheet_en.pdf https://www.espressif.com/sites/default/files/documentation/esp32-s3_datasheet_en.pdf
get pca9306.pdf https://www.ti.com/lit/ds/symlink/pca9306.pdf
get sn74axc4t245.pdf https://www.ti.com/lit/ds/symlink/sn74axc4t245.pdf
get tps22810.pdf https://www.ti.com/lit/ds/symlink/tps22810.pdf
get tps62840.pdf https://www.ti.com/lit/ds/symlink/tps62840.pdf
get tps7a20.pdf https://www.ti.com/lit/ds/symlink/tps7a20.pdf
