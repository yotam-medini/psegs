#!/bin/bash

set -eu

BAREN=bwv-244-barenreiter-clean.pdf
LILYDIR=/home/yotam/lily.d/bach/bwv244/choral54
TARGET=bwv-244-kamea-barenreiter.pdf
TMP=tmp-scr

mkdir -p ${TMP}

BAREN74=${TMP}/baren-74.pdf
rm -f ${BAREN74}
cpdf -i ${BAREN} 74 -stdout | \
  cpdf -stdin \
  -add-rectangle "495 513" -pos-left "0 230" -color white -o ${BAREN74}
ls -lG ${BAREN74}

BAREN176=${TMP}/baren-176.pdf
rm -f ${BAREN176}
cpdf -i ${BAREN} 176 -stdout | \
  cpdf -stdin \
  -add-rectangle "250 431" -pos-left "0 510" -color white -o ${BAREN176}
ls -lG ${BAREN176}

BAREN207=${TMP}/baren-207.pdf
rm -f ${BAREN207}
cpdf -i ${BAREN} 207 -stdout | \
  cpdf -stdin \
  -add-rectangle "495 431" -pos-left "0 312" -color white -o ${BAREN207}
ls -lG ${BAREN207}

BAREN249=${TMP}/baren-249.pdf
rm -f ${BAREN249}
cpdf -i ${BAREN} 249 -stdout | \
  cpdf -stdin \
  -add-rectangle "495 423" -pos-left "0 320" -color white -stdout | \
  cpdf -stdin \
  -add-rectangle "150 140" -pos-left "0 180" -color white -o ${BAREN249}
ls -lG ${BAREN249}

BAREN290=${TMP}/baren-290.pdf
rm -f ${BAREN290}
cpdf -i ${BAREN} 290 -stdout | \
  cpdf -stdin \
  -add-rectangle "495 330" -pos-left "0 0" -color white -o ${BAREN290}
ls -lG ${BAREN290}

rm -f ${TARGET}
cpdf -merge \
  ${BAREN} 303-314 \
  ${BAREN} 273-289 ${BAREN290} \
  ${LILYDIR}/o_haupt.pdf \
  ${BAREN} 188-199 \
  ${BAREN207} ${BAREN} 208-218 \
  ${LILYDIR}/nun_was_du.pdf \
  ${BAREN74} ${BAREN} 75-90 \
  ${BAREN176} ${BAREN} 177-185 \
  ${LILYDIR}/ich_will_hier.pdf \
  ${BAREN249} ${BAREN} 250-267 \
  ${BAREN} 99-102 \
  ${LILYDIR}/wenn_ich_einmal.pdf \
  ${BAREN} 103-123 \
  ${BAREN} 11-30 \
  -stdout | \
  cpdf -stdin \
  -scale-to-fit a4portrait -o ${TARGET}

ls -lG ${TARGET}
