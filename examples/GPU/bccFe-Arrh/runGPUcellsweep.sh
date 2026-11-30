#! /bin/bash
for Nx in 20 30 40 50 60 70 80 90 100
do
    # Sweep of cell sizes
    mkdir GPUN$Nx/ 2>/dev/null
    echo "Nx: " $Nx
    cp -r bccFePrimN40GPU/* GPUN$Nx/
    cd GPUN$Nx/
    sed -i "s/\/40/\/$Nx/g" runme.sh
    chmod 755 runme.sh
    sbatch job_UppASD_Dardel_NVIDIA_GPU.sh
    cd ..
done
exit
