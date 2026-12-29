# bash scan_all.sh new|old : the whole scan in 8 parts
cd "$(dirname "$0")"; for i in 0 1 2 3 4 5 6 7; do nice -n 19 python scan.py work/pieces.txt $1 ${i}of8 > work/scan_$1_$i.txt 2>&1 & done; wait; cat work/scan_$1_?.txt | grep -E "places|Error|can be seen"
