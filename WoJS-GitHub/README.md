Bot-Hosting.net | Application > GitHub > select your private repository > Python 3.12.
Upload these extracted files to the repository root, including assets.zip intact.
Disable automatic pulls on restart until you have tested updates and backups.
Use main.py as entry file. Startup command is python -u main.py
Suggested test allocation 2048 MB RAM, 100% CPU, 6144 MB disk.
First startup uses Microsoft's .NET 10 SDK and pinned SoDOff GitHub downloads.
The application stops after building if network settings are missing.
Network > Add port. In Environment set MMO_IP to the node IPv4 without port
and MMO_PORT to the additional allocated port number. Leave SERVER_PORT automatic.
Restart. Update these values after a node change. Check /health on the HTTPS URL.
The API and assets stay on loopback behind a shared key. The raw MMO service
is public. Use private test data only. Do not share private-key.txt publicly.
Keep a backup of the entire deployment before updating. Do not reset the files.
Use the separate WoJS-Connect package on Windows. Server and game interoperability
requires testing. This Linux launcher requires outbound Microsoft, NuGet and GitHub
access, writable executable storage and compatible system libraries.
