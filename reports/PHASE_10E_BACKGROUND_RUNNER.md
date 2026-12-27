# Phase 10E background runner

The native user LaunchAgent is com.sisyphusai.phase10e under ~/Library/LaunchAgents. It uses absolute project, Python, and llama.cpp paths, documented stdout and stderr logs, RunAtLoad, and unsuccessful-exit restart selection. The supervisor creates one worker process group, tracks its actual PID, and binds caffeinate to that worker. Restartable workers use an exclusive process lock and transactional SQLite claims.

The separate smoke job was registered through the GUI user domain and reached real local inference. Its worker was killed after a verified accepted prefix. The watchdog started a different worker PID, retained the prefix, and validated both smoke episodes with distinct result hashes. The successful smoke job stopped and was unregistered. Details and the observed idle assertion are in outputs/phase-10e/validation/durability.json. Smoke evidence is separate and contributes zero behavioral sessions to the frozen enrollment.

The status and watchdog files are live local data and are not versioned in Git. The immutable enrollment, code fingerprint and verified proof are committed. Paused/completed markers avoid restart loops. The native supervisor and worker both honor the original deadline.
