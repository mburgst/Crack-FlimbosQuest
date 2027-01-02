# Qualification of the EasyFlash cartridge (PAL and NTSC) with the scripts of the disks. Hidden VICE.
cd "$(dirname "$0")/.."
C=Dist/FlimbosQuest-Ultimate-NewMenu-r4-EasyFlash.crt
Q=Build/EasyFlash/qual
KP="--image $C --build-folder Build/EasyFlash/Krill-PAL --video pal"; KN="--image $C --build-folder Build/EasyFlash/Krill-NTSC --video ntsc"
mkdir -p $Q
run() { n=$1; s=$2; o=$3; shift 3; rm -rf "$Q/$n"
  if python TrainerMenu/qualify_newmenu.py $s $o $Q/$n "$@" > $Q/$n.txt 2>&1; then echo "RESULT $n PASS"; else echo "RESULT $n FAIL"; fi; }
run pal-yes game --folder $KP --trainers yes --options 101010 --start-world 3 &
run ntsc-yes game --folder $KN --trainers yes --options 010100 --start-world 6 &
run pal-no game --folder $KP --trainers no &
run ntsc-no game --folder $KN --trainers no &
wait
run pal-story story --out $KP --trainers yes &
run ntsc-story story --out $KN --trainers no &
python TrainerMenu/test_playthrough.py pal crt > $Q/play-pal.txt 2>&1 &
python TrainerMenu/test_playthrough.py ntsc crt > $Q/play-ntsc.txt 2>&1 &
wait
grep -h 'RESULT\|FAIL' $Q/play-*.txt
