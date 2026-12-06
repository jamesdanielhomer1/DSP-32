#!/bin/sh
# render the board's top view (fab outlines, courtyards, outline, zone notes) to out/pcb_top.png
cd "$(dirname "$0")/.."
LAYERS=${LAYERS:-F.Fab,F.CrtYd,Edge.Cuts,Dwgs.User}
kicad-cli pcb export pdf --layers $LAYERS --ev -o out/pcb_top.pdf esp32-dongle.kicad_pcb >/dev/null
DPI=${DPI:-700}
pdftoppm -r $DPI -png -singlefile -x 0 -y 0 -W $((DPI*36/25)) -H $((DPI*70/25)) out/pcb_top.pdf out/pcb_top
