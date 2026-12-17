import numpy as np
import glob
import re
from datetime import datetime
import matplotlib.pyplot as pp
from matplotlib.pyplot import cm
pp.style.use('default')
pp.rc("figure", facecolor="white")

# Load the autocorrelation from `autocorr.simid.out`
autocorr=np.genfromtxt("autocorr.CuMn0000.out")
na=autocorr.shape
print(na)

# Load the waiting times t_w from acfile
tw=np.genfromtxt("acfile")
nb=tw.shape
print(nb)

# Walltime in seconds of a run, read from its slurm output file
def walltime(rundir):
      log=open(glob.glob(rundir+"/slurm-*.out")[0]).read()
      # Finished runs report the elapsed time
      m=re.search(r"^real\s+([0-9.]+)", log, re.M)
      if m:
            return float(m.group(1))
      # Runs cancelled due to time limit: from start time to cancellation time
      start=re.search(r"Script initiated at \w+ (\w+ +\d+ [\d:]+) \w+ (\d+)", log)
      start=datetime.strptime(start.group(1)+" "+start.group(2), "%b %d %H:%M:%S %Y")
      end=re.search(r"CANCELLED AT (\S+)", log)
      end=datetime.strptime(end.group(1), "%Y-%m-%dT%H:%M:%S")
      return (end-start).total_seconds()

# Number of simulation steps performed per hour of walltime on CPU and on GPU
cpu_last=np.genfromtxt("../N80t64CPU1/autocorr.CuMn0000.out")[-1,0]
gpu_last=autocorr[-1,0]
cpu_wall=walltime("../N80t64CPU1")
gpu_wall=walltime(".")
cpu_hour=cpu_last/cpu_wall*3600
gpu_hour=gpu_last/gpu_wall*3600
print("CPU: %d steps in %.0f s, %d steps/hour" % (cpu_last, cpu_wall, cpu_hour))
print("GPU: %d steps in %.0f s, %d steps/hour" % (gpu_last, gpu_wall, gpu_hour))
print("Speedup GPU/CPU: %.1f" % (gpu_hour/cpu_hour))

# Rainbow color palette
color = iter(cm.rainbow(np.linspace(0, 1, na[1])))

# Plot the autocorrelation
fig_autocorr = pp.figure()
ax1 = fig_autocorr.add_subplot(111)
#ax1.set_title("Autocorrelation")
ax1.set_xlabel('time (simulation steps)')
ax1.set_ylabel('autocorrelation')
#ax1.set_xticks([])
for x in range(1,na[1]):
      # Plot the autocorrelation function for each waiting time
      c = next(color)
      ax1.plot(autocorr[:,0]-tw[x], autocorr[:,x], c=c, linestyle='--')
# Vertical lines indicating how far the simulations run in one hour of walltime
ax1.axvline(cpu_hour, color='k', linestyle='-', label='CPU, %d steps/hour' % cpu_hour)
ax1.axvline(gpu_hour, color='k', linestyle=':', label='GPU, %d steps/hour' % gpu_hour)
ax1.legend()
pp.xscale("log")
ax1.axis('tight')
pp.show()
fig_autocorr.savefig('autocorrelation_time_limits.png', format='png', dpi=100)
