#!/bin/bash
# low.sh <script.py> [args]: python below normal priority, one maths thread
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONUTF8=1; unset UE_LEVEL_WORKER_LEVEL MTMI_PARTS_DIR MTMI_MOD_NAME MTMI_FOLIAGE_EXCLUDE
exec nice -n 10 python "$@"
