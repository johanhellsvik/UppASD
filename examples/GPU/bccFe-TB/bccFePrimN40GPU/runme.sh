#! /bin/bash
export SD_BINARY=/home/johanhellsvik/GitProjects/johanhellsvik/UppASD_gpu_hip_cu_examples/buildCuda/bin/sd.f95.cuda
for Temp in 800 810 820 830 840 850 860 870 880 890 900 910 920 930 940 950 960
do
    # Initial phase
    mkdir IT$Temp/ 2>/dev/null
    echo "Temp: " $Temp
    cp Base/* IT$Temp/
    cd IT$Temp/
    sed -i "s/NX/40/g" inpsd.dat
    sed -i "s/NY/40/g" inpsd.dat
    sed -i "s/NZ/40/g" inpsd.dat
    sed -i "s/NSTEP/1000/g" inpsd.dat
    sed -i "s/TEMP/$Temp/g" inpsd.dat
    sed -i "s/DAMP/1.00/g" inpsd.dat
    if [ $Temp -ne 800 ]
    then
	sed -i "s/INITMAG/4/" inpsd.dat
	sed -i "s/#restart/restart/" inpsd.dat
	cp ../restart.bccFe000.out .
    else
	sed -i "s/INITMAG/3/" inpsd.dat
    fi
    ${SD_BINARY} > out.log
    cp restart.bccFe000.out ../
    cd ..

    # Measurement phase
    mkdir MT$Temp/ 2>/dev/null
    echo "Temp: " $Temp
    cp Base/* MT$Temp/
    cd MT$Temp/
    sed -i "s/NX/40/g" inpsd.dat
    sed -i "s/NY/40/g" inpsd.dat
    sed -i "s/NZ/40/g" inpsd.dat
    sed -i "s/NSTEP/10000/g" inpsd.dat
    sed -i "s/TEMP/$Temp/g" inpsd.dat
    sed -i "s/DAMP/1.00/g" inpsd.dat
    sed -i "s/INITMAG/4/" inpsd.dat
    sed -i "s/#restart/restart/" inpsd.dat
    cp ../restart.bccFe000.out .
    ${SD_BINARY} > out.log
    cp restart.bccFe000.out ../
    cd ..
done
exit
