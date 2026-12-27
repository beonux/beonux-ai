#!/bin/bash -eu
cp usr/bin/beonux-assist fuzz/beonux_assist.py
compile_python_fuzzer fuzz/fuzz_policy.py --paths fuzz
zip -q -j "$OUT/fuzz_policy_seed_corpus.zip" fuzz/corpus/policy/*
