#!/bin/bash

set =u

ORIG=Matthaus_Passion-BWV-244-20th_printing-Barenreiter-Urtext-isbn13-9789790006461.pdf
TARGET=bwv-244-barenreiter-clean.pdf

TMPDIR=tmp-scr
rm -rf ${TMPDIR}
mkdir -p ${TMPDIR}

BEGIN=2
END=315
# BEGIN=12
# END=12

./baren-clean.py -tmpdir ${TMPDIR} -i Matthaus_Passion-BWV-244-20th_printing-Barenreiter-Urtext-isbn13-9789790006461.pdf -o ${TMPDIR}/clean.pdf -b ${BEGIN} -e ${END}

cpdf -o ${TARGET} ${ORIG} 1 ${TMPDIR}/clean.pdf ${ORIG} 316
ls -lG ${TARGET}
