#! /bin/bash
for Nx in 20 30 40 50 60 #70 80 90 100
do
    # Sweep of cell sizes
    mkdir CPUt16N$Nx/ 2>/dev/null
    echo "Nx: " $Nx
    cp -r bccFePrimN40CPU/* CPUt16N$Nx/
    cd CPUt16N$Nx/
    sed -i "s/\/40/\/$Nx/g" runme.sh
    chmod 755 runme.sh
    sbatch job_UppASD_Arrh_AMD_CPU.sh
    cd ..
done
exit
