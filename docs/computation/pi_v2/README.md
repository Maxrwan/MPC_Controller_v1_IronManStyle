# Fatma · Raspberry Pi 5 comparative characterization

Only run the release after Primary approves target execution. Extract it to your local home
directory. Open a terminal in the extracted APEX-Pi5-v2 folder and run

```sh
python3 run.py
```

Leave the terminal open. The first shared installation may take up to 92 minutes.
Subsequent compatible runs load it automatically. Progress and any stops are printed.
Return the **one APEX-results-…tar.gz** file printed at the end, even after a partial
stop. Its filename contains its SHA-256. No device commands are issued.

After an interruption in the same folder use only

```sh
python3 run.py --resume
```

Completed and failed experiments stay recorded. Ambiguous interrupted work is archived
without repeating it. If the launcher stops, return the printed file. No repair is required.

## Before handoff, for the host administrator

Provide a cooled Pi 5 running 64-bit Linux, stable power, 8 GiB free space, at least
1 GiB available memory, readable CPU frequency and vcgencmd telemetry, cc on first install,
and Python 3.12.14 on PATH with venv. Use the existing locked environment or permit the
automatic isolated binary-wheel installation with pip index access. Start idle without
other numerical jobs. The same user must own the persistent installation.

The departmental comparison needs Primary-approved service signatures and external workload
orchestration. If unavailable it is marked missing. The team handles these prerequisites.
The launcher never starts or kills departmental services. No editing, manual builds,
configuration or extra confirmation is required from Fatma.

