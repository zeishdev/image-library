# volume-server

The file servers for a volume that several sandboxes use at the same time:
NFS-Ganesha for Linux and Samba for Windows, both over the private network.

Nothing starts by itself. Zeish Cloud creates a sandbox from this image when a
volume is shared, attaches the volume, writes the settings and starts both
servers (`shared-volume-scripts.ts` in the `cloud` repository). The same script
installs the packages when they are missing, which takes about half a minute;
this image saves that time.
