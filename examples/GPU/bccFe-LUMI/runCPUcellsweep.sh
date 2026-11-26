#! /bin/bash
for Nx in 20 30 40 50 60 #70 80 90 100
do
    # Sweep of cell sizes
    mkdir CPUN$Nx/ 2>/dev/null
    echo "Nx: " $Nx
    cp -r bccFePrimN40CPU/* CPUN$Nx/
    cd CPUN$Nx/
    sed -i "s/\/40/\/$Nx/g" runme.sh
    chmod 755 runme.sh
    sbatch job_UppASD_LUMI_AMD_GPU.sh
    cd ..
done
exit
