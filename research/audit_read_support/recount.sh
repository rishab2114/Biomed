#!/bin/bash
# $1 sample, $2.. CRAM urls
S=$1; shift; i=0
for u in "$@"; do i=$((i+1)); (
  for t in 1 2 3; do
    samtools view -u -M -L $S.pick.bed -T /tmp/claude-0/dv/common/grch38.fa "$u" 2>>$S.$i.err | \
    samtools mpileup -B -q 20 -Q 10 --ff UNMAP,SECONDARY,QCFAIL,DUP,SUPPLEMENTARY -l $S.pick.bed -f /tmp/claude-0/dv/common/grch38.fa -a - 2>>$S.$i.err > $S.$i.pileup.tmp && [ -s $S.$i.pileup.tmp ] && mv $S.$i.pileup.tmp $S.$i.pileup && break
    sleep 10; done ) & done; wait; echo "$S done"
