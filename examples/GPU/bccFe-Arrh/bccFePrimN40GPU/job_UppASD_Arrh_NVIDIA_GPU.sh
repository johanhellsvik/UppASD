#!/bin/bash
#SBATCH -A naiss2026-3-953-gpu # Set the allocation to be charged for this job
#SBATCH -J uppasd             # The name of the script is myjob
#SBATCH -t 3-00:00:00         # 72 hours wall-clock time
#SBATCH -p gpu                # The partition
#SBATCH -G 1                  # Number of GPUs
#SBATCH -n 1                  # Number of tasks
#SBATCH -c 16                 # Number of cpus per task

# The executable is in the bin directory of the build directory, e.g. <UppASD dir>/build_NVIDIA_GNU/bin/sd.*
export SD_BINARY=/nobackup/proj/disk/snic2014-8-7/personal/hellsvik/GitProjects/johanhellsvik/UppASD_gpu_hip_cu/build_NVIDIA_GNU/bin/sd.f95.cuda
export OMP_NUM_THREADS=16

echo "Script initiated at `date` on `hostname`"

time -p ./runme.sh
#time -p $SD_BINARY > out.log

echo "Script finished at `date` on `hostname`"
