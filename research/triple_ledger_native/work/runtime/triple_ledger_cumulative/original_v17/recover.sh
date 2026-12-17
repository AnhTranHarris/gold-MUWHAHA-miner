set -e
T=/tmp/aovl17; m=$1; q=/tmp/aovl16/raw/month0$m.bin
$T/native "$q" $T/n$m.bin
$T/scan11 $T/n$m.bin "$q" $T/e$m
$T/scan13 $T/n$m.bin $T/e$m.events "$q" $T/c$m
$T/scan14 $T/c$m.rows "$q" $T/m$m
