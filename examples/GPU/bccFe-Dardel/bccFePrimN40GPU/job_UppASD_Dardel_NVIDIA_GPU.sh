#!/bin/bash
#SBATCH -A pdc.staff          # Set the allocation to be charged for this job
#SBATCH -J uppasd             # The name of the script is myjob
#SBATCH -t 24:00:00           # 24 hours wall-clock time
#SBATCH -p gpugh              # The partition
#SBATCH -G 1                  # Number of GPUs
#SBATCH -n 1                  # Number of tasks
#SBATCH -c 16                 # Number of cpus per task

ml PrgEnv-gnu
ml gcc-native/14
ml cudatoolkit/25.9_13.0
ml craype-accel-nvidia90

# The executable is in the bin directory of the build directory, e.g. <UppASD dir>/build_NVIDIA_GNU/bin/sd.*
export SD_BINARY=/cfs/klemming/home/h/hellsvik/Thora/GitProjects/johanhellsvik/UppASD_gpu_hip_cu_examples/build_NVIDIA_GNU/bin/sd.cuda
export OMP_NUM_THREADS=16

echo "Script initiated at `date` on `hostname`"

time -p ./runme.sh
#time -p $SD_BINARY > out.log

echo "Script finished at `date` on `hostname`"
