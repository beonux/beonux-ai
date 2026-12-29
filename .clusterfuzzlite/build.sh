#!/bin/bash -eu
cp usr/bin/beonux-assist fuzz/beonux_assist.py
cp -r usr/lib/beonux-ai/beonux_agent fuzz/
for part in policy agent; do
  compile_python_fuzzer "fuzz/fuzz_$part.py" --paths fuzz
  zip -q -j "$OUT/fuzz_${part}_seed_corpus.zip" "fuzz/corpus/$part"/*
done
