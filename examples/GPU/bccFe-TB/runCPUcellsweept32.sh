#! /bin/bash
for Nx in 20 30 40 50 60 #70 80 90 100
do
    # Sweep of cell sizes
    mkdir CPUt32N$Nx/ 2>/dev/null
    echo "Nx: " $Nx
    cp -r bccFePrimN40CPU/* CPUt32N$Nx/
    cd CPUt32N$Nx/
    sed -i "s/\/40/\/$Nx/g" runme.sh
    sed -i "s/16/32/g" job_UppASD_Arrh_AMD_CPU.sh
    chmod 755 runme.sh
    #sbatch job_UppASD_Arrh_AMD_CPU.sh
    cd ..
done
exit
