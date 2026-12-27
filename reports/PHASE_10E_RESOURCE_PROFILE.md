# Resource profile

The authoritative live watchdog record is outputs/phase-10e/checkpoints/watchdog.json. It includes absolute deadline, supervisor and worker PIDs, sampled memory percentage, swap, filesystem free space, peak additional storage and phase-owned storage categories. The authorization clock was persisted before preparation. The hard duration is ten hours. The storage target is 10 GB, with pause before 11.5 GB and a required 8 GB free-space reserve. Trace compression is lossless, and SQLite temporaries and Git growth are included in the conservative phase accounting.
