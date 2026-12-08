id: disk-full
class: disk_full
match: no space left, disk full, errno 28
auto: clean_temp

# 11. Disk Full

The machine ran out of disk space.

1. Delete only the robot's OWN old temporary folders (chilli-* in the temp folder, .prepare-* in upload) older than a day.
2. Builds give back their daily slot and try again next run.
3. Owner frees space if it is still full (big test copies first).
